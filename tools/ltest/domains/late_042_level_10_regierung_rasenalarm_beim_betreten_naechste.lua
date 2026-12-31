-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_10_regierung_produktiv_geladen.
  do
    local saved_active10 = TagAgitator.police.active
    local saved_players10 = players_list
    local saved_pending10 = pending
    local saved_objects10 = #objects_list
    local saved_current10 = agitator.current_level
    local saved_running10 = agitator.level.running
    local saved_random10_alarm = math.random
    local saved_captured10 = TagAgitator.captured.is_captured
    TagAgitator.police.active = {}
    players_list, pending = {}, {}
    agitator.current_level = 10
    agitator.level.running = true
    agitator.reset_grass_alarms()
    local outside10 = vector.new(origin10.x + 56, 1, origin10.z + 143)
    local target10 = vector.new(origin10.x + 56, 1, origin10.z + 144)
    local player10 = make_player("regierung_grass", outside10)
    players_list = { player10 }
    players_by_name["regierung_grass"] = player10
    local near_obj10 = minetest.add_entity(
      vector.new(target10.x + 4, 1, target10.z), "tag_agitator:police")
    local far_obj10 = minetest.add_entity(
      vector.new(target10.x + 20, 1, target10.z), "tag_agitator:police")
    local near10 = near_obj10:get_luaentity()
    local far10 = far_obj10:get_luaentity()
    near10.state, far10.state = "PATROL", "PATROL"
    near10.waypoints, far10.waypoints = nil, nil
    near10.female, far10.female = false, false
    local alarm_sounds10 = #played_sounds
    agitator.check_grass_alarms(0.1)
    local outside_ok10 = near10.state == "PATROL" and far10.state == "PATROL"
    player10:set_pos(target10)
    agitator.check_grass_alarms(0.1)
    local entry_ok10 = outside_ok10 and near10.state == "CHASE"
      and far10.state == "PATROL" and near10.target == nil
      and near10.searching == false and near10.last_known ~= nil
      and vector.distance(near10.last_known, target10) < 0.01
    agitator.check_grass_alarms(1.0)
    local standing_ok10 = near10.state == "CHASE" and far10.state == "PATROL"
    check("Level 10 Regierung: Rasenalarm beim Betreten, naechster freier Cop und stumm",
      entry_ok10 and standing_ok10 and #played_sounds == alarm_sounds10,
      string.format("outside=%s entry=%s standing=%s near=%s far=%s sounds=+%d",
        tostring(outside_ok10), tostring(entry_ok10), tostring(standing_ok10),
        near10.state, far10.state, #played_sounds - alarm_sounds10))

    player10:set_pos(outside10)
    agitator.check_grass_alarms(0.1)
    player10:set_pos(target10)
    agitator.check_grass_alarms(0.1)
    local cooldown_ok10 = far10.state == "PATROL"
    player10:set_pos(outside10)
    agitator.check_grass_alarms(8.1)
    player10:set_pos(target10)
    agitator.check_grass_alarms(0.1)
    local second_ok10 = cooldown_ok10 and far10.state == "CHASE"
      and far10.target == nil and far10.last_known ~= nil
      and vector.distance(far10.last_known, target10) < 0.01
      and near10.state == "CHASE"
    check("Level 10 Regierung: Acht Sekunden Cooldown und zweiter Alarm nimmt naechsten freien Cop",
      second_ok10,
      string.format("cooldown=%s second=%s near=%s far=%s",
        tostring(cooldown_ok10), tostring(second_ok10), near10.state, far10.state))

    players_list = {}
    near_obj10:set_pos(vector.new(target10.x, 1, target10.z + 1))
    math.random = function() return 0.5 end
    police_def.on_step(near10, 0.1)
    local search_ok10 = near10.searching == true and near10.search_target ~= nil
      and near10.last_known ~= nil and vector.distance(near10.last_known, target10) < 0.01
    check("Level 10 Regierung: Alarmierter Cop sucht um die Rasenposition",
      search_ok10,
      string.format("searching=%s target=%s",
        tostring(near10.searching), tostring(near10.search_target ~= nil)))

    do
      local saved_spray_active10 = TagAgitator.graffiti.active
      local saved_spray_cooldowns10 = TagAgitator.graffiti.cooldowns
      local saved_shake10 = TagAgitator.config.spray_shake_sound
      TagAgitator.graffiti.active = {}
      TagAgitator.graffiti.cooldowns = {}
      TagAgitator.config.spray_shake_sound = ""
      near10.state, far10.state = "PATROL", "PATROL"
      near10.target, far10.target = nil, nil
      near10.last_known, far10.last_known = nil, nil
      near10.searching, far10.searching = false, false
      agitator.reset_grass_alarms()
      players_list = { player10 }
      player10:set_pos(outside10)
      local spray_under10 = vector.new(target10.x, 0, target10.z)
      local spray_point10 = {
        type = "node", under = spray_under10,
        above = vector.new(target10.x, 1, target10.z),
      }
      local spray_can10 = registered_craftitems["tag_agitator:spray_can"]
      local function start_spray10(point)
        spray_can10.on_use(nil, player10, point)
        return TagAgitator.graffiti.active["regierung_grass"]
      end
      local spray_sounds10 = #played_sounds
      local first_job10 = start_spray10(spray_point10)
      local first_ok10 = first_job10 ~= nil and near10.state == "CHASE"
        and far10.state == "PATROL" and near10.target == nil
        and near10.searching == false and near10.last_known ~= nil
        and vector.distance(near10.last_known, target10) < 0.01
      local first_target10 = near10.last_known and vector.new(
        near10.last_known.x, near10.last_known.y, near10.last_known.z)
      local duplicate_job10 = start_spray10(spray_point10)
      local duplicate_ok10 = duplicate_job10 == first_job10
        and near10.state == "CHASE" and far10.state == "PATROL"
      TagAgitator.graffiti.cancel_spray(player10)
      local second_job10 = start_spray10(spray_point10)
      local cooldown_ok10 = second_job10 ~= nil and second_job10 ~= first_job10
        and near10.state == "CHASE" and far10.state == "PATROL"
      TagAgitator.graffiti.cancel_spray(player10)
      agitator.check_grass_alarms(8.2)
      local third_job10 = start_spray10(spray_point10)
      local second_ok10 = third_job10 ~= nil and near10.state == "CHASE"
        and far10.state == "CHASE" and far10.last_known ~= nil
        and vector.distance(far10.last_known, target10) < 0.01
        and first_target10 ~= nil and near10.last_known ~= nil
        and vector.distance(near10.last_known, first_target10) < 0.01
      TagAgitator.graffiti.cancel_spray(player10)
      check("Level 10 Regierung: Spruehstart auf Rasen alarmiert naechsten Cop stumm",
        first_ok10 and duplicate_ok10 and #played_sounds == spray_sounds10,
        string.format("first=%s duplicate=%s near=%s far=%s sounds=+%d",
          tostring(first_ok10), tostring(duplicate_ok10),
          near10.state, far10.state, #played_sounds - spray_sounds10))
      check("Level 10 Regierung: Spruehalarm teilt Cooldown und nimmt spaeter naechsten freien Cop",
        cooldown_ok10 and second_ok10 and #played_sounds == spray_sounds10,
        string.format("cooldown=%s second=%s near=%s far=%s sounds=+%d",
          tostring(cooldown_ok10), tostring(second_ok10),
          near10.state, far10.state, #played_sounds - spray_sounds10))

      local ordinary_under10 = nil
      local ordinary_z10 = 1
      while ordinary_z10 <= 254 and not ordinary_under10 do
        for x = 1, 254 do
          if map_char10(x, ordinary_z10) == "H"
              and nm10(x, 0, ordinary_z10) == "agitator_nodes:grass" then
            ordinary_under10 = vector.new(origin10.x + x, 0, origin10.z + ordinary_z10)
            break
          end
        end
        ordinary_z10 = ordinary_z10 + 1
      end
      near10.state, far10.state = "PATROL", "PATROL"
      near10.target, far10.target = nil, nil
      near10.last_known, far10.last_known = nil, nil
      near10.searching, far10.searching = false, false
      agitator.reset_grass_alarms()
      player10:set_pos(outside10)
      local ordinary_job10 = ordinary_under10 and start_spray10({
        type = "node", under = ordinary_under10,
        above = vector.new(ordinary_under10.x, 1, ordinary_under10.z),
      })
      local ordinary_spray_ok10 = ordinary_job10 ~= nil
        and near10.state == "PATROL" and far10.state == "PATROL"
      if ordinary_job10 then TagAgitator.graffiti.cancel_spray(player10) end
      TagAgitator.captured.is_captured = function() return true end
      agitator.reset_grass_alarms()
      local captured_job10 = start_spray10(spray_point10)
      local captured_spray_ok10 = captured_job10 == nil
        and near10.state == "PATROL" and far10.state == "PATROL"
      TagAgitator.captured.is_captured = saved_captured10
      check("Level 10 Regierung: Gewöhnliches Gras und Gefangene loesen keinen Spruehalarm aus",
        ordinary_spray_ok10 and captured_spray_ok10
          and #played_sounds == spray_sounds10,
        string.format("ordinary=%s captured=%s sounds=+%d",
          tostring(ordinary_spray_ok10), tostring(captured_spray_ok10),
          #played_sounds - spray_sounds10))
      TagAgitator.graffiti.active = saved_spray_active10
      TagAgitator.graffiti.cooldowns = saved_spray_cooldowns10
      TagAgitator.config.spray_shake_sound = saved_shake10
      agitator.reset_grass_alarms()
    end

    local ordinary10 = nil
    local ordinary_z10 = 1
    while ordinary_z10 <= 254 and not ordinary10 do
      for x = 1, 254 do
        if map_char10(x, ordinary_z10) == "H"
            and nm10(x, 0, ordinary_z10) == "agitator_nodes:grass" then
          ordinary10 = vector.new(origin10.x + x, 1, origin10.z + ordinary_z10)
          break
        end
      end
      ordinary_z10 = ordinary_z10 + 1
    end
    near10.state, far10.state = "PATROL", "PATROL"
    near10.target, far10.target = nil, nil
    near10.last_known, far10.last_known = nil, nil
    near10.searching, far10.searching = false, false
    agitator.reset_grass_alarms()
    players_list = { player10 }
    player10:set_pos(ordinary10 or outside10)
    agitator.check_grass_alarms(0.1)
    local ordinary_ok10 = ordinary10 ~= nil and near10.state == "PATROL"
      and far10.state == "PATROL"
    player10:set_pos(target10)
    TagAgitator.captured.is_captured = function() return true end
    agitator.reset_grass_alarms()
    agitator.check_grass_alarms(0.1)
    local captured_ok10 = near10.state == "PATROL" and far10.state == "PATROL"
    check("Level 10 Regierung: Gewöhnliches Gras und gefangene Spieler loesen keinen Rasenalarm aus",
      ordinary_ok10 and captured_ok10 and #played_sounds == alarm_sounds10,
      string.format("ordinary=%s captured=%s sounds=+%d",
        tostring(ordinary_ok10), tostring(captured_ok10), #played_sounds - alarm_sounds10))

    TagAgitator.captured.is_captured = saved_captured10
    agitator.level.running = false
    agitator.check_grass_alarms(0.1)
    agitator.reset_grass_alarms()
    players_by_name["regierung_grass"] = nil
    for index = #objects_list, saved_objects10 + 1, -1 do
      objects_list[index]:remove()
      objects_list[index] = nil
    end
    TagAgitator.police.active = saved_active10
    players_list = saved_players10
    pending = saved_pending10
    agitator.current_level = saved_current10
    agitator.level.running = saved_running10
    math.random = saved_random10_alarm
  end

   saved_current10_map = agitator.current_level
  agitator.current_level = 10
   edge_player10 = make_player("regierung_edge",
    vector.new(origin10.x + 255, 1, origin10.z + 255))
   edge_texture10 = agitator.minimap_texture(edge_player10)
  check("Level 10 Regierung: Bereich und HUD nutzen 256er-Grenzen und 768er-Minimap",
    agitator.in_level_area(vector.new(origin10.x + 255, 1, origin10.z + 255))
      and not agitator.in_level_area(vector.new(origin10.x + 256, 1, origin10.z))
      and not agitator.in_level_area(vector.new(origin10.x, 1, origin10.z + 256))
      and edge_texture10 ~= nil and edge_texture10:find(
        "144x144:-624,-624=agitator_mapgen_minimap_level10.png", 1, true) ~= nil,
    tostring(edge_texture10 and edge_texture10:sub(1, 180)))
  agitator.current_level = saved_current10_map

   menu10 = make_player("regierung_menu", { x = 0, y = 20, z = 0 })
  players_by_name["regierung_menu"] = menu10
   saved_shown10 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu10, "agitator:levels", { level_sel = "Level 10" })
  end
   last10 = shown_formspecs[#shown_formspecs]
  check("Level 10 Regierung: Menue mit Meta, Daemmerung und 768er-Minimap",
    last10 ~= nil and last10.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level10.png]", 1, true) ~= nil
      and last10.spec:find("Zeit: 12:00", 1, true) ~= nil
      and last10.spec:find("Symbole: 12", 1, true) ~= nil
      and last10.spec:find("Cops: 30", 1, true) ~= nil
      and last10.spec:find("Passanten: 40", 1, true) ~= nil
      and last10.spec:find("Karte fuer 5 bis 12 Spieler ausgelegt.", 1, true) ~= nil
      and last10.spec:find("Tageszeit: Daemmerung", 1, true) ~= nil,
    tostring(last10 and last10.spec:sub(1, 240)))
  shown_formspecs = saved_shown10
  players_by_name["regierung_menu"] = nil

   saved_level10_score = agitator.current_level
   saved_running10_score = agitator.level.running
   saved_symbols10_score = agitator.level.symbols
   saved_counted10_score = agitator.counted_symbols
  TagAgitator.graffiti.clear_all()
  agitator.current_level = 10
  agitator.level.running = true
   base_symbol10 = vector.new(origin10.x + 2, 1, origin10.z + 2)
   exact_symbol10 = vector.new(origin10.x + 27, 1, origin10.z + 2)
   beyond_symbol10 = vector.new(origin10.x + 28, 1, origin10.z + 2)
  TagAgitator.graffiti.place_graffiti(base_symbol10, { x = 0, y = 0, z = 1 }, nil)
  TagAgitator.graffiti.place_graffiti(exact_symbol10, { x = 0, y = 0, z = 1 }, nil)
   exact_count10 = agitator.level.symbols
  TagAgitator.graffiti.place_graffiti(beyond_symbol10, { x = 0, y = 0, z = 1 }, nil)
  check("Level 10 Regierung: Symbolabstand 25, genau 25 nicht und 26 gezaehlt",
    exact_count10 == 1 and agitator.level.symbols == 2
      and agitator.counted_symbols[minetest.pos_to_string(exact_symbol10)] == nil
      and agitator.counted_symbols[minetest.pos_to_string(beyond_symbol10)] ~= nil,
    string.format("exact=%d beyond=%d", exact_count10, agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  agitator.current_level = saved_level10_score
  agitator.level.running = saved_running10_score
  agitator.level.symbols = saved_symbols10_score
  agitator.counted_symbols = saved_counted10_score

   saved_players10_final = players_list
   saved_pending10_final = pending
   saved_random10_final = math.random
   saved_objects10_final = #objects_list
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(9)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  agitator.level.running = true
  agitator.level.symbols = mg.LEVELS[9].required_symbols
  agitator.win_level()
   planned10 = #pending == 1 and agitator.current_level == 9
  for _, p in ipairs(pending) do p.f() end
  pending = {}
   started_cops10, started_civilians10 = 0, 0
  for index = saved_objects10_final + 1, #objects_list do
    local obj = objects_list[index]
    local ent = obj and obj:get_luaentity()
    if ent and not obj.removed and ent.name == "tag_agitator:police" then
      started_cops10 = started_cops10 + 1
    end
    if ent and not obj.removed and ent.name == "agitator_npcs:passant" then
      started_civilians10 = started_civilians10 + 1
    end
  end
   advanced10 = planned10 and agitator.current_level == 10
    and agitator.level.running == true and started_cops10 == 30
    and started_civilians10 == 40
  check("Level 10 Regierung: Auto-Advance aus Level 9 spawnt 30 Cops und 40 Passanten",
    advanced10,
    string.format("planned=%s current=%s running=%s cops=%d civilians=%d",
      tostring(planned10), tostring(agitator.current_level),
      tostring(agitator.level.running), started_cops10, started_civilians10))
   far10 = minetest.add_entity(
    vector.new(origin10.x + 255, 1, origin10.z + 255),
    "agitator_npcs:passant", "2700,1,255")
  agitator.level.running = true
  agitator.level.symbols = cfg10.required_symbols
  agitator.win_level()
   final10 = agitator.current_level == 10 and agitator.level.running == false
    and #pending == 0 and far10 ~= nil and far10.removed == true
  check("Level 10 Regierung: Finaler Sieg ohne Auto-Advance und Cleanup bis zur 256er-Ecke",
    final10,
    string.format("current=%s running=%s pending=%d far=%s",
      tostring(agitator.current_level), tostring(agitator.level.running),
      #pending, tostring(far10 and far10.removed)))
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
