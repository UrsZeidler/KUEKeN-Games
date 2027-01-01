-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.
if painter and painter.route then
  local pdef_rt = registered_entities["tag_agitator:painter"]
  local advanced = painter.route_index > 1
  for _ = 1, 60 do
    pdef_rt.on_step(painter, 0.2)
    if (painter.route_index or 1) > 1 then advanced = true break end
  end
  check("Maler: Route wird abgelaufen", advanced,
    tostring(painter.route_index))
end
-- Spawnpunkt ~20 Bloecke vom Symbol entfernt (nicht am Symbol)
 spawn_dist_ok = false
if painter then
  local pp = painter.object:get_pos()
  local sd = vector.distance(
    vector.new(pp.x, 0, pp.z), vector.new(sym_pos.x, 0, sym_pos.z))
  spawn_dist_ok = sd >= 18 and sd <= 22
end
check("Maler: spawnt 18-22 Bloecke entfernt", spawn_dist_ok,
  painter and (function()
    local pp = painter.object:get_pos()
    return string.format("%.1f", vector.distance(
      vector.new(pp.x, 0, pp.z), vector.new(sym_pos.x, 0, sym_pos.z)))
  end)() or "kein Maler")
 painter_sound = false
for _, s in ipairs(played_sounds) do
  -- Männliche und weibliche Polizisten-Stimme (50/50-Wurf beim Spawn)
  if s.name == "ich_ruf_den_maler" or s.name == "ich_ruf_den_maler_w" then
    painter_sound = true
  end
end
check("Maler: Polizist ruft per Sound", painter_sound)
 painters_n = 0
for i = 1, 6 do police_def.on_step(cop2_ent, 0.2) end
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "tag_agitator:painter" and not o.removed then
    painters_n = painters_n + 1
  end
end
check("Maler: kein zweiter Maler", painters_n == 1, tostring(painters_n))
if painter then
  local painter_def = registered_entities["tag_agitator:painter"]
  local never_in_wall = true
  local painter_leaves = false
  local leave_steps = 0
  local alive_after_paint = nil
  -- Anfahrt + Uebermalen + Rueckweg; bei verblocktem Rueckweg greift
  -- spaetestens das LEAVE_TIMEOUT (~93 s) -> Entity entfernt.
  for i = 1, 500 do
    painter_def.on_step(painter, 0.2)
    if painter.leaving then
      painter_leaves = true
      if not painter.object.removed then leave_steps = leave_steps + 1 end
    end
    if alive_after_paint == nil
        and TagAgitator.graffiti.storage[sym_key] == nil
        and painter.painting <= 0 then
      alive_after_paint = not painter.object.removed
    end
    if painter.object.removed then break end
    -- Anfahrt ~20 Bloecke (bei 1.6 m/s ~13 s) + 20 s Uebermalen;
    -- dabei darf er nie in einer Wand stehen.
    local pp = painter.object:get_pos()
    local fx, fy, fz = math.floor(pp.x + 0.5), math.floor(pp.y + 0.5),
      math.floor(pp.z + 0.5)
    local foot = registered_nodes[minetest.get_node({x=fx, y=fy, z=fz}).name]
    local head = registered_nodes[minetest.get_node({x=fx, y=fy+1, z=fz}).name]
    if (foot and foot.walkable) or (head and head.walkable) then
      never_in_wall = false
    end
  end
  check("Maler: steht nie in der Wand", never_in_wall)
  check("Maler: Symbol entfernt",
    TagAgitator.graffiti.storage[sym_key] == nil)
  check("Maler: Score reduziert", agitator.level.symbols == 0,
    tostring(agitator.level.symbols))
  check("Maler: verschwindet nach Arbeit nicht sofort",
    alive_after_paint == true, tostring(alive_after_paint))
  check("Maler: geht den Rueckweg", painter_leaves and leave_steps > 1,
    tostring(leave_steps))
  local final_pos = painter.object:get_pos()
  local home = painter.spawn_pos
  local at_home = final_pos and home and vector.distance(
    vector.new(final_pos.x, 0, final_pos.z),
    vector.new(home.x, 0, home.z)) < 1.0
  check("Maler: verschwindet am Spawnpunkt oder nach Timeout",
    painter.object.removed == true and (at_home or painter.leave_age > 60),
    tostring(at_home) .. "/" .. tostring(painter.leave_age))
end
TagAgitator.graffiti.clear_all()
agitator.level.running = false
TagAgitator.hud.hide_captured(urs)

