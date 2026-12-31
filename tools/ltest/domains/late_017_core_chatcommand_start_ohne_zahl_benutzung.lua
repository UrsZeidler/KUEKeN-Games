-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 5a: agitator_core/init.lua — Chatcommands
  -- (start/restart/status/Usage-Fallthrough), Level-Menue (Nicht-Level-
  -- Guard, sel-Reset, Daemmerung-Label, Mindestspieler-Label,
  -- Fallthrough), Gender-Dialog-Guard, reset_player_anim-Guard und
  -- update_hud-Guard. Weisse Box fuer level.running/current_level/
  -- LEVELS-Eintraege/start_level; alles wird restauriert.
  -- Nicht abgedeckt (dokumentiert im PR): spawn_cops-Routenfallback
  -- (Z242-248, nur via kompletter Levelbau mit unberechenbarer Route)
  -- und play_win_sound ohne Kandidaten (Z371, Load-Zeit-Zustand).
  -- update_hud-Guard (Z73) ist defensiv unerreichbar: Der Core-
  -- Globalstep returnt bei stehendem Level VOR dem update_hud-
  -- Aufruf (Z470), Build-Callback und Join pruefen running vorab.
  local cmd = registered_chatcommands["agitator"]
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_symbols = agitator.level.symbols
  local saved_time_left = agitator.level.time_left
  local saved_lang = player_lang["urs"]
  local saved_plist_n = #players_list

  -- 1) Chatcommand start ohne Zahl (Z904-906)
  local ok1, msg1 = cmd.func("urs", "start xyz")
  check("Core Chatcommand: start ohne Zahl -> Benutzung",
    ok1 == false and msg1:find("Benutzung", 1, true) ~= nil, tostring(msg1))

  -- 3) start mit Zahl (Z908-909) + restart (Z912-914), start_level gestubbt
  local old_start = agitator.start_level
  local started = {}
  agitator.start_level = function(n)
    started[#started + 1] = n
    return true
  end
  local ok2, msg2 = cmd.func("urs", "start 2")
  local ok3, msg3 = cmd.func("urs", "restart")
  agitator.start_level = old_start
  check("Core Chatcommand: start 2 ruft start_level(2) + Baumeldung",
    ok2 == true and started[1] == 2
      and msg2:find("Level 2 wird gebaut", 1, true) ~= nil,
    string.format("ok=%s n=%s msg=%s", tostring(ok2), tostring(started[1]),
      tostring(msg2)))
  check("Core Chatcommand: restart baut aktuelles Level neu",
    ok3 == true and started[2] == (saved_level or 1)
      and msg3:find("neu gebaut", 1, true) ~= nil,
    string.format("ok=%s n=%s msg=%s", tostring(ok3), tostring(started[2]),
      tostring(msg3)))

  -- 4) status ohne laufendes Level (Z956-961) inkl. Client-Sprache
  agitator.level.running = false
  player_lang["urs"] = "fr"
  local ok4, msg4 = cmd.func("urs", "status")
  agitator.level.running = saved_running
  player_lang["urs"] = saved_lang
  check("Core Chatcommand: status ohne Level + Client-Sprache",
    ok4 == true and msg4:find("Kein Level aktiv", 1, true) ~= nil
      and msg4:find("Client-Sprache: fr", 1, true) ~= nil, tostring(msg4))

  -- 5) status mit laufendem Level (Z963-966)
  agitator.level.running = true
  agitator.current_level = 2
  agitator.level.symbols = 7
  agitator.level.time_left = 95
  local ok5, msg5 = cmd.func("urs", "status")
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
  agitator.level.time_left = saved_time_left
  check("Core Chatcommand: status mit Level (Symbole/Zeit/Sprache)",
    ok5 == true and msg5:find("Symbole 7", 1, true) ~= nil
      and msg5:find("Zeit 95s", 1, true) ~= nil
      and msg5:find("Client-Sprache", 1, true) ~= nil, tostring(msg5))

  -- 6) unbekannter Subcommand -> Usage (Z968)
  local ok6, msg6 = cmd.func("urs", "quark")
  check("Core Chatcommand: unbekannter Sub -> Benutzung",
    ok6 == false and msg6:find("Benutzung", 1, true) ~= nil, tostring(msg6))

  -- 7) Level-Menue ohne Level (Z798)
  local old_levels = agitator_mapgen.LEVELS
  agitator_mapgen.LEVELS = {}
  local menu_none = agitator.show_level_menu("menu5")
  agitator_mapgen.LEVELS = old_levels
  check("Core Level-Menue: ohne Level false", menu_none == false,
    tostring(menu_none))

  -- 8) sel-Reset (Z802) + Daemmerung-Label (Z781) + Mindestspieler-Label
  -- (Z791-792) am Level-Menue
  local p_menu = make_player("menu5b", {x=71, y=1, z=71})
  players_by_name["menu5b"] = p_menu
  agitator.current_level = 99
  shown_formspecs = {}
  agitator.show_level_menu("menu5b")
  local spec_reset = shown_formspecs[#shown_formspecs]
  agitator.current_level = 1
  local cfg1 = agitator_mapgen.LEVELS[1]
  local saved_tageszeit = cfg1.tageszeit
  local saved_pmax = cfg1.players_max
  cfg1.tageszeit = 0.25
  cfg1.players_max = 0
  shown_formspecs = {}
  agitator.show_level_menu("menu5b")
  local spec_labels = shown_formspecs[#shown_formspecs]
  cfg1.tageszeit = saved_tageszeit
  cfg1.players_max = saved_pmax
  agitator.current_level = saved_level
  players_by_name["menu5b"] = nil
  check("Core Level-Menue: sel ausserhalb Range -> Level 1",
    spec_reset ~= nil
      and spec_reset.spec:find("minimap_level1", 1, true) ~= nil,
    tostring(spec_reset and spec_reset.spec:sub(1, 160)))
  check("Core Level-Menue: Daemmerung-Label (tageszeit 0.25)",
    spec_labels ~= nil
      and spec_labels.spec:find("Tageszeit: Daemmerung", 1, true) ~= nil,
    tostring(spec_labels and spec_labels.spec:sub(1, 160)))
  check("Core Level-Menue: players_max 0 -> Mindestspieler-Label",
    spec_labels ~= nil
      and spec_labels.spec:find("mindestens", 1, true) ~= nil,
    tostring(spec_labels and spec_labels.spec:sub(1, 160)))

  -- 9) Gender-Dialog ohne Geschlechtsfeld (Z632)
  local p_g = make_player("gender5", {x=70, y=1, z=70})
  players_by_name["gender5"] = p_g
  local any_true = false
  for _, f in ipairs(registered_on_receive) do
    if f(p_g, "agitator:gender", {}) == true then any_true = true end
  end
  players_by_name["gender5"] = nil
  check("Core Gender-Dialog: ohne Geschlecht frueher Return, kein Meta",
    any_true and p_g:get_meta():get_string("agitator_gender") == "",
    string.format("ret=%s meta=%s", tostring(any_true),
      p_g:get_meta():get_string("agitator_gender")))

  -- 10) Level-Menue Fallthrough bei leeren Feldern (Z878)
  local p_m2 = make_player("menu5c", {x=71, y=1, z=71})
  players_by_name["menu5c"] = p_m2
  local any_true2 = false
  for _, f in ipairs(registered_on_receive) do
    if f(p_m2, "agitator:levels", {}) == true then any_true2 = true end
  end
  players_by_name["menu5c"] = nil
  check("Core Level-Menue: leere Felder -> Fallthrough return true",
    any_true2, tostring(any_true2))

  -- 11) reset_player_anim-Guard (Z564)
  local ok_anim1 = pcall(function() agitator.reset_player_anim(nil) end)
  local ok_anim2 = pcall(function()
    agitator.reset_player_anim({is_player = function() return false end})
  end)
  check("Core reset_player_anim: Guard ohne Spieler", ok_anim1 and ok_anim2,
    string.format("%s/%s", tostring(ok_anim1), tostring(ok_anim2)))

  -- Sicherheitsrestore
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
  agitator.level.time_left = saved_time_left
  player_lang["urs"] = saved_lang
  while #players_list > saved_plist_n do
    players_list[#players_list] = nil
  end
end

do
  local saved_levels = agitator_mapgen.LEVELS
  agitator_mapgen.LEVELS = {}
  local empty_ok, empty_msg = agitator.show_level_menu("issue124")
  local empty_cmd_ok, empty_cmd_msg =
    registered_chatcommands["agitator"].func("issue124", "menu")
  agitator_mapgen.LEVELS = saved_levels
  check("Issue #124: leeres Level-Menue meldet erklaerenden Text",
    empty_ok == false and empty_cmd_ok == false
      and type(empty_msg) == "string"
      and empty_msg:find("Keine Level", 1, true) ~= nil
      and empty_cmd_msg == empty_msg,
    string.format("direct=%s/%s cmd=%s/%s", tostring(empty_ok),
      tostring(empty_msg), tostring(empty_cmd_ok), tostring(empty_cmd_msg)))

  local saved_current = agitator.current_level
  local saved_11 = agitator_mapgen.LEVELS[11]
  local saved_forms = shown_formspecs
  agitator_mapgen.LEVELS[11] = {
    time_limit=300.5, required_symbols=1, cops=0, civilians=0,
    players_min=1, players_max=0, tageszeit=0.5,
  }
  agitator.current_level = 11
  shown_formspecs = {}
  local menu_ok, menu_err = pcall(function()
    agitator.show_level_menu("issue124")
  end)
  local menu_spec = shown_formspecs[#shown_formspecs]
  agitator.current_level = saved_current
  agitator_mapgen.LEVELS[11] = saved_11
  shown_formspecs = saved_forms
  check("Issue #124: Menue formatiert Bruchsekunden ohne Fehler",
    menu_ok and menu_spec ~= nil
      and menu_spec.spec:find("Zeit: 5:00", 1, true) ~= nil,
    string.format("ok=%s err=%s spec=%s", tostring(menu_ok),
      tostring(menu_err), tostring(menu_spec and menu_spec.spec)))

  local saved_build = agitator_mapgen.build_level
  local saved_97 = agitator_mapgen.LEVELS[97]
  local saved_cop_spawns = agitator_mapgen.cop_spawns
  local saved_civilians = agitator_npcs.spawn_civilians
  local saved_clear = TagAgitator.graffiti.clear_all
  local saved_reset_chases = TagAgitator.police.reset_chases
  local saved_release = TagAgitator.captured
    and TagAgitator.captured.release_all
  local saved_grass = agitator.reset_grass_alarms
  local saved_players = players_list
  local saved_chat = chat_lines
  local saved_config_spawn = TagAgitator.config.spawn_pos
  local saved_state = {}
  for k, v in pairs(agitator.level) do saved_state[k] = v end

  agitator_mapgen.LEVELS[97] = {
    time_limit=300.5, required_symbols=1, cops=0, civilians=0,
    players_min=0, players_max=0,
  }
  agitator.current_level = nil
  players_list = {}
  chat_lines = {}
  agitator_mapgen.build_level = function(_, on_done)
    on_done(vector.new(0, 1, 0))
  end
  agitator_mapgen.cop_spawns = function() return {} end
  agitator_npcs.spawn_civilians = function() end
  TagAgitator.graffiti.clear_all = function() end
  TagAgitator.police.reset_chases = function() end
  if TagAgitator.captured then
    TagAgitator.captured.release_all = function() end
  end
  agitator.reset_grass_alarms = function() end

  local start_ok, start_err = pcall(agitator.start_level, 97)
  local start_time_left = agitator.level.time_left
  local start_message = ""
  for _, line in ipairs(chat_lines) do
    if line:find("Level 97", 1, true) then start_message = line end
  end

  agitator_mapgen.build_level = saved_build
  agitator_mapgen.cop_spawns = saved_cop_spawns
  agitator_npcs.spawn_civilians = saved_civilians
  TagAgitator.graffiti.clear_all = saved_clear
  TagAgitator.police.reset_chases = saved_reset_chases
  if TagAgitator.captured then
    TagAgitator.captured.release_all = saved_release
  end
  agitator.reset_grass_alarms = saved_grass
  players_list = saved_players
  chat_lines = saved_chat
  TagAgitator.config.spawn_pos = saved_config_spawn
  agitator_mapgen.LEVELS[97] = saved_97
  agitator.current_level = saved_current
  for k in pairs(agitator.level) do agitator.level[k] = nil end
  for k, v in pairs(saved_state) do agitator.level[k] = v end

  check("Issue #124: Levelstart formatiert Bruchsekunden ohne Fehler",
    start_ok == true and start_time_left == 300.5
      and start_message:find("5:00", 1, true) ~= nil,
    string.format("ok=%s err=%s time=%s msg=%s", tostring(start_ok),
      tostring(start_err), tostring(start_time_left), start_message))
end

do
  local target = "issue121_chase"
  local registry
  local index = 1
  while true do
    local upname, value = debug.getupvalue(
      TagAgitator.police.chase_end, index)
    if not upname then break end
    if upname == "chasers" then
      registry = value
      break
    end
    index = index + 1
  end
  local previous = registry and registry[target]
  local one_left, removed, still_chased = false, false, false
  if registry then
    TagAgitator.police.chase_begin(target)
    TagAgitator.police.chase_begin(target)
    TagAgitator.police.chase_end(target)
    one_left = registry[target] == 1
      and TagAgitator.police.is_chased(target)
    TagAgitator.police.chase_end(target)
    removed = registry[target] == nil
    still_chased = TagAgitator.police.is_chased(target)
    registry[target] = previous
  end
  check("Issue #121: chasers loescht die letzte Verfolgung",
    registry ~= nil and one_left and removed and not still_chased,
    string.format("registry=%s one_left=%s removed=%s chased=%s",
      tostring(registry ~= nil), tostring(one_left), tostring(removed),
      tostring(still_chased)))

  local leave_player = make_player("issue121_leave", {x=0, y=1, z=0})
  local leave_name = leave_player:get_player_name()
  local previous_cooldown = TagAgitator.graffiti.cooldowns[leave_name]
  local previous_active = TagAgitator.graffiti.active[leave_name]
  TagAgitator.graffiti.cooldowns[leave_name] = 123.0
  TagAgitator.graffiti.active[leave_name] = nil
  local leaves_ok, leave_err = true, nil
  for _, callback in ipairs(registered_on_leave) do
    local ok, err = pcall(callback, leave_player)
    if not ok then
      leaves_ok = false
      leave_err = err
    end
  end
  local remaining = TagAgitator.graffiti.cooldowns[leave_name]
  TagAgitator.graffiti.cooldowns[leave_name] = previous_cooldown
  TagAgitator.graffiti.active[leave_name] = previous_active
  check("Issue #121: Logout loescht Cooldown ohne aktiven Spruehjob",
    leaves_ok and remaining == nil,
    string.format("ok=%s err=%s remaining=%s", tostring(leaves_ok),
      tostring(leave_err), tostring(remaining)))
end
