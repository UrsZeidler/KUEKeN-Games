-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Review PR #64 P2: Spieler-Cops und NPC-Cops teilen die Chase-
  -- Buchhaltung (police.lua chasers ueber die oeffentliche API
  -- chase_begin/chase_end/is_chased). Die NPC-Mitverfolgung wird
  -- ueber die API simuliert. Gibt der Spieler-Cop auf oder wechselt
  -- das Ziel, waehrend ein NPC noch jagt, darf der ROT-Alarm des
  -- Opfers nicht auf GRUEN gehen. Auf Alt-Code fehlt die API ->
  -- Check rot (api=nil), crash-frei.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil
  local made = {}
  local api_ok = TagAgitator.police.chase_begin ~= nil

  local function setup_chase(tag)
    local cop = make_player("copchase_" .. tag, {x=-288, y=1, z=12})
    cop.look_yaw = 0
    local vic = make_player("vicchase_" .. tag, {x=-288, y=1, z=16})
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
    return cop, vic, st, (st and st.ai and st.ai.state)
  end

  -- Fall 1: Spieler-Cop gibt auf, NPC jagt noch -> Alarm bleibt ROT.
  local cop1, vic1, st1, state1 = setup_chase("giveup")
  if api_ok then
    TagAgitator.police.chase_begin(vic1:get_player_name())  -- NPC jagt mit
  end
  vic1:set_pos({x=-288, y=1, z=60})  -- ausser Sicht
  for _ = 1, 60 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Cop-KI: Aufgeben respektiert NPC-Verfolgung (#16, Review P2)",
    api_ok and state1 == "chase"
      and (review_alarm_text(vic1) or ""):find("Verfolgung", 1, true) ~= nil,
    string.format("api=%s state=%s alarm=%s", tostring(api_ok),
      tostring(state1), tostring(review_alarm_text(vic1))))
  if api_ok then
    TagAgitator.police.chase_end(vic1:get_player_name())  -- NPC gibt auf
  end
  TagAgitator.captured.release(cop1, "time")

  -- Fall 2: Zielwechsel im Chase, NPC jagt das alte Opfer noch ->
  -- dessen Alarm bleibt ROT, das neue Opfer bekommt ROT.
  local cop2, vicA, st2, state2 = setup_chase("swap")
  local vicB = make_player("vicchase_swapB", {x=-288, y=1, z=40})
  players_list = {cop2, vicA, vicB}
  players_by_name[vicB:get_player_name()] = vicB
  made[#made + 1] = vicB
  if api_ok then
    TagAgitator.police.chase_begin(vicA:get_player_name())  -- NPC jagt vicA
  end
  -- vicB naeher als vicA, aber ausserhalb Verhaftungsdistanz
  -- (Cop steht nach 20 Schritten bei z~13.4: vicA dist ~2.6,
  -- vicB z=15.2 -> dist ~1.9).
  vicB:set_pos({x=-288, y=1, z=15.2})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Cop-KI: Wechsel respektiert NPC-Verfolgung (#16, Review P2)",
    api_ok and state2 == "chase"
      and (review_alarm_text(vicA) or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vicB) or ""):find("Verfolgung", 1, true) ~= nil,
    string.format("api=%s A=%s B=%s", tostring(api_ok),
      tostring(review_alarm_text(vicA)), tostring(review_alarm_text(vicB))))
  if api_ok then
    TagAgitator.police.chase_end(vicA:get_player_name())  -- NPC gibt auf
  end
  TagAgitator.captured.release(cop2, "time")

  -- Aufraeumen / Zustand restaurieren (release meldet etwaige
  -- Rest-Registrierungen ueber cop_discard_state ab).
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

