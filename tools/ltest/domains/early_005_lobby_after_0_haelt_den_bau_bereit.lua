-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.

check("Lobby: after(0) haelt den Bau bereit", #pending >= 1,
  tostring(#pending))
for i = 1, #pending do
  local p = pending[i]
  if p then p.f() end
  pending[i] = nil
end
agitator.level.running = false
agitator_mapgen.build_lobby()
 lob = agitator_mapgen.lobby_spawn()
 lspot = agitator_mapgen.lobby_spawn()
 cx, cz = math.floor(lob.x + 0.5), math.floor(lob.z + 0.5)
 center_node = cid_name[node_at(cx, 0, cz)]
 edge_node = cid_name[node_at(cx + agitator_mapgen.LOBBY_HALF, 0, cz)]
check("Lobby: Boden gebaut (Teppichornament in der Mitte, Issue #28)",
  center_node == "agitator_nodes:carpet_ornament", tostring(center_node))
check("Lobby: Rand aus Pflasterring",
  edge_node == "agitator_nodes:cobble_trim", tostring(edge_node))
check("Lobby: Randwand ueber dem Rand",
  node_at(cx + agitator_mapgen.LOBBY_HALF, 1, cz) ~= 0,
  tostring(node_at(cx + agitator_mapgen.LOBBY_HALF, 1, cz)))

-- Issue #83: vier blinkende Banner an den Aussenseiten, nach innen zeigend,
-- auf ground_y + 5; die Mitte bleibt frei.
local half = agitator_mapgen.LOBBY_HALF
banner_edges = {
  { x = cx - half, z = cz },
  { x = cx + half, z = cz },
  { x = cx, z = cz - half },
  { x = cx, z = cz + half },
}
local banner_ok = true
for _, e in ipairs(banner_edges) do
  local n = cid_name[node_at(e.x, 5, e.z)]
  if n ~= "agitator_nodes:lobby_banner_on" then banner_ok = false end
end
check("Lobby: Leuchtschrift-Banner an allen 4 Aussenseiten an (Issue #83)",
  banner_ok, tostring(cid_name[node_at(cx, 5, cz)]))
check("Lobby: Mitte bleibt bannerfrei (Issue #83)",
  cid_name[node_at(cx, 5, cz)] == "air", tostring(cid_name[node_at(cx, 5, cz)]))
local bdef = registered_nodes["agitator_nodes:lobby_banner_on"]
local bmesh = bdef.drawtype == "mesh"
  and io.open("mods/agitator_nodes/models/" .. bdef.mesh, "r")
local bwidth = 0
if bmesh then
  for line in bmesh:lines() do
    local x1, _, _, x2 = line:match("^v (%-?%d+%.?%d*) (%-?%d+%.?%d*) (%-?%d+%.?%d*) (%-?%d+%.?%d*)")
    -- nur Eckpunkte: x-Koordinate +/-2.5?
    local x = tonumber(line:match("^v (%-?%d+%.?%d*)"))
    if x then bwidth = math.max(bwidth, math.abs(x)) end
  end
  bmesh:close()
end
check("Lobby: Banner als Mesh ueber 5 Bloecke, 4:1 (Issue #83)",
  bdef.drawtype == "mesh" and math.abs(bwidth - 2.5) < 1e-9,
  tostring(bdef.drawtype) .. " x=" .. tostring(bwidth))
local banner_abm
for _, def in ipairs(registered_abms) do
  if def.label == "Lobby-Banner blinkt (Issue #83)" then banner_abm = def end
end
check("Lobby: Blink-ABM registriert (Issue #83)", banner_abm ~= nil)
if banner_abm then
  local bpos = vector.new(banner_edges[1].x, 5, banner_edges[1].z)
  banner_abm.action(bpos, { name = "agitator_nodes:lobby_banner_on", param2 = 0 })
  local off_name = cid_name[node_at(banner_edges[1].x, 5, banner_edges[1].z)]
  banner_abm.action(bpos, { name = "agitator_nodes:lobby_banner_off", param2 = 0 })
  local on_name = cid_name[node_at(banner_edges[1].x, 5, banner_edges[1].z)]
  check("Lobby: Banner blinkt an -> aus -> an (Issue #83)",
    off_name == "agitator_nodes:lobby_banner_off"
      and on_name == "agitator_nodes:lobby_banner_on",
    off_name .. "/" .. on_name)
  banner_abm.action(bpos, { name = "agitator_nodes:lobby_banner_on", param2 = 0 })
end

-- Neuer Spieler ohne laufendes Level -> auf die Lobby.
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
urs:set_pos(vector.new(500, 40, 500))
for _, f in ipairs(registered_on_new) do f(urs) end
check("Lobby: Neuer Spieler startet auf der Lobby",
  vector.distance(urs:get_pos(), lspot) < 0.1,
  minetest.pos_to_string(urs:get_pos()))

-- Auffangnetz: Spieler unter y=-20 ohne laufendes Level -> Lobby.
urs:set_pos(vector.new(lob.x, -30, lob.z))
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Lobby: Fall-Netz holt den Spieler zurueck",
  vector.distance(urs:get_pos(), lspot) < 0.1,
  minetest.pos_to_string(urs:get_pos()))

-- Mit laufendem Level landen Neulinge am Level-Spawn (nicht Lobby).
agitator.level.running = true
agitator.level.spawn_pos = vector.new(10, 2, 10)
urs:set_pos(vector.new(500, 40, 500))
for _, f in ipairs(registered_on_new) do f(urs) end
check("Lobby: Neuling im laufenden Level kommt zum Spawn",
  vector.distance(urs:get_pos(), vector.new(10, 2, 10)) < 0.1,
  minetest.pos_to_string(urs:get_pos()))
agitator.level.running = false
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Schlag auf den Maler: alle Polizisten in der Naehe kommen zum Maler.
urs:set_hp(20)
 alarm_pos = vector.new(4000, 1, 0)
 copA_o = minetest.add_entity({x=4005, y=1, z=0}, "tag_agitator:police")
 copB_o = minetest.add_entity({x=4020, y=1, z=0}, "tag_agitator:police")
 copA = copA_o and copA_o:get_luaentity()
 copB = copB_o and copB_o:get_luaentity()
 painter_o = minetest.add_entity({x=4000, y=1, z=0},
  "tag_agitator:painter", "test_key")
 painter_ent = painter_o and painter_o:get_luaentity()
 called = painter_ent
  and TagAgitator.police.alarm_at(painter_ent.object:get_pos()) or 0
check("Maler schlagen: Polizei gerufen", called >= 2, tostring(called))
check("Maler schlagen: Cop A jagt zur Quelle",
  copA and copA.state == "CHASE" and copA.last_known
    and copA.last_known.x == 4000,
  string.format("%s/%s", copA and copA.state or "?",
    copA and copA.last_known and tostring(copA.last_known.x) or "?"))
check("Maler schlagen: Cop B jagt zur Quelle",
  copB and copB.state == "CHASE" and copB.last_known
    and copB.last_known.x == 4000,
  string.format("%s/%s", copB and copB.state or "?",
    copB and copB.last_known and tostring(copB.last_known.x) or "?"))
 chase_sounds = {
  ["halt_stehen_bleiben"] = true,
  ["wir_kriegen_dich"] = true,
  ["ich_rufe_meine_kollegen"] = true,
  ["halt_stehen_bleiben_w"] = true,
  ["wir_kriegen_dich_w"] = true,
  ["ich_rufe_meine_kollegen_w"] = true,
}
 chase_sound = false
for _, snd in ipairs(played_sounds) do
  if chase_sounds[snd.name] then chase_sound = true end
end
check("Maler schlagen: Verfolgungs-Sound", chase_sound)
copA_o:remove()
copB_o:remove()
painter_o:remove()

-- Alarm-Statuszeile: eine Textaenderung legt das Element neu an
-- (hud_change auf den Text zeigte im Spiel keine Wirkung, Test
-- 2026-12-18: nur der NPC-Status erschien) und uebersetzt serverseitig
-- in der Client-Sprache. Gleiche Werte legen nichts neu an.
do
local function alarm_entry(p)
  for k, h in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(h) == "table" and h.name == "tag_agitator_alarm" then
      return k, h
    end
  end
  return nil, nil
end
TagAgitator.hud.set_alarm(urs, "verfolgung")
local ak1, ah1 = alarm_entry(urs)
check("Alarm: Text bei Verfolgung aktualisiert", ah1 ~= nil
  and ah1.text == "Verfolgung!" and ah1.number == 0xff5555,
  tostring(ah1 and ah1.text))
TagAgitator.hud.set_alarm(urs, "sicher")
local ak2, ah2 = alarm_entry(urs)
check("Alarm: Wechsel zurueck auf GRUEN", ah2 ~= nil
  and ah2.text == "Sicher" and ah2.number == 0x55ff55,
  tostring(ah2 and ah2.text))
check("Alarm: alt entfernt, nur ein Element",
  ak1 == nil or urs[ak1] == nil, tostring(ak1) .. "/" .. tostring(ak2))
local ak3 = alarm_entry(urs)
TagAgitator.hud.set_alarm(urs, "sicher")
local ak4 = alarm_entry(urs)
check("Alarm: gleicher Wert legt nicht neu an", ak3 == ak4,
  tostring(ak3) .. "/" .. tostring(ak4))
end

-- Issue #86: Alarm-Icon (PNG-Export der SVG-Quelle) unten links,
-- Puls der Verfolgungs-Anzeige zwischen zwei Frames.
do
  local function icon_entry(p)
    for k, h in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(h) == "table" and h.name == "tag_agitator_alarm_icon" then
        return k, h
      end
    end
    return nil, nil
  end
  local function icon_tex(p)
    local k, h = icon_entry(p)
    return h and h.text or nil
  end
  TagAgitator.hud.set_alarm(urs, "verfolgung")
  local ik1, ih1 = icon_entry(urs)
  check("Alarm-Icon: Verfolgung unten links angelegt", ih1 ~= nil
    and ih1.text:match("^agitator_hud_verfolgung_[12]%.png$") ~= nil
    and ih1.position.x == 0 and ih1.position.y == 1
    and ih1.alignment.x == 1 and ih1.alignment.y == -1,
    tostring(ih1 and ih1.text))
  TagAgitator.hud.set_alarm(urs, "sicher")
  local ik2, ih2 = icon_entry(urs)
  check("Alarm-Icon: Wechsel auf Sicher, altes Icon entfernt", ih2 ~= nil
    and ih2.text == "agitator_hud_sicher.png"
    and ik1 ~= nil and urs[ik1] == nil,
    tostring(ih2 and ih2.text))

  local pp = make_player("puls8", {x=71, y=1, z=71})
  players_by_name["puls8"] = pp
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  local t0 = icon_tex(pp)
  TagAgitator.hud.pulse_step(0.5)
  local t1 = icon_tex(pp)
  TagAgitator.hud.pulse_step(0.5)
  local t2 = icon_tex(pp)
  check("Alarm-Puls: zwei Frames im Wechsel und zurueck",
    t0 ~= nil and t0:match("^agitator_hud_verfolgung_[12]%.png$") ~= nil
      and t1 ~= nil and t1 ~= t0
      and t1:match("^agitator_hud_verfolgung_[12]%.png$") ~= nil
      and t2 == t0,
    string.format("%s/%s/%s", tostring(t0), tostring(t1), tostring(t2)))
  TagAgitator.hud.pulse_step(0.1)
  check("Alarm-Puls: unter dem Intervall kein Wechsel",
    icon_tex(pp) == t2, tostring(icon_tex(pp)))
  TagAgitator.hud.set_alarm(pp, "sicher")
  local s0 = icon_tex(pp)
  TagAgitator.hud.pulse_step(0.5)
  check("Alarm-Puls: sicher-Icon pulsiert nicht",
    s0 == "agitator_hud_sicher.png" and icon_tex(pp) == s0,
    tostring(icon_tex(pp)))
  local ok_q = pcall(function() TagAgitator.hud.set_alarm(pp, "quark") end)
  check("Alarm: unbekannter Key ist No-op",
    ok_q == true and icon_tex(pp) == s0,
    string.format("ok=%s tex=%s", tostring(ok_q), tostring(icon_tex(pp))))

  -- Review PR #93 P2: wiederholter gleicher Key darf das Icon nicht
  -- neu anlegen (sonst wuerde jede AI-Bestaetigung die Pulse
  -- zuruecksetzen).
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  local r0k, r0 = icon_entry(pp)
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  local r1k, r1 = icon_entry(pp)
  check("Alarm-Icon: gleicher Key legt Icon nicht neu an (Review PR #93)",
    r0k ~= nil and r1k == r0k and r1 ~= nil and r0 ~= nil
      and r1.text == r0.text,
    string.format("%s/%s -> %s/%s", tostring(r0k), tostring(r0 and r0.text),
      tostring(r1k), tostring(r1 and r1.text)))

  -- Review PR #93 P2: bei deaktiviertem HUD pulsiert nichts (Guard in
  -- pulse_step, wie bei set_alarm und den anderen HUD-Funktionen).
  local d0k, d0 = icon_entry(pp)
  local saved_hud8 = TagAgitator.config.enable_hud
  TagAgitator.config.enable_hud = false
  TagAgitator.hud.pulse_step(0.5)
  TagAgitator.config.enable_hud = saved_hud8
  local d1k, d1 = icon_entry(pp)
  check("Alarm-Puls: bei deaktiviertem HUD kein Frame-Wechsel (Review PR #93)",
    d0k ~= nil and d1k == d0k and d1 ~= nil and d0 ~= nil
      and d1.text == d0.text,
    string.format("%s/%s -> %s/%s", tostring(d0k), tostring(d0 and d0.text),
      tostring(d1k), tostring(d1 and d1.text)))
  players_by_name["puls8"] = nil
