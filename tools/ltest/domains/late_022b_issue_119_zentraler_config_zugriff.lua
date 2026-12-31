-- luacheck: ignore
do
  local config = TagAgitator.config
  config.issue119_missing = nil
  config.issue119_false = false
  config.issue119_empty = ""
  check("Issue #119: Config get nutzt Default nur bei nil",
    config.get("issue119_missing", 42) == 42
      and config.get("issue119_false", true) == false
      and config.get("issue119_empty", "fallback") == "",
    string.format("nil=%s false=%s empty=%s",
      tostring(config.get("issue119_missing", 42)),
      tostring(config.get("issue119_false", true)),
      tostring(config.get("issue119_empty", "fallback"))))
  config.issue119_false = nil
  config.issue119_empty = nil

  config.issue119_number = 0
  local zero_default = config.get("issue119_number", 7)
  local zero_allowed = config.get("issue119_number", 7, { allow_zero = true })
  config.issue119_number = -2
  local negative_default = config.get("issue119_number", 7, { allow_zero = true })
  config.issue119_number = 0.5
  local below_min = config.get("issue119_number", 1.6, { min = 1.0 })
  config.issue119_number = 1.5
  local above_min = config.get("issue119_number", 1.6, { min = 1.0 })
  check("Issue #119: Config get vereinheitlicht 0, negative Werte und min",
    zero_default == 7 and zero_allowed == 0 and negative_default == 7
      and below_min == 1.6 and above_min == 1.5,
    string.format("zero=%s/%s negative=%s min=%s/%s",
      tostring(zero_default), tostring(zero_allowed),
      tostring(negative_default), tostring(below_min), tostring(above_min)))
  config.issue119_number = nil

  local saved_range = config.police_sight_range
  local saved_factor = config.police_sneak_range_factor
  local saved_fov = config.police_fov_deg
  local observer = vector.new(9000, 1, 9000)
  config.police_sight_range = 0
  config.police_sneak_range_factor = 0.4
  config.police_fov_deg = 140
  local range_zero = TagAgitator.detection.can_see(observer, 0,
    vector.new(9000, 1, 9010), nil)
  config.police_sight_range = 15
  config.police_fov_deg = 0
  local fov_zero = TagAgitator.detection.can_see(observer, 0,
    vector.new(9010, 1, 9010), nil)
  local sneak = make_player("issue119sneak", {x=9000, y=1, z=9005})
  sneak:set_controls({sneak = true})
  config.police_fov_deg = 140
  config.police_sneak_range_factor = 0
  local factor_zero = TagAgitator.detection.can_see(observer, 0,
    sneak:get_pos(), sneak)
  check("Issue #119: Sicht-Settings 0 nutzen einheitlich ihre Defaults",
    range_zero and fov_zero and factor_zero,
    string.format("range=%s fov=%s factor=%s",
      tostring(range_zero), tostring(fov_zero), tostring(factor_zero)))
  config.police_sight_range = saved_range
  config.police_sneak_range_factor = saved_factor
  config.police_fov_deg = saved_fov

  local saved_patrol = config.police_patrol_speed
  local saved_players = players_list
  local saved_vm = vm_last
  players_list = {}
  vm_last = nil
  config.police_patrol_speed = 0
  local cop = minetest.add_entity({x=9100, y=1, z=9100}, "tag_agitator:police")
  local ent = cop and cop:get_luaentity()
  local patrol_velocity = nil
  if ent then
    ent.state = "PATROL"
    ent.waypoints = {vector.new(9100, 1, 9110)}
    ent.waypoint_index = 1
    registered_entities["tag_agitator:police"].on_step(ent, 0.2)
    patrol_velocity = cop:get_velocity().z
  end
  check("Issue #119: NPC-Patrouillentempo 0 nutzt Default 2.0",
    patrol_velocity ~= nil and math.abs(patrol_velocity - 2.0) < 0.01,
    tostring(patrol_velocity))
  if cop then
    cop:remove()
    TagAgitator.police.active[cop] = nil
  end
  config.police_patrol_speed = saved_patrol
  players_list = saved_players
  vm_last = saved_vm

  local saved_rect = config.patrol_rect_size
  local saved_spawn = TagAgitator.police.spawn
  local rectangle_size = nil
  config.patrol_rect_size = 0
  TagAgitator.police.spawn = function(pos, waypoints)
    rectangle_size = vector.distance(pos, waypoints[1])
    return {}
  end
  local command_ok, command_msg = registered_chatcommands["tag_agitator"].func(
    "urs", "spawn 100 1 200")
  TagAgitator.police.spawn = saved_spawn
  config.patrol_rect_size = saved_rect
  check("Issue #119: Patrouillen-Rechteck 0 nutzt Default 10",
    command_ok and rectangle_size == 10
      and command_msg:find("10x10", 1, true) ~= nil,
    string.format("ok=%s size=%s msg=%s", tostring(command_ok),
      tostring(rectangle_size), tostring(command_msg)))

  local saved_reinforce = config.police_reinforce_radius
  local saved_spread = config.police_reinforce_spread
  local reinforce_pos = vector.new(9200, 1, 9200)
  local cop_a = minetest.add_entity(reinforce_pos, "tag_agitator:police")
  local cop_b = minetest.add_entity(vector.new(9205, 1, 9200),
    "tag_agitator:police")
  local ent_a = cop_a and cop_a:get_luaentity()
  local ent_b = cop_b and cop_b:get_luaentity()
  if ent_a then ent_a.state = "PATROL" end
  if ent_b then ent_b.state = "PATROL" end
  config.police_reinforce_radius = 0
  local called_zero, female_zero = TagAgitator.police.call_reinforcements(
    reinforce_pos, nil, nil)
  local radius_zero = called_zero == 0 and female_zero == false
    and ent_a and ent_a.state == "PATROL" and ent_b and ent_b.state == "PATROL"
  config.police_reinforce_radius = 30
  config.police_reinforce_spread = 0
  local called_spread = TagAgitator.police.call_reinforcements(
    reinforce_pos, nil, nil)
  local spread_zero = called_spread == 2 and ent_a and ent_b
    and ent_a.last_known and ent_b.last_known
    and vector.distance(ent_a.last_known, reinforce_pos) == 0
    and vector.distance(ent_b.last_known, reinforce_pos) == 0
  check("Issue #119: Ruf-Radius und Suchpunkt-Verteilung erlauben dokumentiertes 0",
    radius_zero and spread_zero,
    string.format("radius=%s spread=%s called=%s",
      tostring(radius_zero), tostring(spread_zero), tostring(called_spread)))
  if cop_a then
    cop_a:remove()
    TagAgitator.police.active[cop_a] = nil
  end
  if cop_b then
    cop_b:remove()
    TagAgitator.police.active[cop_b] = nil
  end
  config.police_reinforce_radius = saved_reinforce
  config.police_reinforce_spread = saved_spread

  local saved_duration = config.spray_duration
  local saved_cooldown = config.spray_cooldown
  local saved_shake = config.spray_shake_duration
  local saved_protected = force_protected
  local graffiti = TagAgitator.graffiti
  local player_name = "issue119spray"
  local player = make_player(player_name, {x=9300, y=1, z=9300})
  players_by_name[player_name] = player
  player:set_controls({LMB = true})
  force_protected = false
  config.spray_duration = 0
  config.spray_cooldown = 0
  config.spray_shake_duration = 0
  local under = vector.new(9300, 1, 9302)
  local pointed = {type = "node", under = under,
    above = vector.new(9300, 1, 9303)}
  local key = minetest.pos_to_string(under)
  graffiti.remove_entry(key)
  local pending_start = #pending
  local before = minetest.get_us_time() / 1000000
  graffiti.on_use_spray(nil, player, pointed, "LMB")
  local job = graffiti.active[player_name]
  local cooldown = graffiti.cooldowns[player_name]
  local callbacks_ok = true
  for _ = 1, 5 do
    local count = #pending
    for index = pending_start + 1, count do
      if not pcall(pending[index].f) then callbacks_ok = false end
    end
  end
  local after = minetest.get_us_time() / 1000000
  check("Issue #119: Sprühdauern und Cooldown erlauben dokumentiertes 0",
    job ~= nil and callbacks_ok and graffiti.storage[key] ~= nil
      and graffiti.active[player_name] == nil and cooldown ~= nil
      and cooldown >= before and cooldown - before < 1 and after >= before,
    string.format("job=%s ok=%s stored=%s active=%s cooldown=%s",
      tostring(job ~= nil), tostring(callbacks_ok),
      tostring(graffiti.storage[key] ~= nil),
      tostring(graffiti.active[player_name] ~= nil), tostring(cooldown)))
  graffiti.remove_entry(key)
  graffiti.active[player_name] = nil
  graffiti.cooldowns[player_name] = nil
  players_by_name[player_name] = nil
  config.spray_duration = saved_duration
  config.spray_cooldown = saved_cooldown
  config.spray_shake_duration = saved_shake
  force_protected = saved_protected
end
