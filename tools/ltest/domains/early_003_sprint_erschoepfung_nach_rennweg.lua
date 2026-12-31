-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.

check("Sprint: Erschoepfung nach Rennweg", exhausted_now
  and TagAgitator.sprint.stamina_of("urs")
    < TagAgitator.sprint.stamina_max() * 0.2,
  string.format("exhausted=%s stamina=%.2f", tostring(exhausted_now),
    TagAgitator.sprint.stamina_of("urs")))
check("Sprint: gesperrt bei Erschoepfung (speed 1.0)", sp_speed == 1.0,
  tostring(sp_speed))
check("Sprint: Rennbalken sichtbar", stamina_hud)
do
local stamina_label = nil
for k = 1, (urs.hud_n or 0) do
  local def = urs["hud"..k]
  if def and def.name == "tag_agitator_stamina_label"
      and def.text and def.text:find("%%") then
    stamina_label = def.text
  end
end
check("Sprint: Prozentanzeige im Rennbalken", stamina_label ~= nil,
  tostring(stamina_label))
end

-- Erholung: Taste loslassen, Sprint ab 20 % wieder frei
urs:set_controls({})
for i = 1, 120 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  if not TagAgitator.sprint.exhausted("urs") then break end
end
 recovered = TagAgitator.sprint.stamina_of("urs")
  >= TagAgitator.sprint.stamina_max() * 0.2 - 0.01
urs:set_controls({ aux1 = true })
urs:set_pos({x = 3010, y = 1, z = 0})
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
 sp_speed2 = (urs.physics or {}).speed
check("Sprint: Erholung gibt Sprint wieder frei",
  recovered and sp_speed2 > 1.0, tostring(sp_speed2))
urs:set_controls({})
TagAgitator.hud.hide_stamina(urs)

-- Gefangenenzustand: Verhaftung macht zum Passanten (keine Steuerung,
-- Passanten-Optik), frei nach Absitzzeit oder an einem Symbol vorbei.
urs:set_pos(agitator.level.spawn_pos)
urs:set_hp(20)
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
 arrested = TagAgitator.police.arrest_player(urs)
check("Verhaftung startet Gefangenenzustand", arrested == true
  and TagAgitator.captured.is_captured("urs"))
check("Gefangen: Physik eingefroren", (urs.physics or {}).speed == 0,
  tostring((urs.physics or {}).speed))
check("Gefangen: Passanten-Optik", urs.props and urs.props.mesh == "person.b3d",
  tostring(urs.props and urs.props.mesh))
check("Gefangen: Meta gesetzt",
  urs:get_meta():get_string("tag_agitator_captured") ~= "")
check("Gefangen: keine erneute Verhaftung",
  TagAgitator.police.arrest_player(urs) == false)
-- Verhaftung snappt sofort auf die Spieler-Anker-Hoehe (Oberflaeche
-- - 0.5, Engine-Anker liegt einen halben Node unter den visuellen
-- Fuessen): Der Spawn-Teleport (Node-Decke) wuerde sonst bis zum
-- ersten Wanderschritt schweben lassen (Issue #27).
check("Gefangen: Verhaftung sofort am Spieler-Anker",
  math.abs(urs.pos.y - (agitator.level.spawn_pos.y - 0.5)) < 0.051,
  string.format("spawn=%.2f anker=%.2f jetzt=%.2f",
    agitator.level.spawn_pos.y, agitator.level.spawn_pos.y - 0.5,
    urs.pos.y))

-- Sprint-Globalstep fasst die Physik nicht an, Spruehen ist blockiert.
urs:set_controls({ aux1 = true })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Gefangen: Sprint ignoriert Gefangene", (urs.physics or {}).speed == 0,
  tostring((urs.physics or {}).speed))
urs:set_controls({})
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
check("Gefangen: Spruehen blockiert",
  TagAgitator.graffiti.active["urs"] == nil)

