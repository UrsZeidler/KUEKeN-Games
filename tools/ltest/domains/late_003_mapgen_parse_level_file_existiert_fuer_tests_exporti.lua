-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  local plf = agitator_mapgen.parse_level_file
  local has_plf = type(plf) == "function"
  check("Mapgen: parse_level_file existiert (fuer Tests exportiert)",
    has_plf, type(plf))
  if has_plf then
    local function write_tmp(content)
      local path = os.tmpname()
      local fh = assert(io.open(path, "w"))
      fh:write(content)
      fh:close()
      return path
    end
    local function log_matches(needle, from)
      local n = 0
      for i = from, #log_lines do
        if log_lines[i]:find(needle, 1, true) then
          n = n + 1
        end
      end
      return n
    end

    -- Bestandslevel muessen unveraendert laden: die Trenn-Leerzeilen
    -- in level1/level3 duerfen nicht als Kartenzeilen zaehlen.
    local levels_ok = #agitator_mapgen.LEVELS > 0
    local detail = {}
    for i, cfg in ipairs(agitator_mapgen.LEVELS) do
      local expected = i == 10 and 256 or (i >= 7 and 192 or 128)
      if cfg.map.w ~= expected or cfg.map.h ~= expected then
        levels_ok = false
        detail[#detail + 1] = ("L%d:%dx%d"):format(i, cfg.map.w, cfg.map.h)
      end
    end
    check("Mapgen: Levelgroessen (1-6=128, 7-9=192, 10=256)",
      levels_ok, table.concat(detail, " "))

    -- Leerzeile INNERHALB der Karte zaehlt als '.'-Zeile + Warning.
    local p1 = write_tmp("! zeit: 60\n###\n#.#\n\n#.#\n###\n")
    local log_from = #log_lines + 1
    local m1 = plf(p1)
    os.remove(p1)
    check("Mapgen: Innen-Leerzeile zaehlt als Kartenzeile",
      m1 and m1.h == 5 and m1.w == 3 and m1.rows[3] == ""
        and m1.meta.zeit == "60",
      m1 and ("h=" .. m1.h .. " w=" .. m1.w ..
        " row3=" .. string.format("%q", m1.rows[3])) or "nil")
    check("Mapgen: Warning zur Innen-Leerzeile geloggt",
      log_matches("Leerzeile in der Karte", log_from) == 1,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- Fuehrende Leerzeilen (Meta/Map-Trenner) zaehlen nicht.
    local p2 = write_tmp("! zeit: 60\n\n\n###\n#.#\n")
    log_from = #log_lines + 1
    local m2 = plf(p2)
    os.remove(p2)
    check("Mapgen: Trenn-Leerzeilen vor Karte werden uebersprungen",
      m2 and m2.h == 2 and m2.rows[1] == "###",
      m2 and ("h=" .. m2.h) or "nil")
    check("Mapgen: keine Warning fuer Trenn-Leerzeilen",
      log_matches("Leerzeile in der Karte", log_from) == 0,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- Trailing Leerzeilen werden abgeschnitten, ohne Warning.
    local p3 = write_tmp("###\n#.#\n\n\n")
    log_from = #log_lines + 1
    local m3 = plf(p3)
    os.remove(p3)
    check("Mapgen: End-Leerzeilen abgeschnitten",
      m3 and m3.h == 2, m3 and ("h=" .. m3.h) or "nil")
    check("Mapgen: keine Warning fuer End-Leerzeilen",
      log_matches("Leerzeile in der Karte", log_from) == 0,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- Kombiniert: innen zaehlt als Zeile, Ende wird abgeschnitten.
    local p4 = write_tmp("###\n\n#.#\n\n")
    log_from = #log_lines + 1
    local m4 = plf(p4)
    os.remove(p4)
    check("Mapgen: innen zaehlt + Ende abgeschnitten (kombiniert)",
      m4 and m4.h == 3 and m4.rows[2] == "" and m4.rows[3] == "#.#",
      m4 and ("h=" .. m4.h) or "nil")
    check("Mapgen: genau eine Warning im Kombinationsfall",
      log_matches("Leerzeile in der Karte", log_from) == 1,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- '!'-Zeile INNERHALB der Karte (Review PR #51, P2): zaehlt als
    -- '.'-Zeile, ueberschreibt kein Meta, Warning mit Position.
    local p5 = write_tmp("! zeit: 60\n###\n! zeit: 999\n#.#\n")
    log_from = #log_lines + 1
    local m5 = plf(p5)
    os.remove(p5)
    check("Mapgen: '!'-Zeile in der Karte zaehlt als Kartenzeile",
      m5 and m5.h == 3 and m5.rows[1] == "###" and m5.rows[2] == ""
        and m5.rows[3] == "#.#",
      m5 and ("h=" .. m5.h) or "nil")
    check("Mapgen: '!'-Zeile in der Karte ueberschreibt kein Meta",
      m5 and m5.meta.zeit == "60",
      m5 and tostring(m5.meta.zeit) or "nil")
    check("Mapgen: Warning zur '!'-Zeile in der Karte geloggt",
      log_matches("Meta-Eintrag nicht uebernommen", log_from) == 1,
      tostring(log_matches("Meta-Eintrag nicht uebernommen", log_from)))

    -- Meta-Zeilen im Kopf (auch mit Trenn-Leerzeilen dazwischen) bleiben
    -- Meta und loesen keine Warning aus.
    local p6 = write_tmp("! zeit: 60\n\n! symbole: 2\n###\n")
    log_from = #log_lines + 1
    local m6 = plf(p6)
    os.remove(p6)
    check("Mapgen: Meta im Kopf wird weiter eingelesen",
      m6 and m6.meta.zeit == "60" and m6.meta.symbole == "2"
        and m6.h == 1,
      m6 and ("zeit=" .. tostring(m6.meta.zeit) .. " h=" .. m6.h) or "nil")
    check("Mapgen: keine Warning fuer Meta im Kopf",
      log_matches("Leerzeile in der Karte", log_from) == 0
        and log_matches("Meta-Eintrag nicht uebernommen", log_from) == 0
        and log_matches("als Meta verworfen", log_from) == 0,
      "warnings=" .. tostring(log_matches("Leerzeile in der Karte", log_from)
        + log_matches("Meta-Eintrag nicht uebernommen", log_from)
        + log_matches("als Meta verworfen", log_from)))

    -- '!'-Zeile am Dateiende: keine Kartenzeile, kein Meta, aber Warning
    -- (der Meta-Wunsch darf nicht still verloren gehen).
    local p7 = write_tmp("###\n#.#\n! zeit: 999\n")
    log_from = #log_lines + 1
    local m7 = plf(p7)
    os.remove(p7)
    check("Mapgen: '!'-Zeile am Dateiende zaehlt nicht als Kartenzeile",
      m7 and m7.h == 2, m7 and ("h=" .. m7.h) or "nil")
    check("Mapgen: '!'-Zeile am Dateiende ueberschreibt kein Meta",
      m7 and m7.meta.zeit == nil,
      m7 and tostring(m7.meta.zeit) or "nil")
    check("Mapgen: Warning fuer '!'-Zeile am Dateiende",
      log_matches("als Meta verworfen", log_from) == 1,
      tostring(log_matches("als Meta verworfen", log_from)))
  end
end

do
  -- Issue #43: Der ARREST-Zustand ist entfernt; eine Verhaftung ueber
  -- den echten CHASE-Pfad (Sichtkontakt + ARREST_DIST) fuehrt den Cop
  -- direkt nach RETURN.
  check("Polizei: ARREST-Zustand entfernt (#43)",
    TagAgitator.police.STATE.ARREST == nil,
    tostring(TagAgitator.police.STATE.ARREST))
  local victim = make_player("arrestopfer", {x = 5300, y = 1, z = 1})
  victim:set_hp(20)
  local saved_players = players_list
  players_list = { victim }
  players_by_name["arrestopfer"] = victim
  local cop_o = minetest.add_entity({x = 5300, y = 1, z = 0},
    "agitator_tag:police")
  local cop = cop_o and cop_o:get_luaentity()
  if cop then
    cop.state = "CHASE"
    cop.target = nil
    cop.chase_name = nil
    police_def.on_step(cop, 0.1)
    check("Polizei: Verhaftung ueber CHASE-Pfad greift (#43)",
      TagAgitator.captured.is_captured("arrestopfer") == true,
      tostring(TagAgitator.captured.is_captured("arrestopfer")))
    check("Polizei: nach Verhaftung direkt RETURN (#43)",
      cop.state == "RETURN", tostring(cop.state))
    TagAgitator.captured.release(victim, "reset")
    cop_o:remove()
  else
    check("Polizei: Verhaftung ueber CHASE-Pfad greift (#43)", false,
      "Cop konnte nicht gespawnt werden")
    check("Polizei: nach Verhaftung direkt RETURN (#43)", false,
      "Cop konnte nicht gespawnt werden")
  end
  players_list = saved_players
  players_by_name["arrestopfer"] = nil
  victim:set_hp(20)
end

do
  -- Issue #37: clear_all (z. B. /agitator_tag cleargraffiti) muss den
  -- Score mit zuruecksetzen - sonst zaehlen neu gespruehte Symbole
  -- doppelt und loesen einen vorzeitigen Sieg aus. Repro: 3 Symbole
  -- zaehlen, clear_all, 1 neues Symbol -> darf 1 zaehlen, nicht 4.
  local saved_storage = TagAgitator.graffiti.storage
  local saved_objects = TagAgitator.graffiti.objects
  local saved_counted = agitator.counted_symbols
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_symbols = agitator.level.symbols
  TagAgitator.graffiti.storage = {}
  TagAgitator.graffiti.objects = {}
  agitator.counted_symbols = {}
  agitator.current_level = 1
  agitator.level.running = true
  agitator.level.symbols = 0
  local dir = {x = 0, y = 0, z = 1}
  TagAgitator.graffiti.place_graffiti({x = 10, y = 1, z = 10}, dir, nil)
  TagAgitator.graffiti.place_graffiti({x = 50, y = 1, z = 50}, dir, nil)
  TagAgitator.graffiti.place_graffiti({x = 90, y = 1, z = 90}, dir, nil)
  check("Score: Setup - drei Symbole gezaehlt (#37)",
    agitator.level.symbols == 3, tostring(agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  check("Score: clear_all setzt den Zaehler zurueck (#37)",
    agitator.level.symbols == 0, tostring(agitator.level.symbols))
  check("Score: clear_all leert counted_symbols (#37)",
    next(agitator.counted_symbols) == nil,
    tostring(next(agitator.counted_symbols)))
  TagAgitator.graffiti.place_graffiti({x = 10, y = 1, z = 10}, dir, nil)
  check("Score: neues Symbol zaehlt nach clear_all einzeln (#37)",
    agitator.level.symbols == 1, tostring(agitator.level.symbols))
  check("Score: kein vorzeitiger Sieg nach clear_all (#37)",
    agitator.level.symbols < agitator_mapgen.LEVELS[1].required_symbols,
    tostring(agitator.level.symbols) .. "/"
      .. agitator_mapgen.LEVELS[1].required_symbols)
  -- Test-Decals entfernen, dann alten Zustand restaurieren.
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.storage = saved_storage
  TagAgitator.graffiti.objects = saved_objects
  agitator.counted_symbols = saved_counted
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
end

do
  -- Issues #39/#45: Join-Handler (Dose nachreichen, Rejoiner-Teleport)
  -- und Fall-Netz waehrend eines laufenden Levels.
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_spawn = agitator.level.spawn_pos
  local saved_locked = agitator.level.time_locked
  local saved_time_left = agitator.level.time_left
  local saved_symbols = agitator.level.symbols
  local saved_players = players_list

  local function join_player(name, pos)
    local p = make_player(name, pos)
    p:get_meta():set_string("agitator_gender", "m")
    players_by_name[name] = p
    for _, f in ipairs(registered_on_join) do f(p) end
    return p
  end

  -- #45: Dose wird beim Join nachgereicht (Inventar startet leer).
  agitator.level.running = false
  agitator.level.time_locked = false
  local p1 = join_player("dose_test", {x = -288, y = 1, z = -288})
  check("Join: Dose wird nachgereicht (#45)",
    p1:get_inventory():contains_item("main", "agitator_tag:spray_can") == true,
    "keine Dose im Inventar")
  for _, f in ipairs(registered_on_join) do f(p1) end
  check("Join: Rejoin mit Dose bleibt konsistent (#45)",
    p1:get_inventory():contains_item("main", "agitator_tag:spray_can") == true,
    "Dose nach Rejoin weg?")

  -- #39a: Rejoiner mitten im laufenden Level.
  agitator.current_level = 1
  agitator.level.running = true
  agitator.level.time_locked = true
  agitator.level.spawn_pos = vector.new(10, 1, 10)
  agitator.level.time_left = 9999
  agitator.level.symbols = 0
  local spawn = vector.new(10, 1, 10)
  local p2 = join_player("rejoiner_lobby", {x = -288, y = 1, z = -288})
  check("Join: Rejoiner von der Lobby kommt zum Level-Spawn (#39)",
    vector.distance(p2:get_pos(), spawn) < 0.01,
    minetest.pos_to_string(p2:get_pos()))
  local p3 = join_player("rejoiner_level", {x = 50, y = 1, z = 50})
  check("Join: Rejoiner im Level bleibt an seiner Position (#39)",
    vector.distance(p3:get_pos(), vector.new(50, 1, 50)) < 0.01,
    minetest.pos_to_string(p3:get_pos()))
  local p4 = join_player("rejoiner_void", {x = 50, y = -50, z = 50})
  check("Join: Rejoiner im Voids kommt zum Level-Spawn (#39)",
    vector.distance(p4:get_pos(), spawn) < 0.01,
    minetest.pos_to_string(p4:get_pos()))

  -- #39b: Fall-Netz greift auch waehrend des laufenden Levels.
  local p5 = make_player("faellt_im_level", {x = 60, y = -30, z = 60})
  players_list = { p5 }
  players_by_name["faellt_im_level"] = p5
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Fall-Netz: Sturz im laufenden Level endet am Level-Spawn (#39)",
    vector.distance(p5:get_pos(), spawn) < 0.01,
    minetest.pos_to_string(p5:get_pos()))

  -- Aufraeumen / Zustand restaurieren.
  players_list = saved_players
  for _, n in ipairs({ "dose_test", "rejoiner_lobby", "rejoiner_level",
      "rejoiner_void", "faellt_im_level" }) do
    players_by_name[n] = nil
  end
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.spawn_pos = saved_spawn
  agitator.level.time_locked = saved_locked
  agitator.level.time_left = saved_time_left
  agitator.level.symbols = saved_symbols
end