do
  -- Review PR #64 P2 (3. Review): Levelstart-Fenster. start_level()
  -- ruft police.reset_chases() synchron, release_all() erst im
  -- asynchronen Build-Callback. Der Reset muss atomar sein: Nach
  -- reset_chases() darf kein Spieler-Cop mit altem Ziel ohne
  -- Registry-Eintrag und bei GRUEN-Alarm weiterjagen. Test bildet
  -- das Fenster nach: Chase aufsetzen, reset_chases() (wie start_level),
  -- dann EIN Globalstep vor dem (hier nicht ausgefuehrten) release_all.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("copreset16", {x=-288, y=1, z=12})
  cop.look_yaw = 0
  local vic = make_player("vicreset16", {x=-288, y=1, z=16})
  players_list = {cop, vic}
  players_by_name["copreset16"] = cop
  players_by_name["vicreset16"] = vic
  TagAgitator.captured.start(cop, 60, "cop")
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st = TagAgitator.captured.debug_state("copreset16")
  local state_before = st and st.ai and st.ai.state
  local alarm_before = review_alarm_text(vic)
  local api_ok = TagAgitator.police.is_chased ~= nil
  local chased_before = api_ok and TagAgitator.police.is_chased("vicreset16")

  -- Wie start_level(): Registry + Alarme zuruecksetzen (atomer Reset
  -- inkl. Spieler-Cop-KIs seit dem Fix).
  TagAgitator.police.reset_chases()
  local alarm_reset = review_alarm_text(vic)
  local chased_reset = api_ok and TagAgitator.police.is_chased("vicreset16")

  -- Ein Globalstep im Fenster vor release_all (Build-Callback).
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  local st2 = TagAgitator.captured.debug_state("copreset16")
  local state_after = st2 and st2.ai and st2.ai.state
  local target_after = st2 and st2.ai and st2.ai.target_name
  local alarm_after = review_alarm_text(vic)
  local chased_after = api_ok and target_after
    and TagAgitator.police.is_chased(target_after) or false

  -- Konsistenz: Entweder ist die KI nicht mehr im Chase (zurueck-
  -- gesetzt, ggf. neu akquirierend im Verdacht), oder ein fort-
  -- gesetzter Chase ist registriert und der Alarm ROT.
  check("Cop-KI: Level-Reset synchronisiert Chase (#16, Review P2)",
    api_ok and state_before == "chase" and chased_before
      and (alarm_before or ""):find("Verfolgung", 1, true) ~= nil
      and (alarm_reset or ""):find("Sicher", 1, true) ~= nil
      and not chased_reset
      and (state_after ~= "chase"
        or (chased_after and (alarm_after or ""):find("Verfolgung", 1, true) ~= nil)),
    string.format("before=%s/%s reset=%s/%s after=%s target=%s chased=%s alarm=%s",
      tostring(state_before), tostring(alarm_before),
      tostring(alarm_reset), tostring(chased_reset),
      tostring(state_after), tostring(target_after),
      tostring(chased_after), tostring(alarm_after)))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  TagAgitator.captured.release(vic, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["copreset16"] = nil
  players_by_name["vicreset16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
  TagAgitator.hud.clear(vic)
end

do
  -- Review PR #64: der Maler-Hook hatte den Captured-Guard der anderen
  -- Hooks nicht (Defence in Depth). Gefangene Schlager - beide Modi -
  -- loesen keinen Alarm aus, normale Spieler alarmieren weiter.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local painter_def = registered_entities["tag_agitator:painter"]
  local puncher = make_player("painter16", {x=2500, y=1, z=8})
  players_list = {puncher}
  players_by_name["painter16"] = puncher
  local cop_o = minetest.add_entity({x=2500, y=1, z=0}, "tag_agitator:police")
  local cop = cop_o and cop_o:get_luaentity()
  local pain_o = minetest.add_entity({x=2500, y=1, z=4}, "tag_agitator:painter")
  local pain = pain_o and pain_o:get_luaentity()
  local state_before = cop and cop.state or nil

  -- Gefangener Schlager (Passanten-Modus): kein Alarm.
  TagAgitator.captured.start(puncher, 60)
  painter_def.on_punch(pain, puncher)
  check("Maler: Gefangener Schlager ohne Alarm (Review #64)",
    cop ~= nil and cop.state == state_before, tostring(cop and cop.state))
  TagAgitator.captured.release(puncher, "time")

  -- Cop-Modus-Schlager: ebenfalls kein Alarm (is_captured deckt beide
  -- Modi ab).
  TagAgitator.captured.start(puncher, 60, "cop")
  painter_def.on_punch(pain, puncher)
  check("Maler: Cop-Schlager ohne Alarm (Review #64)",
    cop ~= nil and cop.state == state_before, tostring(cop and cop.state))
  TagAgitator.captured.release(puncher, "time")

  -- Normaler Schlager: Alarm wie bisher.
  painter_def.on_punch(pain, puncher)
  check("Maler: Normaler Schlager alarmiert weiter (Review #64)",
    cop ~= nil and cop.state == "CHASE", tostring(cop and cop.state))

  -- Aufraeumen / Zustand restaurieren.
  cop_o:remove()
  pain_o:remove()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["painter16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Coverage Batch 1a: /tag_agitator-Command (commands.lua) war komplett
  -- ungetestet (0% Funktions-Coverage). Alle Subcommands + Fehlerfaelle
  -- ueber den registrierten Handler, Muster wie der /agitator-Test.
  local cmd = registered_chatcommands["tag_agitator"]
  check("Cmd: /tag_agitator registriert", cmd ~= nil and type(cmd.func) == "function",
    tostring(cmd))
  if cmd then
    TagAgitator.graffiti.clear_all()
    local n0 = #objects_list
    local ok1, msg1 = cmd.func("urs", "spawn 100 1 200")
    check("Cmd: spawn legt Patrouille an",
      ok1 == true and #objects_list > n0
        and tostring(msg1):find("Patrouille gespawnt", 1, true) ~= nil,
      tostring(ok1) .. " " .. tostring(msg1))
    for i = #objects_list, n0 + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
    local ok2, msg2 = cmd.func("urs", "spawn abc")
    check("Cmd: spawn mit ungueltigen Koordinaten abgelehnt",
      ok2 == false and tostring(msg2):find("Benutzung", 1, true) ~= nil,
      tostring(ok2) .. " " .. tostring(msg2))
    TagAgitator.graffiti.place_graffiti({x=300, y=1, z=300}, {x=0, y=0, z=1}, nil)
    TagAgitator.graffiti.place_graffiti({x=301, y=1, z=300}, {x=0, y=0, z=1}, nil)
    local ok3, msg3 = cmd.func("urs", "cleargraffiti")
    local remaining = 0
    for _ in pairs(TagAgitator.graffiti.storage) do remaining = remaining + 1 end
    check("Cmd: cleargraffiti raeumt alle Symbole",
      ok3 == true and remaining == 0
        and tostring(msg3):find("2 Graffiti entfernt", 1, true) ~= nil,
      tostring(ok3) .. " " .. tostring(msg3) .. " rest=" .. remaining)
    local ok4, msg4 = cmd.func("urs", "reload")
    check("Cmd: reload laedt Konfiguration neu",
      ok4 == true and tostring(msg4):find("Konfiguration neu geladen", 1, true) ~= nil,
      tostring(ok4) .. " " .. tostring(msg4))
    local dbg0 = TagAgitator.config.debug
    local ok5, msg5 = cmd.func("urs", "debug")
    check("Cmd: debug schaltet Debug-Modus um",
      ok5 == true and TagAgitator.config.debug == (not dbg0)
        and tostring(msg5):find("Debug-Modus", 1, true) ~= nil,
      tostring(ok5) .. " " .. tostring(msg5))
    TagAgitator.config.debug = dbg0
    local ok6, msg6 = cmd.func("urs", "gibtesnicht")
    check("Cmd: unbekannter Subcommand abgelehnt",
      ok6 == false and tostring(msg6):find("Unbekannter Subcommand", 1, true) ~= nil,
      tostring(ok6) .. " " .. tostring(msg6))
    local ok7, msg7 = cmd.func("urs", "")
    check("Cmd: leerer Parameter zeigt Benutzung",
      ok7 == false and tostring(msg7):find("Benutzung", 1, true) ~= nil,
      tostring(ok7) .. " " .. tostring(msg7))
    -- Malformed numerische Koordinaten (Review PR #65 P2, Y-Achse aus
    -- der Nachpruefung): das Pattern matcht (nur Ziffern+Punkte),
    -- tonumber schlaegt fehl — Fälle fuer X-, Y- und Z-Achse. pcall faengt
    -- einen etwaigen Stub-Fehler ab, damit der Check sauber rot wird
    -- statt die Suite abzuerzen.
    for _, bad in ipairs({"1.2.3 1 200", "1 2.3.4 200", "1 2 3.4.5", "1..2 3 4"}) do
      local n1 = #objects_list
      local res = {pcall(cmd.func, "urs", "spawn " .. bad)}
      check("Cmd: malformed Koordinate abgelehnt: " .. bad,
        res[1] == true and res[2] == false and #objects_list == n1
          and tostring(res[3]):find("Benutzung", 1, true) ~= nil,
        string.format("pcall=%s ok=%s msg=%s obj+=%d", tostring(res[1]),
          tostring(res[2]), tostring(res[3]), #objects_list - n1))
    end
    -- Kontrolle: gueltige Float-Koordinaten muessen weiterhin gehen
    local n2 = #objects_list
    local okf, msgf = cmd.func("urs", "spawn -1.5 2 3")
    check("Cmd: gueltige Float-Koordinaten weiterhin akzeptiert",
      okf == true and #objects_list > n2,
      tostring(okf) .. " " .. tostring(msgf))
    for i = #objects_list, n2 + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
    TagAgitator.graffiti.clear_all()
  end
end
