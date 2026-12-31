-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
check = function(name, cond, detail)
  results[#results+1] = {name = name, ok = cond, detail = detail or ""}
end
 urs = players_by_name["urs"]
 police_def = registered_entities["tag_agitator:police"]
-- Chunk 1 baut players_list fuer die Spielerzahl-Tests neu (extra1..n);
-- urs fuer die Sicht-Tests wieder aufnehmen.
 urs_in_list = false
for _, p in ipairs(players_list) do
  if p == urs then urs_in_list = true end
end
if not urs_in_list then players_list[#players_list + 1] = urs end

-- Gefangene (Passanten-Modus) koennen nicht spruehen: on_use_spray
-- bricht ab, bevor ein Vorgang startet oder ein Symbol gezaehlt wird.
do
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
TagAgitator.graffiti.active["urs"] = nil
agitator.level.running = true
agitator.level.symbols = 0
urs:set_pos({x = 3000, y = 1, z = 10})
urs:set_hp(20)
urs:set_wielded_item(
  { get_name = function() return "tag_agitator:spray_can" end })
TagAgitator.captured.start(urs, nil)
TagAgitator.graffiti.on_use_spray(nil, urs,
  { type = "node", under = vector.new(3001, 1, 10),
    above = vector.new(3001, 1, 11) }, "LMB")
check("Gefangen: Spruehen blockiert",
  TagAgitator.graffiti.active["urs"] == nil
  and agitator.level.symbols == 0,
  tostring(TagAgitator.graffiti.active["urs"] ~= nil) .. "/symbols="
    .. tostring(agitator.level.symbols))
TagAgitator.captured.release(urs, "time")
TagAgitator.graffiti.on_use_spray(nil, urs,
  { type = "node", under = vector.new(3001, 1, 10),
    above = vector.new(3001, 1, 11) }, "LMB")
check("Gefangen: nach Freilassung sprueht es wieder",
  TagAgitator.graffiti.active["urs"] ~= nil,
  tostring(TagAgitator.graffiti.active["urs"] ~= nil))
TagAgitator.graffiti.cancel_spray(urs)
TagAgitator.graffiti.active["urs"] = nil
TagAgitator.graffiti.clear_all()
agitator.level.symbols = 0
TagAgitator.hud.hide_captured(urs)
end

-- Meta "! abstand" gilt in ALLEN Levels (Regression 2026-12-19: vorher
-- hatte nur Level 2 das Meta, Level 1/3 zaehlten ohne Mindestabstand).
do
for _, lvl in ipairs({1, 3, 4}) do
  TagAgitator.graffiti.clear_all()
  agitator.level.running = true
  agitator.level.symbols = 0
  agitator.current_level = lvl
  local pts = agitator_mapgen.street_points(lvl)
  local nah, fern = nil, nil
  for _, p in ipairs(pts) do
    local d = vector.distance(p, pts[1])
    if not nah and d > 0.1 and d < 20 then nah = p end
    if not fern and d > 25 then fern = p end
  end
  check("Abstand Level " .. lvl .. ": Test-Punkte gefunden",
    nah ~= nil and fern ~= nil)
  if nah and fern then
    TagAgitator.graffiti.place_graffiti(pts[1], {x=0, y=0, z=1}, nil)
    TagAgitator.graffiti.place_graffiti(nah, {x=0, y=0, z=1}, nil)
    check("Abstand Level " .. lvl .. ": zu nah nicht gezaehlt",
      agitator.level.symbols == 1, tostring(agitator.level.symbols))
    TagAgitator.graffiti.place_graffiti(fern, {x=0, y=0, z=1}, nil)
    check("Abstand Level " .. lvl .. ": entfernt gezaehlt",
      agitator.level.symbols == 2, tostring(agitator.level.symbols))
  end
  TagAgitator.graffiti.clear_all()
  agitator.level.symbols = 0
end
agitator.current_level = 2
end

-- Hoeren: Dosenschuetteln dreht PATROL-Patrouillen im Hoer-Radius zur
-- Quelle; CHASE-Patrouillen lassen sich nicht ablenken.
do
local hear_o = minetest.add_entity({x=3000, y=1, z=30}, "tag_agitator:police")
local chase_o = minetest.add_entity({x=3000, y=1, z=34}, "tag_agitator:police")
local hear_e = hear_o and hear_o:get_luaentity()
local chase_e = chase_o and chase_o:get_luaentity()
check("Hoeren: Test-Patrouillen da", hear_e ~= nil and chase_e ~= nil)
if hear_e and chase_e then
  hear_e.state = "PATROL"
  chase_e.state = "CHASE"
  local turned = TagAgitator.police.hear_sound({x=3000, y=1, z=40})
  check("Hoeren: PATROL-Patrouille dreht zur Quelle",
    hear_e.look_target ~= nil and (hear_e.look_timer or 0) > 0,
    tostring(hear_e.look_target) .. "/" .. tostring(hear_e.look_timer))
  check("Hoeren: CHASE-Patrouille nicht abgelenkt",
    chase_e.look_target == nil, tostring(chase_e.look_target))
  check("Hoeren: Rueckgabewert zaehlt gedrehte Patrouillen", turned == 1,
    tostring(turned))
end
end

-- Sicht-Eskalation: Sichtung macht SUSPICIOUS (GELB), gehaltener
-- Blickkontakt ueber SUSPICION_TIME (1,5 s) eskaliert zu CHASE (ROT).
do
local esc_o = minetest.add_entity({x=2000, y=1, z=0}, "tag_agitator:police")
local esc = esc_o and esc_o:get_luaentity()
check("Eskalation: Test-Patrouille da", esc ~= nil)
if esc then
  esc.waypoints = nil
  esc.state = "PATROL"
  urs:set_pos({x=2000, y=1, z=8})
  urs:set_hp(20)
  TagAgitator.captured.release(urs, "time")
  police_def.on_step(esc, 0.2)
  check("Eskalation: Sichtung macht SUSPICIOUS",
    esc.state == "SUSPICIOUS" and esc.target == urs,
    tostring(esc.state))
  police_def.on_step(esc, 1.0)
  check("Eskalation: unter 1,5 s noch SUSPICIOUS",
    esc.state == "SUSPICIOUS", tostring(esc.state))
  police_def.on_step(esc, 1.0)
  check("Eskalation: nach 1,5 s CHASE",
    esc.state == "CHASE", tostring(esc.state))
  local alarm_txt = nil
  for k, h in pairs(urs) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(h) == "table" and h.name == "tag_agitator_alarm" then
      alarm_txt = h.text
    end
  end
  check("Eskalation: ROT-Alarm im HUD",
    alarm_txt ~= nil and alarm_txt:find("Verfolgung", 1, true) ~= nil,
    tostring(alarm_txt))
  TagAgitator.hud.set_alarm(urs, "sicher")
end
end

-- HUD-Alarm (Annäherungs-Anzeige): kompletter Lebenszyklus ueber die
-- echte Zustandsmaschine der Patrouille - GRUEN (sicher), GELB
-- (Verdacht), ROT (Verfolgung), Entkommen zurueck auf GRUEN. Deckt die
-- bisherigen Fehlerquellen ab: haengender ROT-Alarm nach Entkommen,
-- doppelte Alarm-Elemente und verlorener Zustand nach Rejoin.
do
local hud_p = make_player("hud_alarm", {x=2500, y=1, z=8})
players_list[#players_list+1] = hud_p
players_by_name["hud_alarm"] = hud_p

local function alarm_element(p)
  for k, v in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      return v
    end
  end
  return nil
end
local function alarm_count(p)
  local n = 0
  for k, v in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      n = n + 1
    end
  end
  return n
end

-- Grundzustand: GRUEN (wie beim Join)
TagAgitator.hud.reset_alarm(hud_p)
local el = alarm_element(hud_p)
check("Alarm: Start GRUEN", el ~= nil
  and el.text:find("Sicher", 1, true) ~= nil and el.number == 0x55ff55,
  tostring(el and el.text))

local cop_o = minetest.add_entity({x=2500, y=1, z=0}, "tag_agitator:police")
local cop = cop_o and cop_o:get_luaentity()
check("Alarm: Test-Patrouille da", cop ~= nil)
if cop then
  cop.waypoints = nil
  cop.state = "PATROL"
  cop.object:set_yaw(0)

  -- Annäherung: Sichtkontakt macht GELB (Verdacht)
  police_def.on_step(cop, 0.2)
  el = alarm_element(hud_p)
  check("Alarm: GELB bei Verdacht", cop.state == "SUSPICIOUS"
    and el ~= nil and el.text:find("Verdacht", 1, true) ~= nil
    and el.number == 0xffaa00, tostring(el and el.text))
  check("Alarm: kein doppeltes Element bei GELB", alarm_count(hud_p) == 1)

  -- 1,5 s Blickkontakt: ROT (Verfolgung)
  police_def.on_step(cop, 1.0)
  police_def.on_step(cop, 1.0)
  el = alarm_element(hud_p)
  check("Alarm: ROT bei Verfolgung", cop.state == "CHASE"
    and el ~= nil and el.text:find("Verfolgung", 1, true) ~= nil
    and el.number == 0xff5555, tostring(el and el.text))
  check("Alarm: kein doppeltes Element bei ROT", alarm_count(hud_p) == 1)

  -- Entkommen: Sichtkontakt verlieren -> Ruf + Suche -> Aufgabe:
  -- die Anzeige muss zurueck auf GRUEN gehen (nicht haengen bleiben)
  hud_p:set_pos({x=2500, y=1, z=120})
  for _ = 1, 24 do police_def.on_step(cop, 1.0) end
  check("Alarm: Patrouille nach Verlust zurueck in PATROL",
    cop.state == "PATROL", tostring(cop.state))
  el = alarm_element(hud_p)
  check("Alarm: GRUEN nach Entkommen", el ~= nil
    and el.text:find("Sicher", 1, true) ~= nil and el.number == 0x55ff55,
    tostring(el and el.text))
  check("Alarm: kein doppeltes Element nach Entkommen",
    alarm_count(hud_p) == 1)

  -- Wiederholtes PATROL ohne Sichtkontakt: keine HUD-Spam-Neuanlage
  for _ = 1, 5 do police_def.on_step(cop, 0.2) end
  check("Alarm: ruhiges PATROL ohne Neuanlage",
    alarm_count(hud_p) == 1, tostring(alarm_count(hud_p)))

  -- Zwei Patrouillen jagen denselben Spieler: gibt EINE auf, darf der
  -- Alarm nicht auf GRUEN zurueckfallen (die andere jagt noch).
  local cop2_o = minetest.add_entity({x=2500, y=1, z=4}, "tag_agitator:police")
  local cop2 = cop2_o and cop2_o:get_luaentity()
  if cop2 then
    cop2.waypoints = nil
    cop2.state = "PATROL"
    cop2.object:set_yaw(0)
    hud_p:set_pos({x=2500, y=1, z=8})
    police_def.on_step(cop, 0.2)
    police_def.on_step(cop2, 0.2)
    police_def.on_step(cop, 1.6)
    police_def.on_step(cop2, 1.6)
    check("Alarm: beide Patrouillen in CHASE",
      cop.state == "CHASE" and cop2.state == "CHASE",
      tostring(cop.state) .. "/" .. tostring(cop2.state))
    el = alarm_element(hud_p)
    check("Alarm: ROT bei zwei Verfolgern", el ~= nil
      and el.text:find("Verfolgung", 1, true) ~= nil, tostring(el and el.text))

    -- nur die zweite Patrouille verliert den Spieler: ROT bleibt
    hud_p:set_pos({x=2500, y=1, z=120})
    for _ = 1, 24 do police_def.on_step(cop2, 1.0) end
    check("Alarm: zweite Patrouille in PATROL",
      cop2.state == "PATROL", tostring(cop2.state))
    el = alarm_element(hud_p)
    check("Alarm: ROT bleibt solange die erste jagt", el ~= nil
      and el.text:find("Verfolgung", 1, true) ~= nil, tostring(el and el.text))

    -- jetzt gibt auch die erste auf: GRUEN
    for _ = 1, 24 do police_def.on_step(cop, 1.0) end
    el = alarm_element(hud_p)
    check("Alarm: GRUEN nachdem die letzte aufgibt", el ~= nil
      and el.text:find("Sicher", 1, true) ~= nil, tostring(el and el.text))
  end

  -- Verhaftung (echter Pfad ueber arrest_player): NPC-Status (blau)
  TagAgitator.police.arrest_player(hud_p)
  el = alarm_element(hud_p)
  check("Alarm: NPC-Status gefangen", el ~= nil
    and el.text:find("Getarnt", 1, true) ~= nil and el.number == 0x5599ff,
    tostring(el and el.text))
  check("Alarm: Gefangener hat NPC statt GRUEN",
    TagAgitator.captured.is_captured("hud_alarm") == true)
  TagAgitator.captured.release(hud_p, "time")

  -- Rejoin-Simulation: HUD-Zustand weg -> neuer Alarm muss angelegt
  -- werden (hud.clear loescht beim Leaveplayer die IDs)
  for _, cb in ipairs(registered_on_leave) do cb(hud_p) end
  for _, cb in ipairs(registered_on_join) do cb(hud_p) end
  el = alarm_element(hud_p)
  check("Alarm: nach Rejoin wieder GRUEN angelegt", el ~= nil
    and el.text:find("Sicher", 1, true) ~= nil,
    tostring(el and el.text))
end
end

-- Persistenz: gezaehlte Graffiti landen sofort im mod_storage
-- (ueberleben Serverneustarts), clear_all raeumt den Storage leer.
do
TagAgitator.graffiti.clear_all()
agitator.level.running = true
agitator.level.symbols = 0
local pers = agitator_mapgen.street_points(2)
TagAgitator.graffiti.place_graffiti(pers[1], {x=0, y=0, z=1}, nil)
local key = minetest.pos_to_string(pers[1])
local raw = minetest.get_mod_storage():get_string("graffiti")
local back = minetest.deserialize(raw)
check("Persistenz: Symbol im Storage",
  TagAgitator.graffiti.storage[key] ~= nil
  and back ~= nil and back[key] ~= nil,
  tostring(raw))
TagAgitator.graffiti.clear_all()
local raw2 = minetest.get_mod_storage():get_string("graffiti")
local back2 = minetest.deserialize(raw2)
check("Persistenz: clear_all leert Storage",
  TagAgitator.graffiti.storage[key] == nil
  and back2 ~= nil and next(back2) == nil,
  tostring(raw2))
agitator.level.symbols = 0
end

-- Statische Checks: Default-Sounds muessen als .ogg existieren
-- (fehlende Dateien = stiller Mod, fällt im Spiel nicht auf).