end

-- Festnahme raeumt den roten Alarm weg (HUD zeigt wieder GRUEN).
urs:set_hp(20)
TagAgitator.hud.set_alarm(urs, "verfolgung")
TagAgitator.police.arrest_player(urs)
 alarm_after = nil
for k, h in pairs(urs) do
  if type(k) == "string" and k:sub(1, 3) == "hud"
      and type(h) == "table" and h.name == "tag_agitator_alarm" then
    alarm_after = h.text
  end
end
check("Festnahme: Alarm zeigt blauen NPC-Status",
  alarm_after == "Getarnt", tostring(alarm_after))
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Freilassung: Alarm zurueck auf GRUEN.
 alarm_released = nil
for k, h in pairs(urs) do
  if type(k) == "string" and k:sub(1, 3) == "hud"
      and type(h) == "table" and h.name == "tag_agitator_alarm" then
    alarm_released = h.text
  end
end
check("Freilassung: Alarm zurueck auf GRUEN",
  alarm_released == "Sicher", tostring(alarm_released))

-- Schlag auf den Polizisten (Issue #16): der Schlager wird selbst zum
-- Polizisten (Cop-Modus) statt festgenommen zu werden - am Schlagort
-- stehend, mit Polizei-Optik, Dauer wie bisher +60 s. In do/end gekapselt,
-- weil der Chunk am Limit von 200 lokalen Variablen ist.
do
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
local punch_x, punch_z = urs:get_pos().x, urs:get_pos().z
local cop_o = minetest.add_entity({x=3000, y=1, z=0}, "tag_agitator:police")
local cop_ent = cop_o and cop_o:get_luaentity()
if cop_ent then
  police_def.on_punch(cop_ent, urs)
end
local punch_cap = TagAgitator.captured.debug_state("urs")
local punch_extra = punch_cap
  and (punch_cap.until_ts - os.time()) - 180 or -1
check("Polizist geschlagen: Cop-Modus aktiv (#16)", punch_cap ~= nil
  and punch_cap.mode == "cop", tostring(punch_cap and punch_cap.mode))
check("Polizist geschlagen: Dauer +60 s (#16)",
  punch_extra >= 58 and punch_extra <= 62, tostring(punch_extra))
check("Polizist geschlagen: steht am Schlagort (#16)",
  math.abs(urs:get_pos().x - punch_x) < 0.01
  and math.abs(urs:get_pos().z - punch_z) < 0.01,
  string.format("%.2f/%.2f", urs:get_pos().x - punch_x,
    urs:get_pos().z - punch_z))
check("Polizist geschlagen: Polizei-Optik (#16)",
  urs.props and urs.props.mesh == "police.b3d",
  tostring(urs.props and urs.props.mesh))
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)
cop_o:remove()
end

