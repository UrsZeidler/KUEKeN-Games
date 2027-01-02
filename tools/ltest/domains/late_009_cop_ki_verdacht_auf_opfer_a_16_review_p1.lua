-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Review PR #64 P1: Zielwechsel zwischen zwei sichtbaren Opfern
  -- darf keine verwaisten Alarme hinterlassen (GELB/ROT beim alten
  -- Opfer) und muss Alarm/Timer fuer das neue Opfer sauber
  -- initialisieren (Spiegelung von NPC end_chase/add_chase).
  -- Geometrie in der Lobby, Verdachtsphase (Cop steht, dist A=4,
  -- B nach Teleport 3 -> B ist naechster Sichtbarer).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local function alarm_of(pl)
    for k, v in pairs(pl) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(v) == "table" and v.name == "agitator_tag_alarm" then
        return v.text
      end
    end
    return nil
  end

  local cop = make_player("cop2v16", {x=-288, y=1, z=12})
  cop.look_yaw = 0  -- Blick +Z
  local vicA = make_player("vicA16", {x=-288, y=1, z=16})
  local vicB = make_player("vicB16", {x=-288, y=1, z=40})  -- ausser Sicht (15)
  players_list = {cop, vicA, vicB}
  players_by_name["cop2v16"] = cop
  players_by_name["vicA16"] = vicA
  players_by_name["vicB16"] = vicB
  TagAgitator.captured.start(cop, 60, "cop")

  -- 5 Schritte: Verdacht auf A (einziger Sichtbarer, dist 4).
  for _ = 1, 5 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st = TagAgitator.captured.debug_state("cop2v16")
  check("Cop-KI: Verdacht auf Opfer A (#16, Review P1)",
    st ~= nil and st.ai ~= nil and st.ai.state == "suspicious"
      and st.ai.target_name == "vicA16",
    tostring(st and st.ai and st.ai.target_name))
  check("Cop-KI: A traegt GELB (#16, Review P1)",
    (alarm_of(vicA) or ""):find("Verdacht", 1, true) ~= nil,
    tostring(alarm_of(vicA)))

  -- B naeher teleportieren (dist 3 < 4): naechster Schritt muss auf
  -- B wechseln - A-Alarm aufraeumen, B bekommt GELB, Verdachtszeit
  -- startet neu (auf Alt-Code genau hier verwaist A auf GELB).
  vicB:set_pos({x=-288, y=1, z=15})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  st = TagAgitator.captured.debug_state("cop2v16")
  check("Cop-KI: Wechsel auf naehereres Opfer B (#16, Review P1)",
    st ~= nil and st.ai ~= nil and st.ai.target_name == "vicB16",
    tostring(st and st.ai and st.ai.target_name))
  check("Cop-KI: kein verwaister Alarm bei A (#16, Review P1)",
    (alarm_of(vicA) or ""):find("Verdacht", 1, true) == nil
      and (alarm_of(vicA) or ""):find("Verfolgung", 1, true) == nil,
    tostring(alarm_of(vicA)))
  check("Cop-KI: B traegt GELB nach Wechsel (#16, Review P1)",
    (alarm_of(vicB) or ""):find("Verdacht", 1, true) ~= nil,
    tostring(alarm_of(vicB)))

  -- Verdachtszeit lief seit Wechsel neu (1,5 s): nach 18 weiteren
  -- Schritten laeuft die Verfolgung auf B (ROT); die Distanz (Start
  -- 3 Nodes, Chase 3,5/s, wenige Chase-Schritte) ist noch ueber der
  -- Verhaftungsdistanz. A muss weiter sauber sein.
  for _ = 1, 18 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  st = TagAgitator.captured.debug_state("cop2v16")
  check("Cop-KI: Verfolgung gegen B nach Wechsel (#16, Review P1)",
    st ~= nil and st.ai ~= nil and st.ai.state == "chase"
      and st.ai.target_name == "vicB16",
    tostring(st and st.ai and st.ai.state))
  check("Cop-KI: B traegt ROT, A weiter sauber (#16, Review P1)",
    (alarm_of(vicB) or ""):find("Verfolgung", 1, true) ~= nil
      and (alarm_of(vicA) or ""):find("Verfolgung", 1, true) == nil
      and (alarm_of(vicA) or ""):find("Verdacht", 1, true) == nil,
    string.format("A=%s B=%s", tostring(alarm_of(vicA)),
      tostring(alarm_of(vicB))))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  TagAgitator.captured.release(vicA, "time")
  TagAgitator.captured.release(vicB, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["cop2v16"] = nil
  players_by_name["vicA16"] = nil
  players_by_name["vicB16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
  TagAgitator.hud.clear(vicA)
  TagAgitator.hud.clear(vicB)
end

do
  -- Review PR #64 P2 (User-Entscheid): Springen bleibt funktions-
  -- faehig - die KI snappt nur annähernd am Boden auf die Ober-
  -- flaeche; in der Luft setzt sie nur x/z (Engine-Gravitation
  -- regelt y, im Stub ohne Gravitation bleibt y exakt stehen).
  -- Kamera: bewusst NICHT technisch geaendert - set_yaw ist bei
  -- Spieler-Charakteren die Kamera-Yaw (wie Passanten-Tarnung),
  -- der Spieler-Text und PR-/Issue-Text sind entsprechend
  -- praezisiert statt "Kamera frei".
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("copjump16", {x=-288, y=1, z=12})
  players_list = {cop}
  players_by_name["copjump16"] = cop
  TagAgitator.captured.start(cop, 60, "cop")
  -- start() snappt auf den Boden (y=0.5); danach kuenstlich in die
  -- Luft setzen (Sprung-Simulation).
  cop:set_pos({x=-288, y=2.0, z=12})
  local prev = cop:get_pos()
  local moved = 0
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    local cur = cop:get_pos()
    moved = moved + math.abs(cur.x - prev.x) + math.abs(cur.z - prev.z)
    prev = cur
  end
  check("Cop-KI: Sprung wird nicht weggesnappt (#16, Review P2)",
    math.abs(cop:get_pos().y - 2.0) < 0.001 and moved > 0.5,
    string.format("y=%.2f bewegt=%.2f", cop:get_pos().y, moved))
  -- Gegenstueck: knapp ueber dem Boden (y=0.9, Schwellwert 0.6)
  -- snappt die KI weiter auf die Oberflaeche (0.5).
  cop:set_pos({x=-288, y=0.9, z=12})
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Cop-KI: Boden-Snap bleibt aktiv (#16, Review P2)",
    math.abs(cop:get_pos().y - 0.5) < 0.01,
    string.format("y=%.2f", cop:get_pos().y))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["copjump16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
end

do
  -- Review PR #64 P1 (Re-Review): SprungABBRUCH verhindern. Der
  -- Absprung wird wie in der Engine simuliert (Jump-Speed 6.5,
  -- Server-Schritt 0.09): Physik-Schritt und KI-Globalstep
  -- abwechselnd. Der erste Physik-Schritt hebt nur ~0.585 Nodes
  -- (unter dem alten 0.6-Schwellwert) - deshalb zaehlt jetzt
  -- Jump-Control/Velocity, nicht nur die Hoehe. Auf Alt-Code wird
  -- der Aufstieg weggesnappt (max_y bleibt 0.5, Review-Befund).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("coptakeoff16", {x=-288, y=1, z=12})
  players_list = {cop}
  players_by_name["coptakeoff16"] = cop
  TagAgitator.captured.start(cop, 60, "cop")
  cop:set_pos({x=-288, y=0.5, z=12})  -- am Boden
  cop:set_controls({jump = true})
  cop.vel = {x = 0, y = 6.5, z = 0}
  local max_y = 0.5
  for _ = 1, 10 do
    local p = cop:get_pos()
    cop:set_pos({x = p.x, y = p.y + 6.5 * 0.09, z = p.z})
    for _, gs in ipairs(registered_globalsteps) do gs(0.09) end
    if cop:get_pos().y > max_y then max_y = cop:get_pos().y end
  end
  check("Cop-KI: Sprungabbruch verhindert (#16, Review P1)",
    max_y > 1.5, string.format("max_y=%.2f", max_y))
  cop:set_controls({})
  cop.vel = nil

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["coptakeoff16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
end

do
  -- Review PR #64 P1 (Re-Review): Verwerfen des Cop-Zustands muss
  -- die Cop-KI aufraeumen (Opfer-Alarm + Chase-Buchhaltung) - auf
  -- ALLEN Pfaden: Zeit-Release (Review-Repro), Offline-Expiry,
  -- Release_all bei offline Cop und Rejoin (reapply ersetzt den
  -- Zustand). Jeweils: Chase aufsetzen (ROT beim Opfer), Pfad
  -- ausloesen, Opfer-Alarm muss auf GRUEN gehen.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil
  local made = {}

  local function setup_chase(tag)
    local cop = make_player("coprel_" .. tag, {x=-288, y=1, z=12})
    cop.look_yaw = 0
    local vic = make_player("vicrel_" .. tag, {x=-288, y=1, z=16})
    players_list = {cop, vic}
    players_by_name[cop:get_player_name()] = cop
    players_by_name[vic:get_player_name()] = vic
    made[#made + 1] = cop
    made[#made + 1] = vic
    TagAgitator.captured.start(cop, 60, "cop")
    for _ = 1, 20 do
      for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    end
    local st = TagAgitator.captured.debug_state(cop:get_player_name())
    return cop, vic, st, (st and st.ai and st.ai.state), review_alarm_text(vic)
  end

  -- Pfad 1: Zeit-Release waehrend der Verfolgung (Review-Repro).
  local cop1, vic1, st1, state1, before1 = setup_chase("time")
  st1.until_ts = os.time() - 1
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Cop-KI: Release raeumt Opfer-Alarm auf (#16, Review P1)",
    state1 == "chase"
      and not TagAgitator.captured.is_captured(cop1:get_player_name())
      and not TagAgitator.captured.is_captured(vic1:get_player_name())
      and (before1 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic1) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state1),
      tostring(before1), tostring(review_alarm_text(vic1))))

  -- Pfad 2: Offline-Expiry (Cop offline, Absitzzeit abgelaufen).
  local cop2, vic2, st2, state2, before2 = setup_chase("off")
  players_list = {vic2}
  players_by_name[cop2:get_player_name()] = nil
  st2.until_ts = os.time() - 1
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Cop-KI: Offline-Expiry raeumt Opfer-Alarm auf (#16, Review P1)",
    state2 == "chase"
      and not TagAgitator.captured.is_captured(cop2:get_player_name())
      and (before2 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic2) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state2),
      tostring(before2), tostring(review_alarm_text(vic2))))

  -- Pfad 3: Rejoin (reapply ersetzt den Zustand mitten in der Jagd).
  local cop3, vic3, st3, state3, before3 = setup_chase("rejoin")
  TagAgitator.captured.reapply(cop3)
  check("Cop-KI: Rejoin raeumt Opfer-Alarm auf (#16, Review P1)",
    state3 == "chase"
      and TagAgitator.captured.is_captured(cop3:get_player_name())
      and (before3 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic3) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state3),
      tostring(before3), tostring(review_alarm_text(vic3))))
  TagAgitator.captured.release(cop3, "time")

  -- Pfad 4: Release_all bei offline Cop (Level-Reset).
  local cop4, vic4, st4, state4, before4 = setup_chase("all")
  players_list = {vic4}
  players_by_name[cop4:get_player_name()] = nil
  TagAgitator.captured.release_all()
  check("Cop-KI: Release_all raeumt Opfer-Alarm auf (#16, Review P1)",
    state4 == "chase"
      and not TagAgitator.captured.is_captured(cop4:get_player_name())
      and (before4 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic4) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state4),
      tostring(before4), tostring(review_alarm_text(vic4))))

  -- Aufraeumen / Zustand restaurieren.
  for _, p in ipairs(made) do
    TagAgitator.captured.release(p, "time")
    TagAgitator.hud.clear(p)
    players_by_name[p:get_player_name()] = nil
  end
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end
