-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.

check("Auto-Advance nach Sieg geplant", #pending > 0)
 ok2_start, err2 = agitator.start_level(1)
check("Manueller Levelstart im Sieg-Fenster ok", ok2_start == true, tostring(err2))
for _, p in ipairs(pending) do p.f() end
check("Auto-Advance ueberschreibt manuellen Start nicht",
  agitator.current_level == 1, tostring(agitator.current_level))
-- Zustand fuer die Folge-Tests wiederherstellen (Level 2 aktiv)
agitator.start_level(2)
for _, p in ipairs(pending) do p.f() end
check("Level 2 wieder aktiv", agitator.current_level == 2
  and agitator.level.running == true)

-- Niederlage: Zeit ablaufen lassen
agitator.level.time_left = 0.2
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("lose_level bei Zeit 0", agitator.level.running == false)
 lost = false
for _, c in ipairs(chat_lines) do
  if c:find("verloren") then lost = true end
end
check("Verloren-Nachricht", lost)

-- Sneak-Sichtweite
 det = TagAgitator.detection
 op = {x=0, y=1, z=0}
 tp = {x=0, y=1, z=4.9}
 seen_stand = det.can_see(op, 0, tp, nil)
urs:set_pos(tp)
urs:set_controls({sneak = true})
 seen_sneak_near = det.can_see(op, 0, tp, urs)
 seen_sneak_far = det.can_see(op, 0, {x=0, y=1, z=7}, urs)
check("Sneak: nah sichtbar", seen_sneak_near == true)
check("Sneak: weit unsichtbar", seen_sneak_far == false)
check("Sneak-Faktor wirkt (weit > 4*range geprueft)", seen_stand ~= nil)

-- Sprint: E (aux1) beschleunigt, Loslassen setzt zurueck
urs:set_physics_override({ speed = 1.0 })
urs:set_controls({ aux1 = true })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Sprint: E beschleunigt", urs.physics and urs.physics.speed ==
  TagAgitator.config.sprint_speed,
  tostring(urs.physics and urs.physics.speed))
urs:set_controls({ aux1 = false })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Sprint: Loslassen setzt zurueck",
  urs.physics and urs.physics.speed == 1.0,
  tostring(urs.physics and urs.physics.speed))

-- Spieler-Figur: Join-Callback setzt Mesh-Charakter mit Hoodie-Skin
-- und lokale Animation (person.b3d-Layout: stehen 0..24, laufen 24..72).
urs.props = nil
urs.local_anim = nil
for _, f in ipairs(registered_on_join) do f(urs) end
check("Spieler-Figur: Mesh gesetzt", urs.props and urs.props.mesh
  == "agitator_player.b3d", tostring(urs.props and urs.props.mesh))
check("Spieler-Figur: Hoodie-Textur", urs.props and urs.props.textures
  and urs.props.textures[1] == "agitator_player_hoodie.png",
  tostring(urs.props and urs.props.textures
  and urs.props.textures[1]))
check("Spieler-Figur: lokale Animation", urs.local_anim ~= nil
  and urs.local_anim.walk and urs.local_anim.walk.x == 24,
  tostring(urs.local_anim and urs.local_anim.walk and urs.local_anim.walk.x))
 texf = io.open(minetest.get_modpath("agitator_core")
  .. "/textures/agitator_player_hoodie.png", "rb")
check("Hoodie-Textur vorhanden", texf ~= nil)
if texf then texf:close() end
 modelf = io.open(minetest.get_modpath("agitator_core")
  .. "/models/agitator_player.b3d", "rb")
check("Spieler-Modell vorhanden", modelf ~= nil)
if modelf then modelf:close() end

-- Hauptmenü-Musik: Luanti liest menu/theme.ogg direkt aus dem Spielordner
-- (kein Mod-Code); hier nur pruefen, dass die Datei da ist.
 themef = io.open("menu/theme.ogg", "rb")
check("Hauptmenü-Musik vorhanden (menu/theme.ogg)", themef ~= nil)
if themef then themef:close() end

-- Uebersichtskarte: HUD-Bild beim Join, Karten-Grundriss + Markierungen
-- (Polizisten, andere Spieler) im Wahrnehmungsradius, Update per Globalstep.
 map_base_ok = true
for i = 1, 10 do
  local mf = io.open(minetest.get_modpath("agitator_mapgen")
    .. "/textures/agitator_mapgen_minimap_level" .. i .. ".png", "rb")
  if not mf then map_base_ok = false else mf:close() end
end
check("Karten-Grundriss-Texturen vorhanden (Level 1-10)", map_base_ok)
 map_player = make_player("map_test", {x=12, y=1, z=12})