-- Die KI bewegt den Gefangenen wie einen Passanten (set_pos-Wandern).
-- Dabei bleibt die gemeldete Geschwindigkeit null: die Beobachter-
-- Animation muss das Positionsdelta erkennen (Issue #32, P1 Review #33).
 cap0 = {x = urs.pos.x, y = urs.pos.y, z = urs.pos.z}
cap_walk_seen = false
for i = 1, 40 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  if urs.anim and urs.anim.frames and urs.anim.frames.x == 24 then
    cap_walk_seen = true
  end
end
 cap_moved = vector.distance(
  vector.new(cap0.x, 0, cap0.z), vector.new(urs.pos.x, 0, urs.pos.z)) > 0.5
check("Gefangen: Passant wandert", cap_moved,
  string.format("%.2f", vector.distance(
    vector.new(cap0.x, 0, cap0.z), vector.new(urs.pos.x, 0, urs.pos.z))))
check("Gefangen: set_pos-Wandern als Laufen animiert (Issue #32)",
  cap_walk_seen, tostring(cap_walk_seen))

-- Issue #27: Server-Position der getarnten Figur haengt ueber dem Boden
-- (Client-Abweichung beim Verhaftungs-Teleport) - das Wandern muss sie
-- auf die begehbare Flaeche zurueckziehen, nicht bei der alten Hoehe
-- pinnen (fuer andere Spieler war die Figur sonst sichtbar am Schweben).
do
local ground_y = cap0.y
urs:set_pos({x = urs.pos.x, y = urs.pos.y + 1.2, z = urs.pos.z})
local hover_y = urs.pos.y
for i = 1, 40 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
end
check("Gefangen: schwebende Tarn-Figur wird auf den Boden gezogen",
  urs.pos.y < hover_y
    and math.abs(urs.pos.y - ground_y) < 0.051,
  string.format("ground=%.2f hover=%.2f jetzt=%.2f",
    ground_y, hover_y, urs.pos.y))
-- Grosse Abweichung (Repro aus dem Review PR #31, P2: 3,2 Nodes) -
-- auch sie muss auf die Strasse zurueckgezogen werden, nicht nur
-- Abweichungen bis 2 Nodes.
urs:set_pos({x = urs.pos.x, y = urs.pos.y + 3.2, z = urs.pos.z})
local hover2_y = urs.pos.y
for i = 1, 40 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
end
check("Gefangen: 3,2-Nodes-Schweben wird ebenfalls korrigiert",
  urs.pos.y < hover2_y
    and math.abs(urs.pos.y - ground_y) < 0.051,
  string.format("ground=%.2f hover=%.2f jetzt=%.2f",
    ground_y, hover2_y, urs.pos.y))
end
 captured_hud = false
for k = 1, (urs.hud_n or 0) do
  local def = urs["hud"..k]
  if def and def.name == "tag_agitator_captured_fg" then captured_hud = true end
end
check("Gefangen: Balken sichtbar", captured_hud)

-- Frei durch Symbol-Naehe
TagAgitator.graffiti.place_graffiti(
  vector.new(urs.pos.x, urs.pos.y, urs.pos.z + 1), {x=0, y=0, z=1}, nil)
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("Gefangen: Symbol befreit", not TagAgitator.captured.is_captured("urs"))
check("Gefangen: Optik restauriert",
  urs.props and urs.props.mesh == "agitator_player.b3d",
  tostring(urs.props and urs.props.mesh))
check("Gefangen: Physik wieder frei", (urs.physics or {}).speed == 1.0,
  tostring((urs.physics or {}).speed))
check("Gefangen: Meta geloescht",
  urs:get_meta():get_string("tag_agitator_captured") == "")
TagAgitator.graffiti.clear_all()

-- Frei durch Ablauf der Absitzzeit (debug_state spult vor)
urs:set_hp(20)
TagAgitator.police.arrest_player(urs)
 cap_st = TagAgitator.captured.debug_state("urs")
check("Gefangen: Zustand abfragbar", cap_st ~= nil)
if cap_st then cap_st.until_ts = os.time() - 1 end
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Gefangen: Absitzzeit befreit",
  not TagAgitator.captured.is_captured("urs"))

-- Verlaengerte Absitzzeit (+60 s Widerstand): Dauer wird gemessen,
-- damit der HUD-Balken richtig skaliert (nicht dauerhaft 100 %).
TagAgitator.police.arrest_player(urs, 60)
 cap_ext = TagAgitator.captured.debug_state("urs")
 expected_dur = math.floor(TagAgitator.config.captured_time) + 60
check("Gefangen: verlaengerte Dauer gemessen", cap_ext ~= nil
  and cap_ext.duration == expected_dur,
  string.format("duration=%s erwartet=%d",
    tostring(cap_ext and cap_ext.duration), expected_dur))
TagAgitator.captured.release(urs, "reset")

-- Rejoin: Tarnung bleibt erhalten (agitator_core-Join ruft reapply)
urs:set_hp(20)
TagAgitator.police.arrest_player(urs)
urs:set_physics_override({ speed = 1.15 })
urs.props = nil
for _, f in ipairs(registered_on_join) do f(urs) end
check("Gefangen: Rejoin stellt Tarnung wieder her",
  TagAgitator.captured.is_captured("urs")
  and urs.props and urs.props.mesh == "person.b3d"
  and (urs.physics or {}).speed == 0,
  string.format("captured=%s mesh=%s speed=%s",
    tostring(TagAgitator.captured.is_captured("urs")),
    tostring(urs.props and urs.props.mesh),
    tostring((urs.physics or {}).speed)))

-- release_all (Levelstart)
TagAgitator.captured.release_all()
check("Gefangen: release_all befreit",
  not TagAgitator.captured.is_captured("urs"))
TagAgitator.hud.hide_captured(urs)

-- Geschlecht & Skins: weibliche Varianten fuer Passanten, Spielerin,
-- Polizistin vorhanden (tools/gen_textures.py).
file_exists = function(p)
  local f = io.open(p, "rb")
  if f then f:close() return true end
  return false
end
 npcs_tx = minetest.get_modpath("agitator_npcs") .. "/textures/"
 core_tx = minetest.get_modpath("agitator_core") .. "/textures/"
 tag_tx = minetest.get_modpath("tag_agitator") .. "/textures/"
check("Weibliche Skins vorhanden",
  file_exists(npcs_tx .. "agitator_person_sad_f_1.png")
  and file_exists(npcs_tx .. "agitator_person_happy_f_1.png")
  and file_exists(core_tx .. "agitator_player_hoodie_f.png")
  and file_exists(tag_tx .. "police_skin_f.png"))

-- Passant: weibliche Skins, Stimmungswechsel bleibt im Geschlecht
 pf_o = minetest.add_entity({x=2000, y=1, z=60}, "agitator_npcs:passant",
  "2000,1,60")
 pf_ent = pf_o and pf_o:get_luaentity()
 pf_ok = false
if pf_ent then
  passant_def.on_activate(pf_ent, "2000,1,60")
  pf_ent.female = true
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.place_graffiti({x=2000, y=1, z=61}, {x=0, y=0, z=1}, nil)
  passant_def.on_step(pf_ent, 2.0)
  local t1 = pf_ent._texture or ""
  TagAgitator.graffiti.clear_all()
  passant_def.on_step(pf_ent, 2.0)
  local t2 = pf_ent._texture or ""
  pf_ok = t1:find("happy_f_", 1, true) ~= nil
    and t2:find("_f_", 1, true) ~= nil
    and t2:find("happy", 1, true) == nil
end
check("Passant: weibliche Skins (sad + happy)", pf_ok,
  pf_ent and tostring(pf_ent._texture) or "nil")

-- Polizist: Geschlecht gesetzt, Textur passend (f-Variante bei weiblich)
 cop = TagAgitator.police.spawn({x=2500, y=1, z=0}, {})
 cop_ent = cop and cop:get_luaentity()
 cop_tex = cop_ent and cop_ent.object.props
  and cop_ent.object.props.textures and cop_ent.object.props.textures[1]
check("Polizist: Geschlecht gesetzt", cop_ent and cop_ent.female ~= nil,
  tostring(cop_ent and cop_ent.female))
check("Polizist: Textur passend zum Geschlecht",
  cop_tex ~= nil
  and ((cop_ent.female and cop_tex == "police_skin_f.png")
    or (not cop_ent.female and cop_tex == "police_skin.png")),
  tostring(cop_tex) .. " female=" .. tostring(cop_ent and cop_ent.female))

-- Spielerin: Formspec beim ersten Join, Wahl legt Meta und Skin fest
 gplayer = make_player("gina", {x=0, y=1, z=0})
players_list[#players_list+1] = gplayer
players_by_name["gina"] = gplayer
 n0g = #pending
for _, f in ipairs(registered_on_join) do f(gplayer) end
for i = n0g + 1, #pending do pending[i].f() end
 fs_shown = false
for _, s in ipairs(shown_formspecs) do
  if s.name == "gina" and s.form == "agitator:gender" then fs_shown = true end
end
check("Geschlecht: Auswahl beim ersten Join", fs_shown)
gplayer.props = nil
for _, f in ipairs(registered_on_receive) do
  f(gplayer, "agitator:gender", { female = true })
end
check("Geschlecht: Wahl in Meta", agitator.player_gender(gplayer) == "f")
check("Geschlecht: weiblicher Spieler-Skin", gplayer.props
  and gplayer.props.textures
  and gplayer.props.textures[1] == "agitator_player_hoodie_f.png",
  tostring(gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1]))

-- Gefangene Spielerin bekommt weibliche Passanten-Tarnung
gplayer:set_hp(20)
TagAgitator.police.arrest_player(gplayer)
 gtex = gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1]
