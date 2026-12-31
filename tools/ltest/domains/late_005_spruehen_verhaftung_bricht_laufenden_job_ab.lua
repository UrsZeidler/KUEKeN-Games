-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  local name = "spray_lifecycle"
  local p = make_player(name, {x=0, y=1, z=0})
  players_list[#players_list+1] = p
  players_by_name[name] = p
  local pt = {type="node", under=vector.new(16, 1, 12),
    above=vector.new(16, 1, 13)}
  local key = minetest.pos_to_string(pt.under)
  agitator.start_level(1)
  TagAgitator.graffiti.cooldowns[name] = nil
  p:set_controls({LMB=true})
  TagAgitator.graffiti.on_use_spray(nil, p, pt, "LMB")
  local job = TagAgitator.graffiti.active[name]
  TagAgitator.police.arrest_player(p)
  check("Spruehen: Verhaftung bricht laufenden Job ab",
    job ~= nil and job.finished and TagAgitator.graffiti.active[name] == nil
      and TagAgitator.graffiti.storage[key] == nil)
  TagAgitator.captured.release_all()
  agitator.start_level(1)
  TagAgitator.graffiti.cooldowns[name] = nil
  TagAgitator.graffiti.on_use_spray(nil, p, pt, "LMB")
  job = TagAgitator.graffiti.active[name]
  agitator.start_level(1)
  check("Spruehen: Levelrestart bricht laufenden Job ab",
    job ~= nil and job.finished and TagAgitator.graffiti.active[name] == nil
      and TagAgitator.graffiti.storage[key] == nil)
  p:set_controls({})
  agitator.level.running = false
  TagAgitator.graffiti.clear_all()
end



-- Tageszeit (Issue #29): Zeit steht still, Grundstellung 0.5 (Mittag),
-- Lobby-Rueckkehr stellt 0.5 wieder her, laufendes Level bleibt unberuehrt.
do
local function last_timeofday()
  return timeofday_log[#timeofday_log]
end
check("Tageszeit: Mod-Start stellt Mittag",
  #timeofday_log >= 1 and last_timeofday() == 0.5,
  tostring(#timeofday_log) .. "/" .. tostring(last_timeofday()))
local log_len = #timeofday_log
local tp = make_player("time_joiner", {x=2800, y=1, z=8})
players_list[#players_list+1] = tp
players_by_name["time_joiner"] = tp
server_privs["time_joiner"] = false
tp:get_meta():set_string("agitator_gender", "m")
-- laeuft ein Level, darf die Zeit nicht angefasst werden
-- (Zeit ist an das Level gebunden)
agitator.level.running = true
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Join im laufenden Level laesst Zeit unberuehrt",
  #timeofday_log == log_len, tostring(#timeofday_log) .. "/" .. tostring(log_len))
-- Niederlage -> Lobby-Rueckkehr stellt Mittag
agitator.level.running = true
timeofday_log = {}
agitator.lose_level("test")
check("Tageszeit: Niederlage (Lobby) stellt Mittag",
  last_timeofday() == 0.5, tostring(last_timeofday()))
agitator.level.running = false
-- Join in der Lobby (Bindung geloest): Grundstellung wird gesichert
log_len = #timeofday_log
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Join in der Lobby stellt Mittag",
  #timeofday_log > log_len and last_timeofday() == 0.5,
  tostring(#timeofday_log) .. "/" .. tostring(last_timeofday()))

-- ! tageszeit: Meta wird geparst (Default 0.5, geclamped 0..1),
-- Levelstart setzt die Level-Zeit, finaler Sieg laesst sie stehen.
check("Tageszeit: Level-Meta geparst",
  agitator_mapgen.LEVELS[2].tageszeit == 0.5,
  tostring(agitator_mapgen.LEVELS[2].tageszeit))
check("Tageszeit: Level 4 ist Nacht (0.95)",
  agitator_mapgen.LEVELS[4].tageszeit == 0.95,
  tostring(agitator_mapgen.LEVELS[4].tageszeit))
local log_len2 = #timeofday_log
agitator.level.running = false
agitator.start_level(1)
check("Tageszeit: Levelstart setzt Level-Zeit",
  #timeofday_log > log_len2 and timeofday_log[#timeofday_log]
    == agitator_mapgen.LEVELS[1].tageszeit,
  tostring(timeofday_log[#timeofday_log]))
-- finaler Sieg: Zeit des Levels bleibt (kein Lobby-Reset)
timeofday_log = {}
agitator.current_level = #agitator_mapgen.LEVELS
agitator.level.running = true
agitator.level.symbols = agitator_mapgen.LEVELS[#agitator_mapgen.LEVELS].required_symbols
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Tageszeit: finaler Sieg laesst Level-Zeit stehen",
  agitator.level.running == false and #timeofday_log == 0,
  tostring(#timeofday_log))

-- Rejoin nach dem finalen Sieg (P1, Review PR #30): Zeit bleibt an das
-- Level gebunden, der Join-Handler darf sie nicht auf Mittag ziehen.
local rejoin_len = #timeofday_log
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Rejoin nach finalem Sieg laesst Zeit stehen",
  #timeofday_log == rejoin_len,
  tostring(#timeofday_log) .. "/" .. tostring(rejoin_len))

-- Join waehrend des asynchronen Levelbaus (P1, Review PR #30):
-- emerge_area haelt den Callback zurueck (running=false, Zeit aber
-- an das Level gebunden) - ein Join darf die Nachtzeit nicht ziehen.
local orig_emerge = minetest.emerge_area
local held_cb
minetest.emerge_area = function(p1, p2, cb) held_cb = cb end
agitator.level.running = false
agitator.start_level(4)
check("Bau-Fenster: running false, Zeit gebunden",
  agitator.level.running == false and agitator.level.time_locked == true,
  tostring(agitator.level.time_locked))
local build_len = #timeofday_log
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Join im Levelbau ueberschreibt Zeit nicht",
  #timeofday_log == build_len,
  tostring(#timeofday_log) .. "/" .. tostring(build_len))
-- Bau abschliessen (ein Callback mit calls_remaining == 0)
minetest.emerge_area = orig_emerge
held_cb(nil, nil, 0)
check("Bau-Fenster: Level laeuft nach Bauabschluss",
  agitator.level.running == true, tostring(agitator.level.running))
agitator.level.running = false

agitator.start_level(2)
for _, f in ipairs(pending) do f.f() end
end

-- Spieler-Animation fuer Beobachter (Issue #32): der Globalstep in
-- agitator_core schaltet anhand der Geschwindigkeit zwischen stehen
-- (0..24) und laufen (24..72) um; reset_player_anim setzt nach
-- Properties-Wechsel (Tarnung, Geschlecht) wieder Stand.
do
  local ap = make_player("anim_watch", {x=675, y=1, z=76})
  local saved_players = players_list
  players_list = {ap}
  agitator.level.running = false
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Spieler-Anim: Stand ohne Bewegung",
    ap.anim and ap.anim.frames
      and ap.anim.frames.x == 0 and ap.anim.frames.y == 24,
    tostring(ap.anim and ap.anim.frames
      and (ap.anim.frames.x .. "," .. ap.anim.frames.y)))
  ap.vel = {x=2, y=0, z=0}
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Spieler-Anim: Laufen bei Bewegung",
    ap.anim and ap.anim.frames
      and ap.anim.frames.x == 24 and ap.anim.frames.y == 72,
    tostring(ap.anim and ap.anim.frames
      and (ap.anim.frames.x .. "," .. ap.anim.frames.y)))
  agitator.reset_player_anim(ap)
  check("Spieler-Anim: reset setzt Stand",
    ap.anim and ap.anim.frames and ap.anim.frames.x == 0,
    tostring(ap.anim and ap.anim.frames and ap.anim.frames.x))
  ap.vel = {x=0, y=0, z=0}
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Spieler-Anim: Stoppen kehrt zu Stand zurueck",
    ap.anim and ap.anim.frames
      and ap.anim.frames.x == 0 and ap.anim.frames.y == 24,
    tostring(ap.anim and ap.anim.frames
      and (ap.anim.frames.x .. "," .. ap.anim.frames.y)))
  players_list = saved_players
end

do
  -- Issue #40: Zwei start_level-Aufrufe im Bau-Fenster - der ueberholte
  -- Bau darf weder Voxel schreiben noch on_done ausfuehren (keine
  -- doppelten Entities/Teleports, kein Entities-Zweier-Level-Mischmasch).
  -- emerge_area haelt beide Callbacks zurueck; abgearbeitet wird in
  -- umgekehrter Reihenfolge (neuerer Bau zuerst), wie es auch auf einem
  -- echten Server vorkommen kann.
  local orig_emerge = minetest.emerge_area
  local held = {}
  minetest.emerge_area = function(p1, p2, cb) held[#held + 1] = cb end
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_spawn = agitator.level.spawn_pos
  local saved_time_left = agitator.level.time_left
  local saved_symbols = agitator.level.symbols
  local saved_locked = agitator.level.time_locked
  local saved_players = players_list

  -- Deterministischer Ausgangszustand: keine Polizei/Passanten mehr da.
  for _, o in ipairs(objects_list) do
    local e = o:get_luaentity()
    if e and (e.name == "tag_agitator:police"
        or e.name == "agitator_npcs:passant") then
      pcall(function() o:remove() end)
    end
  end

  local runner = make_player("race_runner", {x = 0, y = 1, z = 0})
  runner:set_hp(20)
  players_list = { runner }
  players_by_name["race_runner"] = runner

  agitator.level.running = false
  local ok1 = agitator.start_level(1)
  local ok2 = agitator.start_level(2)
  check("Race: beide Starts im Bau-Fenster angenommen (#40)",
    ok1 == true and ok2 == true, tostring(ok1) .. "/" .. tostring(ok2))
  check("Race: waehrend des Baus laeuft kein Level (#40)",
    agitator.level.running == false, tostring(agitator.level.running))
  check("Race: zwei Bau-Callbacks gehalten (#40)",
    #held == 2, tostring(#held))

  local function count_cops_in(x0, x1)
    local n = 0
    for _, o in ipairs(objects_list) do
      local e = o:get_luaentity()
      -- der Stub remove() setzt nur das removed-Flag, get_pos() liefert
      -- weiterhin die Position - deshalb explizit filtern
      if e and e.name == "tag_agitator:police" and not o.removed then
        local p = o:get_pos()
        if p and p.x >= x0 and p.x < x1 then
          n = n + 1
        end
      end
    end
    return n
  end

  -- Erst der neuere Bau (Level 2), dann der ueberholte (Level 1).
  held[2](nil, nil, 0)
  held[1](nil, nil, 0)
  minetest.emerge_area = orig_emerge

  check("Race: nur das neueste Level laeuft (#40)",
    agitator.level.running == true and agitator.current_level == 2,
    tostring(agitator.level.running) .. "/" .. tostring(agitator.current_level))
  check("Race: Spawn zeigt auf das neueste Level (#40)",
    agitator.level.spawn_pos and agitator.level.spawn_pos.x >= 300,
    agitator.level.spawn_pos and minetest.pos_to_string(agitator.level.spawn_pos)
      or "nil")
  check("Race: Spieler am Spawn des neuesten Levels (#40)",
    runner:get_pos().x >= 300, minetest.pos_to_string(runner:get_pos()))
  check("Race: Cops nur im neuesten Level (#40)",
    count_cops_in(200, 500) == agitator_mapgen.LEVELS[2].cops
      and count_cops_in(-100, 200) == 0,
    string.format("L2=%d (erwartet %d) L1=%d (erwartet 0)",
      count_cops_in(200, 500), agitator_mapgen.LEVELS[2].cops,
      count_cops_in(-100, 200)))

  -- Aufraeumen / Zustand restaurieren.
  players_list = saved_players
  players_by_name["race_runner"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.spawn_pos = saved_spawn
  agitator.level.time_left = saved_time_left
  agitator.level.symbols = saved_symbols
  agitator.level.time_locked = saved_locked
end
