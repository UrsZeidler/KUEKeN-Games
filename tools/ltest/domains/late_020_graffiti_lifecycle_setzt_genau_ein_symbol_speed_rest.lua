-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 6b (Teil 1): graffiti.lua — kompletter Sprueh-Lifecycle
  -- (on_use_spray -> Wobble -> Phase 2 -> Finish) mit genau einem Symbol
  -- und Speed-Restore, Doppelaufruf-Guard (Z355), Spieler-Verlust mitten
  -- im Vorgang (Z82-83, Z416-417) und Dreh-Abbruch mit Winkel-
  -- Normalisierung (Z324-326).
  -- Eigener Pending-Runner: der Wobble-Tick plant sich alle 0.1 s selbst
  -- nach. run_from(start, runden) fuehrt die Eintraege ab start+1 pro
  -- Runde mit Laengen-Snapshot aus und wiederholt sie dabei — dank der
  -- finished-/gen-Guards idempotent, so feuern die Phase2-/Finish-Guards
  -- (Z409-410, Z429-430) tatsaechlich (in Check 1 nachweisbar ueber das
  -- Sound-Fenster: spray_hiss genau 2x = Phase2-Wiederholungslauf; kein
  -- "Hier ist schon ein Symbol." = Finish-Guards halten).
  local g = TagAgitator.graffiti
  local saved_fp = force_protected
  force_protected = false
  g.clear_all()

  local function run_from(start, rounds)
    local ok = true
    for _ = 1, rounds do
      local c = #pending
      for i = start + 1, c do
        if not pcall(pending[i].f) then ok = false end
      end
    end
    return ok
  end

  local function add_player(name, x)
    local pl = make_player(name, {x=x, y=1, z=14})
    players_by_name[name] = pl
    return pl
  end

  local function pt(x)
    return { type = "node", under = vector.new(x, 1, 12),
      above = vector.new(x, 1, 13) }
  end

  local function count_storage()
    local n = 0
    for _ in pairs(g.storage) do n = n + 1 end
    return n
  end

  -- 1) Kompletter Lifecycle: genau ein Symbol, Speed 0 -> 1, aufgeraeumt.
  local p1 = add_player("spray6b1", 16)
  p1:set_controls({ LMB = true })
  local s1 = #pending
  local snd1 = #played_sounds
  local chat1 = #chat_lines
  g.on_use_spray(nil, p1, pt(16), "LMB")
  local job1 = g.active["spray6b1"]
  local speed0 = p1:get_physics_override().speed
  local ok1 = run_from(s1, 5)
  local hiss1 = 0
  for i = snd1 + 1, #played_sounds do
    if played_sounds[i].name == "spray_hiss" then hiss1 = hiss1 + 1 end
  end
  local dup1 = false
  for i = chat1 + 1, #chat_lines do
    if chat_lines[i] == "Hier ist schon ein Symbol." then dup1 = true end
  end
  local speed1 = p1:get_physics_override().speed
  check("Graffiti: Lifecycle setzt genau ein Symbol, Speed restauriert",
    job1 ~= nil and speed0 == 0 and ok1 and hiss1 == 2 and not dup1
      and count_storage() == 1 and g.active["spray6b1"] == nil
      and speed1 == 1,
    string.format("job=%s speed0=%s ok=%s hiss=%d dup=%s n=%d speed1=%s",
      tostring(job1 ~= nil), tostring(speed0), tostring(ok1), hiss1,
      tostring(dup1), count_storage(), tostring(speed1)))
  g.clear_all()
  players_by_name["spray6b1"] = nil

  -- 2) Doppelaufruf-Guard (Z353-355): bei laufendem Job ueberschreibt ein
  -- zweiter on_use_spray den Job nicht — auch wenn der Cooldown schon
  -- abgelaufen ist (Server-Lag-Szenario, hier per Nil-Setzen simuliert).
  local p2 = add_player("spray6b2", 30)
  p2:set_controls({ LMB = true })
  local s2 = #pending
  g.on_use_spray(nil, p2, pt(30), "LMB")
  local job2a = g.active["spray6b2"]
  g.cooldowns["spray6b2"] = nil
  g.on_use_spray(nil, p2, pt(30), "LMB")
  local job2b = g.active["spray6b2"]
  local ok2 = run_from(s2, 5)
  check("Graffiti: Doppelaufruf ueberschreibt laufenden Job nicht (Z355)",
    job2a ~= nil and job2a == job2b and ok2 and count_storage() == 1,
    string.format("job2a=%s gleich=%s ok=%s n=%d",
      tostring(job2a ~= nil), tostring(job2a == job2b), tostring(ok2),
      count_storage()))
  g.clear_all()
  players_by_name["spray6b2"] = nil

  -- 3) Spieler mitten im Vorgang weg (Ausloggen): Wobble-Tick stoppt
  -- (Z80-83), Phase 2 bricht per cancel_spray_name ab (Z415-417),
  -- Cooldown wird freigegeben, kein Symbol, kein Fehler.
  local p3 = add_player("spray6b3", 44)
  p3:set_controls({ LMB = true })
  local s3 = #pending
  g.on_use_spray(nil, p3, pt(44), "LMB")
  local job3 = g.active["spray6b3"]
  players_by_name["spray6b3"] = nil
  local ok3 = run_from(s3, 4)
  check("Graffiti: Spieler weg bricht ab, Cooldown frei, kein Symbol",
    job3 ~= nil and ok3 and g.active["spray6b3"] == nil
      and g.cooldowns["spray6b3"] == nil and count_storage() == 0,
    string.format("job=%s ok=%s active=%s cooldown=%s n=%d",
      tostring(job3 ~= nil), tostring(ok3),
      tostring(g.active["spray6b3"] ~= nil),
      tostring(g.cooldowns["spray6b3"] ~= nil), count_storage()))
  g.clear_all()

  -- 4) Dreh-Abbruch ueber den Monitor-Globalstep inkl. Winkel-
  -- Normalisierung (Z322-326): 4.0 rad bricht ab, der Grenzfall 6.0 rad
  -- normalisiert auf 0.28 rad (< 30 Grad) und ueberlebt. Der Monitor wird
  -- funktional identifiziert (einziger Globalstep, der einen Job bei
  -- losgelassener Taste abbricht).
  local function find_monitor()
    local probe = "gsprobe6b"
    local pp = make_player(probe, {x=0, y=1, z=0})
    players_by_name[probe] = pp
    pp:set_controls({})
    local found = nil
    for _, gs in ipairs(registered_globalsteps) do
      g.active[probe] = { finished = false, old_speed = 1,
        button = "LMB", look_yaw = 0, look_pitch = 0 }
      local ok = pcall(gs, 0.1)
      if ok and g.active[probe] == nil then
        found = gs
        break
      end
      g.active[probe] = nil
    end
    g.active[probe] = nil
    g.cooldowns[probe] = nil
    players_by_name[probe] = nil
    return found
  end
  local monitor = find_monitor()

  -- 4a) 4.0 rad -> Abbruch; die geplanten Callbacks laufen danach still
  -- aus (Phase2-Guard Z409-410: kein Spray-Sound mehr).
  local p4a = add_player("spray6b4a", 58)
  p4a:set_controls({ LMB = true })
  local s4a = #pending
  g.on_use_spray(nil, p4a, pt(58), "LMB")
  local job4a = g.active["spray6b4a"]
  local snd4a = #played_sounds
  p4a.look_yaw = 4.0
  if monitor then monitor(0.1) end
  local abort4a = job4a ~= nil and g.active["spray6b4a"] == nil
  local ok4a = run_from(s4a, 3)
  local silent4a = #played_sounds == snd4a

  -- 4b) Grenzfall 6.0 rad -> normalisiert 0.28 rad -> Job ueberlebt.
  local p4b = add_player("spray6b4b", 72)
  p4b:set_controls({ LMB = true })
  local s4b = #pending
  g.on_use_spray(nil, p4b, pt(72), "LMB")
  local job4b = g.active["spray6b4b"]
  p4b.look_yaw = 6.0
  if monitor then monitor(0.1) end
  local survive4b = job4b ~= nil and g.active["spray6b4b"] == job4b
    and not job4b.finished
  p4b:set_controls({})
  if monitor then monitor(0.1) end
  local ok4b = run_from(s4b, 3)
  check("Graffiti: Dreh-Abbruch mit Winkel-Normalisierung (Z324-326)",
    monitor ~= nil and abort4a and silent4a and survive4b and ok4a and ok4b,
    string.format("monitor=%s abort=%s silent=%s survive=%s ok=%s/%s",
      tostring(monitor ~= nil), tostring(abort4a), tostring(silent4a),
      tostring(survive4b), tostring(ok4a), tostring(ok4b)))
  g.clear_all()
  players_by_name["spray6b4a"] = nil
  players_by_name["spray6b4b"] = nil
  force_protected = saved_fp
