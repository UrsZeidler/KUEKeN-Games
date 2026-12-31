-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Issue #44: Offline-Spieler mit abgelaufener Absitzzeit duerfen
  -- nicht als Ghost in der captured-Tabelle haengen bleiben.
  local saved_running = agitator.level.running
  local saved_players = players_list
  agitator.level.running = false  -- Timer-Globalstep soll nicht arbeiten

  local ghost = make_player("ghostgefangener", {x = 70, y = 1, z = 70})
  ghost:set_hp(20)
  players_list = { ghost }
  players_by_name["ghostgefangener"] = ghost
  TagAgitator.captured.start(ghost)
  local st = TagAgitator.captured.debug_state("ghostgefangener")
  check("Ghost: Setup - Spieler gefangen (#44)",
    st ~= nil and TagAgitator.captured.is_captured("ghostgefangener") == true,
    tostring(st))

  -- Absitzzeit ablaufen lassen und Spieler "disconnecten".
  st.until_ts = os.time() - 1
  players_by_name["ghostgefangener"] = nil
  players_list = {}
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Ghost: abgelaufener Offline-Eintrag wird entfernt (#44)",
    TagAgitator.captured.is_captured("ghostgefangener") == false,
    tostring(TagAgitator.captured.is_captured("ghostgefangener")))

  -- Rejoin: force_release verhindert das Wieder-Einsperren und leert
  -- das (noch gesetzte) Spieler-Meta.
  local returning = make_player("ghostgefangener", {x = 70, y = 1, z = 70})
  returning:set_hp(20)
  returning:get_meta():set_string("tag_agitator_captured",
    tostring(os.time() - 1))
  players_by_name["ghostgefangener"] = returning
  players_list = { returning }
  TagAgitator.captured.reapply(returning)
  check("Ghost: Rejoin nach Ghost-Abbau ist frei (#44)",
    TagAgitator.captured.is_captured("ghostgefangener") == false
      and returning:get_meta():get_string("tag_agitator_captured") == "",
    "captured=" .. tostring(TagAgitator.captured.is_captured("ghostgefangener"))
      .. " meta=" .. returning:get_meta():get_string("tag_agitator_captured"))

  -- Gegengewicht: noch laufende Absitzzeit bleibt offline bestehen
  -- (Eintrag darf nicht voreilig entfernt werden).
  local waiting = make_player("wartender", {x = 80, y = 1, z = 80})
  waiting:set_hp(20)
  players_list = { waiting }
  players_by_name["wartender"] = waiting
  TagAgitator.captured.start(waiting)
  local wst = TagAgitator.captured.debug_state("wartender")
  if wst then wst.until_ts = os.time() + 1000 end
  players_by_name["wartender"] = nil
  players_list = {}
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Ghost: laufende Absitzzeit bleibt offline bestehen (#44)",
    TagAgitator.captured.is_captured("wartender") == true,
    tostring(TagAgitator.captured.is_captured("wartender")))
  -- Aufraeumen: wartenden Spieler wieder online holen und regulär
  -- ueber den Online-Pfad freilassen.
  players_by_name["wartender"] = waiting
  players_list = { waiting }
  local wst2 = TagAgitator.captured.debug_state("wartender")
  if wst2 then wst2.until_ts = os.time() - 1 end
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Ghost: Aufraeumen ueber Online-Pfad (#44)",
    TagAgitator.captured.is_captured("wartender") == false,
    tostring(TagAgitator.captured.is_captured("wartender")))

  players_list = saved_players
  players_by_name["ghostgefangener"] = nil
  players_by_name["wartender"] = nil
  agitator.level.running = saved_running
end

do
  -- Issue #47: rng_for muss das exakte LCG liefern (keine Double-
  -- Rundung ueber 2^53). Referenzwerte mit Python-Big-Ints berechnet
  -- (wahre Integer-Arithmetik, Konstanten a=1103515245, c=12345,
  -- m=2^31-1); der alte Code weicht ab dem zweiten Wert ab.
  local rng_for = agitator_mapgen.rng_for
  local has_rng = type(rng_for) == "function"
  check("RNG: rng_for existiert (fuer Tests exportiert) (#47)",
    has_rng, type(rng_for))
  if has_rng then
    local function seq(li, a, b, n, count)
      local r = rng_for(li, a, b)
      local out = {}
      for i = 1, count do out[i] = r(n) end
      return table.concat(out, ",")
    end
    check("RNG: exakte LCG-Folge (1,0,0) (#47)",
      seq(1, 0, 0, 100, 5) == "82,22,1,49,20", seq(1, 0, 0, 100, 5))
    check("RNG: exakte LCG-Folge (2,5,7) (#47)",
      seq(2, 5, 7, 100, 5) == "59,43,80,0,87", seq(2, 5, 7, 100, 5))
    check("RNG: exakte LCG-Folge (3,123,7) (#47)",
      seq(3, 123, 7, 100, 5) == "89,70,27,15,45", seq(3, 123, 7, 100, 5))
    local r = rng_for(1, 0, 0)
    local f1, f2, f3 = r(), r(), r()
    check("RNG: Float-Rueckgaben exakt (#47)",
      math.abs(f1 - 0.526539693832) < 1e-9
        and math.abs(f2 - 0.240938422382) < 1e-9
        and math.abs(f3 - 0.205139443839) < 1e-9,
      string.format("%.12f/%.12f/%.12f", f1, f2, f3))
    local ra, rb = rng_for(2, 5, 7), rng_for(2, 5, 7)
    local same = true
    for _ = 1, 20 do
      if ra(1000) ~= rb(1000) then same = false end
    end
    check("RNG: deterministisch pro Seed (#47)", same, tostring(same))
  end