check("Gefangen: weibliche Tarnung", gplayer.props
  and gplayer.props.mesh == "person.b3d"
  and gtex and gtex:find("sad_f", 1, true) ~= nil, tostring(gtex))
TagAgitator.captured.release_all()
check("Gefangen: Freilassung beachtet Geschlecht",
  gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1] == "agitator_player_hoodie_f.png",
  tostring(gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1]))

-- Maler: Polizist an einem Symbol vorbei -> er ruft den Maler, der
-- kommt und das Symbol (und den Score) entfernt.
TagAgitator.graffiti.clear_all()
agitator.level.running = true
agitator.level.time_left = 300
agitator.level.symbols = 0
 lvl_origin = agitator_mapgen.level_origin(agitator.current_level)
 sp2 = agitator_mapgen.street_points(agitator.current_level)[1]
 sym_pos = vector.new(sp2.x, 1, sp2.z)
 sym_key = minetest.pos_to_string(sym_pos)
TagAgitator.graffiti.place_graffiti(sym_pos, {x=0, y=0, z=1}, nil)
check("Maler: Symbol gezaehlt", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
 cop2 = TagAgitator.police.spawn(
  vector.new(sym_pos.x + 2, 1, sym_pos.z), {})
 cop2_ent = cop2 and cop2:get_luaentity()
 painter = nil
for i = 1, 20 do
  police_def.on_step(cop2_ent, 0.2)
  if not painter then
    for _, o in ipairs(objects_list) do
      local e = o:get_luaentity()
      if e.name == "tag_agitator:painter" then painter = e end
    end
  end
end
check("Maler: gerufen", painter ~= nil)

-- Wegsuche (BFS ueber begehbare Zellen): Route ueber die Strassen,
-- kein Weg ins Leere. Ohne Route blieb der Maler frueher an der ersten
-- Ecke stehen und uebermaelte unsichtbar nach 60 s aus der Entfernung.
 sp_pts = agitator_mapgen.street_points(agitator.current_level)
 wp_b = nil
for _, p in ipairs(sp_pts) do
  local d = vector.distance(p, sp_pts[1])
  if d > 20 and d < 60 then wp_b = p break end
end
 route_ab = TagAgitator.painter.find_path(sp_pts[1], wp_b)
check("Maler: Route ueber Strassen berechnet", route_ab ~= nil
  and #route_ab >= 1, tostring(route_ab and #route_ab))
 route_void = TagAgitator.painter.find_path(sp_pts[1],
  vector.new(sp_pts[1].x + 9999, 1, sp_pts[1].z))
check("Maler: kein Weg ins Leere", route_void == nil)