end

do
  -- Coverage Batch 6b (Teil 2): graffiti.lua — Speed-Restore bei
  -- Gefangenschaft (Z261-266), leerer Sound-Name (Z36-38) und Wobble ohne
  -- Spieler-Lookup (Z70-72).
  local g = TagAgitator.graffiti
  local saved_fp = force_protected
  force_protected = false
  g.clear_all()

  local function run_from(start, rounds)
    local ok = true
    for _ = 1, rounds do
      local c = #pending
      for i = start + 1, c do
        if not pcall(pending[i].f) then ok = false end
      end
    end
    return ok
  end

  local function add_player(name, x)
    local pl = make_player(name, {x=x, y=1, z=14})
    players_by_name[name] = pl
    return pl
  end

  local function pt(x)
    return { type = "node", under = vector.new(x, 1, 12),
      above = vector.new(x, 1, 13) }
  end

  -- 5) Speed-Restore bei Gefangenschaft (Z261-266): cancel_spray_name ueber
  -- den HPChange-Handler; restore_speed darf die Speed 0 des Gefangenen
  -- nicht auf old_speed zuruecksetzen. Der Job wird white-box nachgezogen,
  -- weil on_use_spray Gefangene absichtlich blockt (Z348) und captured.start
  -- laufende Jobs zuerst canceln wuerde.
  local cap = TagAgitator.captured
  local p5 = add_player("spray6b5", 86)
  cap.start(p5)
  local speed_cap = p5:get_physics_override().speed
  g.active["spray6b5"] = { finished = false, old_speed = 1,
    button = "LMB", look_yaw = 0, look_pitch = 0 }
  for _, f in ipairs(registered_hpchange) do f(p5, -5) end
  local speed5 = p5:get_physics_override().speed
  check("Graffiti: Speed-Restore hebelt Gefangenschaft nicht aus (Z264)",
    speed_cap == 0 and speed5 == 0 and g.active["spray6b5"] == nil,
    string.format("cap=%s nach=%s active=%s",
      tostring(speed_cap), tostring(speed5),
      tostring(g.active["spray6b5"] ~= nil)))
  cap.release(p5)
  players_by_name["spray6b5"] = nil

  -- 6) Leerer Sound-Name (Z36-38): sound_file_exists("") bricht frueh ab
  -- -> kein Schuettel-Sound und kein hear_sound; die Kontrolle mit
  -- normalem Namen ist laut. (Z37-38 ist im Stub nicht mutations-
  -- unterscheidbar: auch der Fall-through oeffnet nur sounds/.ogg, das
  -- nicht existiert — defensiver Kurzschluss, im PR dokumentiert.)
  local saved_shake = TagAgitator.config.spray_shake_sound
  local hear_calls = 0
  local orig_hear = TagAgitator.police.hear_sound
  TagAgitator.police.hear_sound = function(pos)
    hear_calls = hear_calls + 1
    return orig_hear(pos)
  end
  local p6a = add_player("spray6b6a", 100)
  p6a:set_controls({ LMB = true })
  local s6 = #pending
  TagAgitator.config.spray_shake_sound = ""
  local snd6a = #played_sounds
  local hear6a = hear_calls
  g.on_use_spray(nil, p6a, pt(100), "LMB")
  local job6a = g.active["spray6b6a"]
  local silent6a = job6a ~= nil and #played_sounds == snd6a
    and hear_calls == hear6a
  TagAgitator.config.spray_shake_sound = saved_shake
  local p6b = add_player("spray6b6b", 114)
  p6b:set_controls({ LMB = true })
  local snd6b = #played_sounds
  local hear6b = hear_calls
  g.on_use_spray(nil, p6b, pt(114), "LMB")
  local job6b = g.active["spray6b6b"]
  local loud6b = job6b ~= nil and #played_sounds > snd6b
    and hear_calls > hear6b
  local ok6 = run_from(s6, 5)
  check("Graffiti: leerer Sound-Name bleibt stumm (Z37-38)",
    silent6a and loud6b and ok6,
    string.format("silent=%s loud=%s ok=%s",
      tostring(silent6a), tostring(loud6b), tostring(ok6)))
  TagAgitator.police.hear_sound = orig_hear
  TagAgitator.config.spray_shake_sound = saved_shake
  g.clear_all()
  players_by_name["spray6b6a"] = nil
  players_by_name["spray6b6b"] = nil

  -- 7) wobble_start ohne Spieler-Lookup (Z70-72): der Spieler ist nicht in
  -- players_by_name -> Probe schlaegt fehl -> kein Wobble, kein Bone-
  -- Override. Die geplanten Callbacks raeumen anschliessend per
  -- Phase2-Cancel auf (Z415-417).
  local p7 = make_player("spray6b7", {x=128, y=1, z=14})
  p7:set_controls({ LMB = true })
  local s7 = #pending
  g.on_use_spray(nil, p7, pt(128), "LMB")
  local job7 = g.active["spray6b7"]
  local no_wobble = job7 ~= nil and job7.wobble_active == nil
    and p7.bone_log == nil
  local ok7 = run_from(s7, 4)
  check("Graffiti: Wobble ohne Spieler-Lookup startet nicht (Z70-72)",
    no_wobble and ok7 and g.active["spray6b7"] == nil,
    string.format("job=%s wobble=%s bone=%s ok=%s active=%s",
      tostring(job7 ~= nil), tostring(job7 and job7.wobble_active),
      tostring(p7.bone_log ~= nil), tostring(ok7),
      tostring(g.active["spray6b7"] ~= nil)))
  g.cooldowns["spray6b7"] = nil
  force_protected = saved_fp
end
