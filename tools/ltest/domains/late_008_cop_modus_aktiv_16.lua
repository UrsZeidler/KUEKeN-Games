-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Issue #16: Cop-Modus (Schlag auf einen Polizisten macht den
  -- Spieler selbst zum Polizisten). Endet nur nach Zeit, nicht an
  -- Symbolen (User-Entscheid); Polizei-Optik und Cop-Alarm; Rejoin
  -- behaelt den Modus ueber Meta. Bewegung/Jagd/Verhaftung der
  -- Cop-KI prueft der folgende Block (Lobby-Positionen).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cp = make_player("cop16", {x=2500, y=1, z=20})
  players_list = {cp}
  players_by_name["cop16"] = cp

  -- Cop-Modus starten (wie der Polizei-Hook es nach Issue #16 tut).
  TagAgitator.captured.start(cp, 60, "cop")
  local st = TagAgitator.captured.debug_state("cop16")
  check("Cop: Modus aktiv (#16)", st ~= nil and st.mode == "cop",
    tostring(st and st.mode))
  check("Cop: Polizei-Optik (#16)",
    cp.props and cp.props.mesh == "police.b3d",
    tostring(cp.props and cp.props.mesh))
  -- Eigene Bewegung gesperrt (Speed 0). Das Sperr-Niveau entspricht
  -- nach User-Entscheid (Review PR #64) der Passanten-Tarnung:
  -- Springen/Graben/Inventar sind wie bei bestehenden Gefangenen offen.
  check("Cop: eigene Bewegung gesperrt (#16)",
    (cp.physics or {}).speed == 0, tostring((cp.physics or {}).speed))

  -- Alarm-Zeile zeigt den Cop-Text.
  local alarm_txt = nil
  for k, v in pairs(cp) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      alarm_txt = v.text
    end
  end
  check("Cop: Alarm zeigt Cop-Text (#16)",
    alarm_txt ~= nil and alarm_txt:find("Cop", 1, true) ~= nil,
    tostring(alarm_txt))

  -- Symbol-Naehe befreit im Cop-Modus NICHT (User-Entscheid: nur Zeit).
  local wall = {x=2500, y=1, z=21}
  TagAgitator.graffiti.place_graffiti(wall, {x=0, y=0, z=-1}, nil)
  for _ = 1, 4 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  end
  check("Cop: Symbol befreit nicht (#16)",
    TagAgitator.captured.is_captured("cop16"),
    tostring(TagAgitator.captured.is_captured("cop16")))
  -- Positionsstabilitaet hier bewusst nicht mehr geprueft: Seit der
  -- Cop-KI (User-Entscheid) bewegt die KI den Charakter. Der
  -- Schlagort (2500,1,20) liegt ausserhalb der gebauten Welt (kein
  -- Boden), die KI kann dort nicht laufen - Bewegung, Jagd und
  -- Verhaftung prueft der Cop-KI-Block unten in der Lobby. Bewusst
  -- nicht geprueft: Springen/Graben/Inventar - nach User-Entscheid
  -- (Review PR #64) wie bei der Passanten-Tarnung offen.

  -- HUD-Countdown zeigt den Dienst-Text statt "Gefangen".
  local bar_txt = nil
  for k, v in pairs(cp) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_captured_label" then
      bar_txt = v.text
    end
  end
  check("Cop: Countdown als Dienst (#16)",
    bar_txt ~= nil and bar_txt:find("Dienst", 1, true) ~= nil,
    tostring(bar_txt))

  -- Rejoin: Modus ueber Meta, Optik und Alarm werden erneut angelegt
  -- (Props vorher auf Spieler-Optik zurueckgesetzt wie beim Join).
  cp:set_properties({ visual = "mesh", mesh = "agitator_player.b3d",
    textures = { "agitator_player_hoodie.png" },
    visual_size = { x = 0.9, y = 0.9 } })
  TagAgitator.captured.reapply(cp)
  local st2 = TagAgitator.captured.debug_state("cop16")
  check("Cop: Rejoin behaelt Modus und Optik (#16)",
    cp.props and cp.props.mesh == "police.b3d"
    and st2 ~= nil and st2.mode == "cop",
    tostring(cp.props and cp.props.mesh))

  -- Zeitablauf befreit und stellt die Spieler-Optik wieder her
  -- (State nach dem Reapply neu holen: reapply legt die Tabelle neu an).
  -- Guard: auf Alt-Code ist der Spieler durchs Symbol schon frei und
  -- es gibt keinen State mehr (Gegenprobe crash-frei halten).
  if st2 then
    st2.until_ts = os.time() - 1
    for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  end
  check("Cop: Zeitablauf befreit (#16)",
    not TagAgitator.captured.is_captured("cop16")
    and cp.props and cp.props.mesh == "agitator_player.b3d"
    and (cp.physics or {}).speed == 1.0,
    tostring(cp.props and cp.props.mesh) .. "/"
      .. tostring((cp.physics or {}).speed))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.graffiti.remove_entry(minetest.pos_to_string(wall))
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["cop16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cp)
end

do
  -- Issue #16 Cop-KI (User-Entscheid): Der Cop-Modus wird von einer
  -- vollwertigen Cop-KI gesteuert - Patrouille, Sichtkegel-Verdacht
  -- (GELB), Verfolgung (ROT), Verhaftung bei Kontakt und
  -- Verstaerkung rufen, wenn das Opfer entkommt (Spiegelung von
  -- police.lua chase_step). Alle Positionen liegen in der Lobby
  -- (vm_last = Lobby-Bau aus Block #28), nur dort existiert
  -- begehbarer Boden fuer die set_pos-Schritte der KI.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("copai16", {x=-288, y=1, z=12})
  players_list = {cop}
  players_by_name["copai16"] = cop
  TagAgitator.captured.start(cop, 60, "cop")

  -- Phase 1: Patrouille ohne Opfer - die KI bewegt den Charakter.
  -- Pfadlaenge ueber alle Schritte (nicht nur Endposition, die
  -- koennte nach Hin-und-Zurueck wieder am Start liegen).
  local path = 0
  local prev = cop:get_pos()
  for _ = 1, 60 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    local cur = cop:get_pos()
    path = path + math.abs(cur.x - prev.x) + math.abs(cur.z - prev.z)
    prev = cur
  end
  local st_ai = TagAgitator.captured.debug_state("copai16")
  check("Cop-KI: patrolliert ohne Opfer (#16)",
    path > 1.0 and st_ai ~= nil and st_ai.ai ~= nil
      and st_ai.ai.state == "patrol",
    string.format("Pfad %.2f, State %s", path,
      tostring(st_ai and st_ai.ai and st_ai.ai.state)))

  -- Phase 2: Opfer im Sichtkegel (+Z, freier Weg in der Lobby):
  -- Verdacht -> Verfolgung -> Verhaftung bei Kontakt.
  if st_ai then st_ai.ai = nil end  -- KI-Zustand neu aufbauen
  cop:set_pos({x=-288, y=1, z=12})
  cop.look_yaw = 0  -- Blick +Z (Stub: get_look_horizontal)
  local victim = make_player("victim16", {x=-288, y=1, z=16})
  players_list = {cop, victim}
  players_by_name["victim16"] = victim
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st_chase = TagAgitator.captured.debug_state("copai16")
  local v_alarm = nil
  for k, v in pairs(victim) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      v_alarm = v.text
    end
  end
  -- Nach 20 Schritten (2 s): Verdachtszeit (1,5 s) um, Verfolgung
  -- laeuft, aber die Distanz (Start 4 Nodes, Chase 3,5/s) ist noch
  -- groesser als die Verhaftungsdistanz (1,5) - noch nicht zugepakt.
  check("Cop-KI: Verdacht wird Verfolgung (#16)",
    st_chase ~= nil and st_chase.ai ~= nil
      and st_chase.ai.state == "chase",
    tostring(st_chase and st_chase.ai and st_chase.ai.state))
  check("Cop-KI: Opfer-Alarm zeigt ROT (#16)",
    v_alarm ~= nil and v_alarm:find("Verfolgung", 1, true) ~= nil,
    tostring(v_alarm))
  for _ = 1, 40 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st_v = TagAgitator.captured.debug_state("victim16")
  local st_cop2 = TagAgitator.captured.debug_state("copai16")
  check("Cop-KI: verhaftet bei Kontakt (#16)",
    TagAgitator.captured.is_captured("victim16")
      and st_v ~= nil and st_v.mode == "passant",
    tostring(st_v and st_v.mode))
  check("Cop-KI: Cop bleibt im Dienst (#16)",
    TagAgitator.captured.is_captured("copai16")
      and st_cop2 ~= nil and st_cop2.mode == "cop",
    tostring(st_cop2 and st_cop2.mode))

  -- Phase 3: Opfer entkommt (ausser Sichtweite teleportiert) ->
  -- die KI gibt nach 5 s ohne Sicht auf und ruft Verstaerkung an
  -- der letzten bekannten Position (wie NPC-Cops).
  if st_cop2 then st_cop2.ai = nil end
  cop:set_pos({x=-288, y=1, z=12})
  cop.look_yaw = 0
  local victim2 = make_player("victim16b", {x=-288, y=1, z=16})
  players_list = {cop, victim2}
  players_by_name["victim16b"] = victim2
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local reinf_pos = nil
  local orig_reinf = TagAgitator.police.call_reinforcements
  if orig_reinf then
    TagAgitator.police.call_reinforcements = function(pos, ...)
      reinf_pos = pos
      return 0
    end
  end
  victim2:set_pos({x=-288, y=1, z=60})  -- ausser Sicht (15) und Reach
  for _ = 1, 60 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  if orig_reinf then
    TagAgitator.police.call_reinforcements = orig_reinf
  end
  local st_giveup = TagAgitator.captured.debug_state("copai16")
  check("Cop-KI: gibt Verfolgung auf (#16)",
    st_giveup ~= nil and st_giveup.ai ~= nil
      and st_giveup.ai.state == "patrol",
    tostring(st_giveup and st_giveup.ai and st_giveup.ai.state))
  check("Cop-KI: ruft Verstaerkung bei Flucht (#16)",
    reinf_pos ~= nil, tostring(reinf_pos))

  -- Aufraeumen / Zustand restaurieren (release ist auf Alt-Code
  -- fuer nicht Gefangene ein No-op, crash-frei fuer die Gegenprobe).
  TagAgitator.captured.release(cop, "time")
  TagAgitator.captured.release(victim, "time")
  TagAgitator.captured.release(victim2, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["copai16"] = nil
  players_by_name["victim16"] = nil
  players_by_name["victim16b"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
  TagAgitator.hud.clear(victim)
  TagAgitator.hud.clear(victim2)
end