-- Regression: jede in captured.lua referenzierte Textur muss existieren
-- (fehlende Namen => Model ohne Skin beim Gefangenwerden).
check("captured.lua: Texturen vorhanden", #captured_tex_missing == 0,
  table.concat(captured_tex_missing, ", "))
check("captured.lua: genuegend Passanten-Skins",
  captured_tex_count >= 10, "nur " .. captured_tex_count)

-- Werbetafeln: Wand-Nodes registriert, und der Levelbau haengt
-- tatsaechlich Poster an Hauswaende (Content-IDs im VoxelManip zaehlen).
for _, n in ipairs({"agitator_nodes:billboard_wall_zn_regierung",
    "agitator_nodes:billboard_wall_zn_melden",
    "agitator_nodes:billboard_wall_zn_spray",
    "agitator_nodes:billboard_wall_zp_regierung",
    "agitator_nodes:billboard_wall_zp_melden",
    "agitator_nodes:billboard_wall_zp_spray",
    "agitator_nodes:billboard_wall_xn_regierung",
    "agitator_nodes:billboard_wall_xn_melden",
    "agitator_nodes:billboard_wall_xn_spray",
    "agitator_nodes:billboard_wall_xp_regierung",
    "agitator_nodes:billboard_wall_xp_melden",
    "agitator_nodes:billboard_wall_xp_spray"}) do
  check("Werbetafel registriert: " .. n,
    minetest.registered_nodes[n] ~= nil, tostring(minetest.registered_nodes[n]))
end
 bb_ids, bb_lookup = {}, {}
for _, n in ipairs({"agitator_nodes:billboard_wall_zn_regierung",
    "agitator_nodes:billboard_wall_zn_melden",
    "agitator_nodes:billboard_wall_zn_spray",
    "agitator_nodes:billboard_wall_zp_regierung",
    "agitator_nodes:billboard_wall_zp_melden",
    "agitator_nodes:billboard_wall_zp_spray",
    "agitator_nodes:billboard_wall_xn_regierung",
    "agitator_nodes:billboard_wall_xn_melden",
    "agitator_nodes:billboard_wall_xn_spray",
    "agitator_nodes:billboard_wall_xp_regierung",
    "agitator_nodes:billboard_wall_xp_melden",
    "agitator_nodes:billboard_wall_xp_spray"}) do
  local id = minetest.get_content_id(n)
  bb_ids[#bb_ids + 1] = id
  bb_lookup[id] = true
end
 bb_placed = 0
for _, vm in ipairs(vm_all) do
  for _, v in ipairs(vm.data) do
    if bb_lookup[v] then bb_placed = bb_placed + 1 end
  end
end
check("Werbetafeln an Hauswaenden platziert", bb_placed >= 1,
  "nur " .. tostring(bb_placed))