end

do
  local name = "sound_settings"
  local p = make_player(name, {x=0, y=1, z=0})
  players_list[#players_list+1] = p
  players_by_name[name] = p
  local pt = {type="node", under=vector.new(16, 1, 12),
    above=vector.new(16, 1, 13)}
  local function start_spray()
    TagAgitator.graffiti.cooldowns[name] = nil
    TagAgitator.graffiti.on_use_spray(nil, p, pt, "LMB")
  end
  TagAgitator.config.spray_shake_sound = "spray_hiss"
  local before = #played_sounds
  start_spray()
  local custom_played = #played_sounds > before
    and played_sounds[#played_sounds].name == "spray_hiss"
  TagAgitator.graffiti.cancel_spray(p)
  TagAgitator.config.spray_shake_sound = "definitiv_nicht_vorhanden"
  before = #played_sounds
  start_spray()
  local missing_silent = #played_sounds == before
  TagAgitator.graffiti.cancel_spray(p)
  TagAgitator.config.spray_shake_sound = "shake_can"
  TagAgitator.graffiti.cooldowns[name] = nil
  check("Sounds: vorhandenener Custom-Spray-Sound wird abgespielt", custom_played)
  check("Sounds: fehlender Custom-Spray-Sound bleibt stumm", missing_silent)
end

do
  agitator.level.running = false
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.place_graffiti(vector.new(6200, 1, 0), vector.new(0,0,1), nil)
  TagAgitator.graffiti.place_graffiti(vector.new(6201, 1, 0), vector.new(0,0,1), nil)
  local removed = TagAgitator.graffiti.clear_all()
  check("Graffiti: clear_all liefert die Anzahl entfernter Symbole", removed == 2,
    tostring(removed))
end

do
  agitator_mapgen.LEVELS[99] = {
    time_limit = 60, required_symbols = 1, cops = 0, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    map = {w=7, h=7, rows={
      "#######", "#HHHHH#", "#HHHHH#", "#HHHHH#",
      "#HHHHH#", "#HHHHH#", "#######"}, meta={}},
  }
  agitator.start_level(99)
  local seed = (99 * 1000003 + 98 * 40503 + 7 * 65599 + 12345) % 2147483647
  seed = (seed * 1103515245 + 12345) % 2147483647
  local height = (2 + seed % 3) * 4
  local origin = agitator_mapgen.level_origin(99)
  local roof = minetest.get_content_id("agitator_nodes:roof")
  local outer = node_at(origin.x + 1, height + 1, origin.z + 1) == roof
  local inner = node_at(origin.x + 2, height + 2, origin.z + 2) == roof
  local center = node_at(origin.x + 3, height + 2, origin.z + 3) == roof
  check("Mapgen: zweiter Dachring liegt innen und nicht in der Mitte",
    outer and inner and not center,
    tostring(outer) .. "/" .. tostring(inner) .. "/" .. tostring(center))
  agitator_mapgen.LEVELS[99] = nil
  agitator.current_level = nil
  agitator.level.running = false
end

do
  agitator_mapgen.LEVELS[99] = {
    time_limit = 60, required_symbols = 1, cops = 1, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    map = {w=5, h=5, rows={".....", ".....", ".....", ".....", "....."}, meta={}},
  }
  local ok, started = pcall(agitator.start_level, 99)
  local cops = 0
  for _, obj in ipairs(objects_list) do
    local ent = obj:get_luaentity()
    local pos = obj:get_pos()
    if not obj.removed and ent and ent.name == "tag_agitator:police"
        and pos and pos.x >= 29400 and pos.x < 29405 then
      cops = cops + 1
    end
  end
  check("Levelstart: fehlende Polizei-Spawns sind crash-frei",
    ok and started == true and agitator.level.running and cops == 0,
    tostring(started) .. "/cops=" .. tostring(cops))
  agitator_mapgen.LEVELS[99] = nil
  agitator.current_level = nil
  agitator.level.running = false
end

do
  local p = make_player("level_cleanup", {x=0, y=1, z=0})
  players_list[#players_list+1] = p
  players_by_name["level_cleanup"] = p
  local function level_entity_count()
    local count = 0
    for _, obj in ipairs(objects_list) do
      local ent = obj:get_luaentity()
      local pos = obj:get_pos()
      if not obj.removed and ent and pos
          and (ent.name == "tag_agitator:police"
            or ent.name == "agitator_npcs:passant"
            or ent.name == "tag_agitator:painter")
          and pos.x >= 0 and pos.x < 128 and pos.z >= 0 and pos.z < 128 then
        count = count + 1
      end
    end
    return count
  end
  local function in_lobby()
    return vector.distance(p:get_pos(), agitator_mapgen.lobby_spawn()) < 0.01
  end

  agitator.start_level(1)
  local before = level_entity_count()
  TagAgitator.police.arrest_player(p)
  agitator.lose_level("Test")
  check("Levelende: Niederlage räumt auf und kehrt in Lobby zurück",
    before > 0 and level_entity_count() == 0 and in_lobby()
      and not TagAgitator.captured.is_captured("level_cleanup")
      and p:get_hp() == 20,
    tostring(before) .. "/" .. tostring(level_entity_count()))

  agitator.start_level(1)
  before = level_entity_count()
  agitator.win_level()
  check("Levelende: normaler Sieg räumt auf und kehrt in Lobby zurück",
    before > 0 and level_entity_count() == 0 and in_lobby()
      and not agitator.level.running,
    tostring(before) .. "/" .. tostring(level_entity_count()))
  agitator.level.start_seq = agitator.level.start_seq + 1
  agitator.level.running = false
end

review_alarm_text = function(p)
  for k, v in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      return v.text
    end
  end
  return nil
end

do
  local p = make_player("alarm_suspicious", {x=6600, y=1, z=8})
  players_list[#players_list+1] = p
  players_by_name["alarm_suspicious"] = p
  local c1o = minetest.add_entity(vector.new(6600, 1, 0), "tag_agitator:police")
  local c2o = minetest.add_entity(vector.new(6600, 1, 4), "tag_agitator:police")
  local c1, c2 = c1o:get_luaentity(), c2o:get_luaentity()
  c1.waypoints, c2.waypoints = nil, nil
  c1.state, c2.state = "PATROL", "PATROL"
  c1.object:set_yaw(0)
  c2.object:set_yaw(0)
  police_def.on_step(c1, 0.2)
  police_def.on_step(c2, 0.2)
  police_def.on_step(c1, 1.0)
  police_def.on_step(c1, 1.0)
  p:set_pos(vector.new(6600, 1, 120))
  police_def.on_step(c2, 1.0)
  police_def.on_step(c2, 1.0)
  local alarm = review_alarm_text(p)
  check("Alarm: SUSPICIOUS-Ende ueberschreibt fremdes ROT nicht",
    c1.state == "CHASE" and c2.state == "PATROL"
      and alarm ~= nil and alarm:find("Verfolgung", 1, true) ~= nil,
    tostring(c1.state) .. "/" .. tostring(c2.state) .. "/" .. tostring(alarm))
  c1o:remove()
  c2o:remove()
end

do
  local p = make_player("alarm_acquired", {x=6700, y=1, z=8})
  players_list[#players_list+1] = p
  players_by_name["alarm_acquired"] = p
  local obj = minetest.add_entity(vector.new(6700, 1, 0), "tag_agitator:police")
  local cop = obj:get_luaentity()
  cop.waypoints = nil
  cop.state = "CHASE"
  cop.target = nil
  cop.last_known = p:get_pos()
  cop.lost_timer = -10
  cop.call_cd = 15
  cop.object:set_yaw(0)
  police_def.on_step(cop, 0.2)
  local alarm = review_alarm_text(p)
  check("Alarm: im CHASE erworbenes Ziel wird registriert",
    cop.chase_name == "alarm_acquired" and alarm ~= nil
      and alarm:find("Verfolgung", 1, true) ~= nil,
    tostring(cop.chase_name) .. "/" .. tostring(alarm))
  p:set_pos(vector.new(6700, 1, 120))
  cop.lost_timer = 6
  police_def.on_step(cop, 0.2)
  alarm = review_alarm_text(p)
  check("Alarm: registrierter Verfolger wird beim Aufgeben abgezogen",
    cop.state == "PATROL" and cop.chase_name == nil and alarm ~= nil
      and alarm:find("Sicher", 1, true) ~= nil,
    tostring(cop.state) .. "/" .. tostring(cop.chase_name) .. "/" .. tostring(alarm))
  obj:remove()
end