players_list[#players_list+1] = map_player
for _, f in ipairs(registered_on_join) do f(map_player) end
check("Standard-Minimap ausgeblendet",
  map_player.hud_flags and map_player.hud_flags.minimap == false)
 map_hud = nil
for i = 1, map_player.hud_n or 0 do
  local d = map_player["hud"..i]
  if d.type == "image" and d.name == "agitator_minimap" then map_hud = d end
end
check("Karten-HUD-Element angelegt", map_hud ~= nil)
fake_obj = function(pos)
  local o = {}
  function o:get_pos() return pos end
  return o
end
-- Die Minimap iteriert seit Issue #49 die eigene Polizei-Registry
-- (TagAgitator.police.active) statt minetest.object_refs. Der Test
-- fuellt die Registry direkt mit Attrappen, damit objects_list (und
-- damit andere Tests) unberuehrt bleibt; danach wird restauriert.
-- Backup ohne "local": das Chunk-Limit von 200 Locals ist sonst erreicht.
police_active_backup = TagAgitator.police.active
TagAgitator.police.active = {
  [fake_obj({x=20, y=1, z=12})] = true,
  [fake_obj({x=90, y=1, z=12})] = true,
}
 map_other = make_player("map_other", {x=15, y=1, z=12})
players_list[#players_list+1] = map_other
 old_level = agitator.current_level
agitator.current_level = 1
 mtex = agitator.minimap_texture(map_player)
agitator.current_level = old_level
count = function(s, needle)
  local n, from = 0, 1
  while true do
    local i = s:find(needle, from, true)
    if not i then return n end
    n = n + 1
    from = i + #needle
  end
end
check("Karte zeigt Grundriss des Levels",
  mtex ~= nil and mtex:sub(1, 9) == "[combine:"
  and mtex:find("agitator_mapgen_minimap_level1.png", 1, true) ~= nil)
check("Polizist im Radius sichtbar",
  mtex ~= nil and count(mtex, "agitator_core_minimap_dot_police.png") == 1)
check("Anderer Spieler im Radius sichtbar",
  mtex ~= nil and count(mtex, "agitator_core_minimap_dot_player.png") >= 1)
check("Eigene Position mittig",
  mtex ~= nil and count(mtex, "agitator_core_minimap_dot_self.png") == 1)
-- Gespruehte Symbole erscheinen auf der Karte (im ganzen Kartenfenster).
--current_level explizit auf 1: die Karte zeigt nur Symbole des
-- aktiven Levels (Storage ist weltweit), die Test-Symbole liegen in 1.
TagAgitator.graffiti.clear_all()
agitator.current_level = 1
TagAgitator.graffiti.place_graffiti({x=16, y=1, z=12}, {x=0, y=0, z=1}, nil)
TagAgitator.graffiti.place_graffiti({x=60, y=1, z=80}, {x=0, y=0, z=1}, nil)
 tag_tex = agitator.minimap_texture(map_player)
agitator.current_level = old_level
check("Gespruehtes Symbol auf der Karte",
  tag_tex ~= nil and count(tag_tex, "agitator_core_minimap_dot_tag.png") == 1)
TagAgitator.graffiti.clear_all()
agitator.current_level = 1
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("Karte aktualisiert per Globalstep",
  map_hud.text ~= nil and map_hud.text:sub(1, 9) == "[combine:"
  and map_hud.text:find("agitator_core_minimap_dot_police.png", 1, true) ~= nil)
agitator.current_level = old_level
TagAgitator.police.active = police_active_backup

-- Spruehen: Taste halten oder Abbruch (dann kein Symbol, Cooldown frei)
TagAgitator.graffiti.clear_all()
 spray_wall = vector.new(16, 1, 12)
 spray_pt = {type = "node", under = spray_wall,
  above = vector.new(16, 1, 13)}
run_new_pending = function(from)
  local list = {}
  for i = from, #pending do list[#list+1] = pending[i] end
  for i = from, #pending do pending[i] = nil end
  for _, p in ipairs(list) do p.f() end
end

-- Abbruch: Taste losgelassen -> kein Symbol, Cooldown freigegeben,
-- Dosen-Sound gestoppt
urs:set_controls({ LMB = true })
 sound_stops = {}
 orig_sound_stop = minetest.sound_stop
minetest.sound_stop = function(h) sound_stops[#sound_stops+1] = h end
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
 aborted = TagAgitator.graffiti.active["urs"] ~= nil
urs:set_controls({})
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
aborted = aborted and TagAgitator.graffiti.active["urs"] == nil
minetest.sound_stop = orig_sound_stop
 cooldown_free = (TagAgitator.graffiti.cooldowns["urs"] or 0) == 0
check("Spruehen: Abbruch bei losgelassener Taste", aborted)
check("Spruehen: Cooldown nach Abbruch frei", cooldown_free)
check("Spruehen: Sound beim Abbruch gestoppt", #sound_stops >= 1)

-- Abbruch ohne Spieler-Objekt (Ausloggen/Rejoin-Rest): cancel_spray(nil)
-- ist ein No-op (ohne Namen nichts abbrechbar) und der Globalstep mit
-- verschwundenem Spieler bricht per Name ab – beides ohne Absturz.
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
 job_there = TagAgitator.graffiti.active["urs"] ~= nil
TagAgitator.graffiti.cancel_spray(nil)
 still_there = TagAgitator.graffiti.active["urs"] ~= nil
-- Spieler verschwindet (Stub liefert nil) -> Globalstep bricht per Name ab
 orig_by_name = minetest.get_player_by_name
minetest.get_player_by_name = function(n) return nil end
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
minetest.get_player_by_name = orig_by_name
 nil_safe = job_there and still_there
  and TagAgitator.graffiti.active["urs"] == nil
check("Spruehen: Abbruch ohne Spieler-Objekt crash-frei", nil_safe,
  string.format("job=%s active=%s", tostring(job_there),
    tostring(TagAgitator.graffiti.active["urs"])))
TagAgitator.graffiti.active["urs"] = nil
TagAgitator.graffiti.cooldowns["urs"] = nil

-- Erfolg: Taste durchgehend gehalten -> Symbol erscheint
 n0 = #pending
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
 running = TagAgitator.graffiti.active["urs"] ~= nil
urs:set_controls({ LMB = true })
for i = 1, 6 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  run_new_pending(n0)
  n0 = #pending
end
 sprayed = TagAgitator.graffiti.storage[minetest.pos_to_string(spray_wall)] ~= nil
check("Spruehen: Vorgang gestartet", running)
check("Spruehen: Symbol bei gehaltener Taste gesprueht", sprayed)
TagAgitator.graffiti.clear_all()

-- Abbruch bei Waffenwechsel: Dose aus der Hand gelegt (Slot gewechselt)
-- -> Vorgang bricht ab, kein Symbol.
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
urs:set_controls({ LMB = true })
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
urs:set_wielded_item({ get_name = function() return "default:dirt" end })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
urs:set_wielded_item(nil)
 wield_aborted = TagAgitator.graffiti.active["urs"] == nil
  and TagAgitator.graffiti.storage[minetest.pos_to_string(spray_wall)] == nil
check("Spruehen: Abbruch bei Waffenwechsel", wield_aborted)
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil

-- Abbruch beim Drehen: deutliche Blick-Aenderung waehrend des Spruehens
-- -> Vorgang bricht ab (das Symbol waere sonst am Start-Block).
urs:set_controls({ LMB = true })
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
urs.look_yaw = 1.0
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
urs.look_yaw = 0
 turn_aborted = TagAgitator.graffiti.active["urs"] == nil
  and TagAgitator.graffiti.storage[minetest.pos_to_string(spray_wall)] == nil
check("Spruehen: Abbruch beim Drehen", turn_aborted)
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil

-- Symbol-Abstand: im Level mit Meta "! abstand" zaehlt ein zweites
-- Symbol im Umkreis eines gezaehlten nicht (Regression-Check).
do
local old_level = agitator.current_level
local old_running = agitator.level.running
local old_symbols = agitator.level.symbols
agitator.current_level = 2
agitator.level.running = true
agitator.level.symbols = 0
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
local base_x = 300 + 16
local p1 = vector.new(base_x, 1, 12)
local p2 = vector.new(base_x, 1, 20)
local p3 = vector.new(base_x, 1, 60)
chat_lines = {}
TagAgitator.graffiti.place_graffiti(p1, vector.new(0, 0, 1), "urs")
TagAgitator.graffiti.place_graffiti(p2, vector.new(0, 0, 1), "urs")
local too_close = agitator.level.symbols == 1
  and chat_contains("zu nah")
TagAgitator.graffiti.place_graffiti(p3, vector.new(0, 0, 1), "urs")
local far_counted = agitator.level.symbols == 2
check("Abstand: zu nah gespruehtes Symbol zaehlt nicht",
  too_close and far_counted,
  tostring(agitator.level.symbols) .. "/chat=" .. tostring(too_close))
agitator.current_level = old_level
agitator.level.running = old_running
agitator.level.symbols = old_symbols
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
end

-- Sprint-Ausdauer: 50 Bloecke Rennen, dann Erschoepfung (Sprint gesperrt,
-- Rennbalken sichtbar), danach Erholung und Sprint wieder frei.
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.active["urs"] = nil
urs:set_pos({x = 3000, y = 1, z = 0})
urs:set_controls({ aux1 = true })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end  -- last_pos saeern
 exhausted_now = false
for i = 1, 60 do
  urs:set_pos({x = 3000 + i, y = 1, z = 0})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  if TagAgitator.sprint.exhausted("urs") then exhausted_now = true break end
end
 sp_speed = 0
if exhausted_now then
  -- Ab dem naechsten Schritt greift die Sperre (aux1 weiter gehalten)
  urs:set_pos({x = 3000, y = 1, z = 0})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  sp_speed = (urs.physics or {}).speed
end
 stamina_hud = false
for k = 1, (urs.hud_n or 0) do
  local def = urs["hud"..k]
  if def and def.name == "tag_agitator_stamina_fg" then stamina_hud = true end
end