-- Spawn-Marker: C/N in der Karte (Level 3), Fallback auf
-- Strassenpunkte ohne Marker (Level 2)
check("Spawn-Marker: 6 Cops-Punkte in Level 3",
  #agitator_mapgen.cop_spawns(3) == 6,
  tostring(#agitator_mapgen.cop_spawns(3)))
check("Spawn-Marker: 20 Passanten-Punkte in Level 3",
  #agitator_mapgen.civilian_spawns(3) == 20,
  tostring(#agitator_mapgen.civilian_spawns(3)))
check("Spawn-Marker: Fallback Level 2",
  #agitator_mapgen.cop_spawns(2) == #agitator_mapgen.street_points(2)
  and #agitator_mapgen.civilian_spawns(2)
  == #agitator_mapgen.street_points(2))
 nset = {}
for _, p in ipairs(agitator_mapgen.civilian_spawns(3)) do
  nset[minetest.pos_to_string(p)] = true
end
 n_before = #objects_list
 saved_vm_marker = vm_last
agitator_mapgen.build_level(3)
agitator_npcs.spawn_civilians(3, 2)
vm_last = saved_vm_marker
 n_on_marker = 0
for i = n_before + 1, #objects_list do
  local e = objects_list[i]:get_luaentity()
  if e and e.name == "agitator_npcs:passant" and e.home_origin
      and nset[minetest.pos_to_string(e.home_origin)] then
    n_on_marker = n_on_marker + 1
  end
end
check("Spawn-Marker: Passanten an N-Punkten", n_on_marker == 2,
  tostring(n_on_marker))

-- Symbol-Abstand: nur Symbole ohne gezaehltes Symbol im Umkreis
-- (Meta "! abstand", Level 2 = 20 Nodes) zaehlen in den Score.
TagAgitator.graffiti.clear_all()
agitator.level.running = true
agitator.level.symbols = 0
 pts2 = agitator_mapgen.street_points(2)
 pA = pts2[1]
 pB, pC = nil, nil
for _, p in ipairs(pts2) do
  local d = vector.distance(p, pA)
  if not pB and d > 0.1 and d < 20 then pB = p end
  if not pC and d > 25 then pC = p end
end
check("Abstand: Test-Punkte gefunden", pB ~= nil and pC ~= nil)
TagAgitator.graffiti.place_graffiti(pA, {x=0, y=0, z=1}, nil)
check("Abstand: erstes Symbol gezaehlt", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
TagAgitator.graffiti.place_graffiti(pB, {x=0, y=0, z=1}, nil)
check("Abstand: zu nah gezaehlt nicht mitgezaehlt",
  agitator.level.symbols == 1, tostring(agitator.level.symbols))
TagAgitator.graffiti.place_graffiti(pC, {x=0, y=0, z=1}, nil)
check("Abstand: entferntes Symbol gezaehlt", agitator.level.symbols == 2,
  tostring(agitator.level.symbols))
-- Maler-Pfad: Decal/Storage weg + Score runter (wie paint_symbol)
TagAgitator.graffiti.remove_entry(minetest.pos_to_string(pC))
agitator.remove_symbol(pC)
check("Abstand: Maler-Entfernung senkt Score", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
TagAgitator.graffiti.remove_entry(minetest.pos_to_string(pA))
check("Abstand: Verhaftungs-Entfernung senkt Score nicht",
  agitator.level.symbols == 1, tostring(agitator.level.symbols))
TagAgitator.graffiti.place_graffiti(pC, {x=0, y=0, z=1}, nil)
check("Abstand: neu gesprueht an freier Stelle zaehlt",
  agitator.level.symbols == 2, tostring(agitator.level.symbols))
TagAgitator.graffiti.clear_all()
agitator.level.running = false
agitator.level.symbols = 0
TagAgitator.hud.hide_captured(urs)

-- Passanten kollidieren mit Passanten und Spielern (kein Durchlaufen).
 p_collide = registered_entities["agitator_npcs:passant"]
  and registered_entities["agitator_npcs:passant"].initial_properties
  and registered_entities["agitator_npcs:passant"].initial_properties.collide_with_objects
check("Passant: kollidiert mit Objekten", p_collide == true,
  tostring(p_collide))

-- Verhaftung raumt KEINE Symbole mehr weg (nur der Maler entfernt sie).
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
agitator.level.running = true
agitator.level.symbols = 0
TagAgitator.graffiti.clear_all()
 pts3 = agitator_mapgen.street_points(2)
TagAgitator.graffiti.place_graffiti(pts3[1], {x=0, y=0, z=1}, nil)
TagAgitator.police.arrest_player(urs)
 sym_left = false
for k in pairs(TagAgitator.graffiti.storage) do sym_left = true end
check("Verhaftung: Symbole bleiben bestehen", sym_left == true,
  tostring(sym_left))
check("Verhaftung: Score unveraendert", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
TagAgitator.graffiti.clear_all()
agitator.level.running = false
agitator.level.symbols = 0
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Wegfindung: Klemmt der Ausweich-Versuch (rechts), wechselt der
-- Polizist die Seite und kommt links weiter.
if vm_last then
  local wall_cid
  for id, name in pairs(cid_name) do
    if name == "agitator_nodes:cobble" then wall_cid = id end
  end
  local corner = vector.new(vm_last.emax.x - 2, 1, vm_last.emax.z - 2)
  local function vm_set(x, y, z, cid)
    local v = vm_last
    local W, H = v.W, v.H
    local idx = (z - v.emin.z) * W * H + (y - v.emin.y) * W + (x - v.emin.x) + 1
    v.data[idx] = cid
  end
  -- Wand vor dem Polizisten (Ziel weiter +Z), rechts auch zu, links offen.
  for dx = -1, 1 do
    vm_set(corner.x + dx, 1, corner.z + 1, wall_cid)
    vm_set(corner.x + dx, 2, corner.z + 1, wall_cid)
    vm_set(corner.x + dx, 1, corner.z + 2, wall_cid)
    vm_set(corner.x + dx, 2, corner.z + 2, wall_cid)
  end
  vm_set(corner.x + 2, 1, corner.z + 3, wall_cid)
  vm_set(corner.x + 1, 1, corner.z + 3, wall_cid)
  local cop_w_o = minetest.add_entity(
    vector.new(corner.x, 1, corner.z), "tag_agitator:police")
  local cop_w = cop_w_o and cop_w_o:get_luaentity()
  if cop_w then
    cop_w.waypoints = { vector.new(corner.x, 1, corner.z + 4) }
    cop_w.waypoint_index = 1
    cop_w.state = "PATROL"
    for i = 1, 30 do police_def.on_step(cop_w, 0.2) end
    local wpos = cop_w.object:get_pos()
    -- Der Stub integriert keine Velocity (Position nur via set_pos),
    -- deshalb pruefen wir die Buchhaltung: klemmt der Weg -> seitlicher
    -- Umgehungspunkt (Tangenten-Ziel, wie bei den Passanten).
    check("Wegfindung: setzt seitlichen Umgehungspunkt",
      cop_w.detour ~= nil
        and math.abs(cop_w.detour.x - corner.x) > 0.5
        and cop_w.detour.z == corner.z,
      string.format("detour=%s", tostring(cop_w.detour
        and (cop_w.detour.x .. "," .. cop_w.detour.z) or "keiner")))
    cop_w_o:remove()
  end
end

-- Weibliche Polizisten: _w-Sound-Varianten registriert und gespielt.
 fem = TagAgitator.police.sound_available_female or {}
has = function(list, name)
  for _, n in ipairs(list or {}) do
    if n == name then return true end
  end
  return false
end
check("Weiblich: Verdacht-Sounds registriert",
  has(fem.police_suspicion_sound, "was_ist_da_w")
    and has(fem.police_suspicion_sound, "sie_da_stehen_bleiben_w"),
  tostring(table.concat(fem.police_suspicion_sound or {}, ",")))
check("Weiblich: Verfolgungs-Sounds registriert",
  has(fem.police_chase_sound, "halt_stehen_bleiben_w")
    and has(fem.police_chase_sound, "wir_kriegen_dich_w")
    and has(fem.police_chase_sound, "ich_rufe_meine_kollegen_w"),
  tostring(#(fem.police_chase_sound or {})))
check("Weiblich: Maler- und Widerstands-Sound registriert",
  has(fem.police_painter_sound, "ich_ruf_den_maler_w")
    and has(fem.police_punch_sound, "wiederstand_staatsgewalt_w"),
  tostring(#(fem.police_painter_sound or {}))
    .. "/" .. tostring(#(fem.police_punch_sound or {})))
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
 cop_f_o = minetest.add_entity({x=6000, y=1, z=0}, "tag_agitator:police")
 cop_f = cop_f_o and cop_f_o:get_luaentity()
 sounds_before = #played_sounds
if cop_f then
  cop_f.female = true
  police_def.on_punch(cop_f, urs)
end
 female_punch = nil
for i = sounds_before + 1, #played_sounds do
  if played_sounds[i].name:find("_w$") then
    female_punch = played_sounds[i].name
  end
end
check("Weiblich: Widerstands-Sound als _w-Variante",
  female_punch == "wiederstand_staatsgewalt_w", tostring(female_punch))
cop_f_o:remove()
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Bewegungs-Diagnose-Logs nur im Debug-Modus.
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
 upos = urs:get_pos()
 cop_l_o = minetest.add_entity(
  vector.new(upos.x, upos.y, upos.z - 2), "tag_agitator:police")
 cop_l = cop_l_o and cop_l_o:get_luaentity()
 new_logs = 0
if cop_l then
  cop_l.state = "PATROL"
  cop_l.waypoints = {}
  local log_before = #log_lines
  police_def.on_step(cop_l, 0.1)
  new_logs = #log_lines - log_before
end
check("Diagnose: keine Zustands-Logs ohne Debug", new_logs == 0,
  tostring(new_logs))
TagAgitator.config.debug = true
if cop_l then
  cop_l.state = "PATROL"
  local vis = TagAgitator.detection.can_see(cop_l.object:get_pos(),
    cop_l.object:get_yaw(), urs:get_pos(), urs)
  local log_before = #log_lines
  police_def.on_step(cop_l, 0.1)
  new_logs = #log_lines - log_before
end
TagAgitator.config.debug = false
cop_l_o:remove()
check("Diagnose: Zustands-Log mit Debug", new_logs > 0, tostring(new_logs))
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Lobby: Plattform vor dem Levelstart, Neueinsteiger landen dort.
check("Lobby: Bau beim Mods-geladen-Hook eingereiht",
  #mods_loaded_hooks == 3, tostring(#mods_loaded_hooks)
    .. " (Lobby-Bau + Tageszeit-Grundstellung + Banner-ABM)")
for _, f in ipairs(mods_loaded_hooks) do f() end
