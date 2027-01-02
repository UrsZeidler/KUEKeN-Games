-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_6_altstadt_produktiv_geladen.

  check("Level 6 Passanten: Versiegelte Basis wird nicht als Fallback gespawnt",
    sealed_spawned6b == 0 and #objects_list == saved_objects6b,
    string.format("spawned=%d objects=%d/%d", sealed_spawned6b,
      #objects_list, saved_objects6b))

   vm_ground6 = vm_last
   ground_index6 = (home6.z - vm_ground6.emin.z) * vm_ground6.W
    * vm_ground6.H + (0 - vm_ground6.emin.y) * vm_ground6.W
    + (home6.x - vm_ground6.emin.x) + 1
   saved_ground6 = vm_ground6.data[ground_index6]
   outside6 = vector.new(origin6.x + 129, 1, origin6.z + 11)
   outside_ground_index6 = (outside6.z - vm_ground6.emin.z)
    * vm_ground6.W * vm_ground6.H + (0 - vm_ground6.emin.y) * vm_ground6.W
    + (outside6.x - vm_ground6.emin.x) + 1
   saved_outside_ground6 = vm_ground6.data[outside_ground_index6]
  vm_ground6.data[outside_ground_index6] = saved_ground6
  wander6.reset_navigation(6)
   outside_rejected6 = not wander6.is_reachable_spot(outside6, 6, home6)
  vm_ground6.data[outside_ground_index6] = saved_outside_ground6
  wander6.reset_navigation(6)
   collision_key6 = voxel_key6(129, 11)
   invalid_level_rejected6 = not wander6.is_reachable_spot(home6, 999, home6)
   wrong_height_rejected6 = not wander6.is_reachable_spot(
    vector.new(home6.x, 2, home6.z), 6, home6)
   outside_home_rejected6 = not wander6.is_reachable_spot(home6, 6,
    vector.new(origin6.x - 1, 1, home6.z))
  check("Level 6 Passanten: Kartenrand wird abgelehnt",
    outside_rejected6 and invalid_level_rejected6 and wrong_height_rejected6
      and outside_home_rejected6 and collision_key6 == voxel_key6(1, 12)
      and reached_voxels6[collision_key6]
      and vm_ground6.data[outside_ground_index6] == saved_outside_ground6,
    string.format("rejected=%s level=%s height=%s home=%s collision=%s reached=%s restored=%s",
      tostring(outside_rejected6), tostring(invalid_level_rejected6),
      tostring(wrong_height_rejected6), tostring(outside_home_rejected6),
      tostring(collision_key6 == voxel_key6(1, 12)),
      tostring(reached_voxels6[collision_key6]),
      tostring(vm_ground6.data[outside_ground_index6] == saved_outside_ground6)))

  vm_ground6.data[ground_index6] = 0
  wander6.reset_navigation(6)
   ground_rejected6 = not wander6.is_reachable_spot(home6, 6, home6)
  vm_ground6.data[ground_index6] = saved_ground6
  wander6.reset_navigation(6)
   spawn_ground_index6 = (spawn6.z - vm_ground6.emin.z) * vm_ground6.W
    * vm_ground6.H + (0 - vm_ground6.emin.y) * vm_ground6.W
    + (spawn6.x - vm_ground6.emin.x) + 1
   saved_spawn_ground6 = vm_ground6.data[spawn_ground_index6]
  vm_ground6.data[spawn_ground_index6] = 0
  wander6.reset_navigation(6)
   spawn_ground_rejected6 = not wander6.is_reachable_spot(home6, 6, home6)
  vm_ground6.data[spawn_ground_index6] = saved_spawn_ground6
  wander6.reset_navigation(6)
  check("Level 6 Passanten: Fehlender Boden wird abgelehnt",
    ground_rejected6 and spawn_ground_rejected6
      and vm_ground6.data[ground_index6] == saved_ground6
      and vm_ground6.data[spawn_ground_index6] == saved_spawn_ground6,
    string.format("rejected=%s spawn=%s restored=%s/%s",
      tostring(ground_rejected6), tostring(spawn_ground_rejected6),
      tostring(vm_ground6.data[ground_index6] == saved_ground6),
      tostring(vm_ground6.data[spawn_ground_index6] == saved_spawn_ground6)))

   saved_random6n = math.random
   random_state6n = 1
  random6n = function(a, b)
    random_state6n = (random_state6n * 74 + 39) % 2147483647
    local value = random_state6n / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then
      return 1 + math.floor(value * a)
    end
    return value
  end
  npc_cell_bad6 = function(pos)
    local x = math.floor(pos.x - origin6.x)
    local z = math.floor(pos.z - origin6.z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then
      return true
    end
    return not reached_voxels6[voxel_key6(x, z)]
  end
  side_case6 = function(want_valid)
    for z = 0, 127 do
      for x = 0, 127 do
        if reached_voxels6[voxel_key6(x, z)] then
          for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
            local fx, fz = x + d[1], z + d[2]
            local feet = registered_nodes[nm6(fx, 1, fz)]
            local head = registered_nodes[nm6(fx, 2, fz)]
            if (feet and feet.walkable) or (head and head.walkable) then
              local sx, sz = d[2], -d[1]
              local side = registered_nodes[nm6(x + sx, 1, z + sz)]
              if not (side and side.walkable) then
                local tx, tz = x + sx * 6, z + sz * 6
                local valid = tx >= 0 and tx < 128 and tz >= 0 and tz < 128
                  and reached_voxels6[voxel_key6(tx, tz)] == true
                if valid == want_valid then
                  return {x = x, z = z, dx = d[1], dz = d[2], tx = tx, tz = tz}
                end
              end
            end
          end
        end
      end
    end
    return nil
  end
  run_side_case6 = function(case)
    local pos = vector.new(origin6.x + case.x, 1, origin6.z + case.z)
    local entity = {
      home_origin = home6,
      level_index = 6,
      block_log_timer = 999,
      happy = false,
      target = vector.new(pos.x + case.dx * 2, 1, pos.z + case.dz * 2),
      object = {get_pos = function() return pos end},
    }
    wander6.move_step(entity, pos)
    return entity.target
  end
   valid_side6 = side_case6(true)
   invalid_side6 = side_case6(false)
   saved_random6s = math.random
  random_state6n = 777
  math.random = random6n
  wander6.reset_navigation(6)
   valid_target6 = valid_side6 and run_side_case6(valid_side6) or nil
   invalid_target6 = invalid_side6 and run_side_case6(invalid_side6) or nil
  math.random = saved_random6s
   valid_side_ok6 = valid_side6 and valid_target6
    and valid_target6.x == origin6.x + valid_side6.tx
    and valid_target6.z == origin6.z + valid_side6.tz
   invalid_side_ok6 = invalid_side6 and invalid_target6
    and (invalid_target6.x ~= origin6.x + invalid_side6.tx
      or invalid_target6.z ~= origin6.z + invalid_side6.tz)
    and not npc_cell_bad6(invalid_target6)
  check("Level 6 Passanten: Ausweichziele verwenden die Reachability",
    valid_side_ok6 and invalid_side_ok6,
    string.format("valid=%s invalid=%s target=%s",
      tostring(valid_side_ok6), tostring(invalid_side_ok6),
      invalid_target6 and minetest.pos_to_string(invalid_target6) or "nil"))

   spawn_total6n, spawn_bad6n = 0, 0
  math.random = random6n
  for seed = 1, 10 do
    random_state6n = seed
    local before = #objects_list
    local spawned = agitator_npcs.spawn_civilians(6, 25)
    if spawned ~= 25 then
      spawn_bad6n = spawn_bad6n + 1
    end
    for i = before + 1, #objects_list do
      local obj = objects_list[i]
      local ent = obj and obj:get_luaentity()
      if ent and ent.name == "agitator_npcs:passant" then
        spawn_total6n = spawn_total6n + 1
        if npc_cell_bad6(obj:get_pos()) then
          spawn_bad6n = spawn_bad6n + 1
        end
      end
    end
    for i = #objects_list, before + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
  end
  check("Level 6 Passanten: 250 deterministische Spawns erreichen die Aussenflaeche",
    spawn_total6n == 250 and spawn_bad6n == 0,
    string.format("total=%d bad=%d", spawn_total6n, spawn_bad6n))

   wander_total6n, wander_bad6n, wander_moved6n = 0, 0, 0
  random_state6n = 991
  for _, base in ipairs(civilians6) do
    local entity = {home_origin = base,
      object = {get_pos = function() return base end}}
    for _ = 1, 40 do
      local target = wander6.wander_target(entity)
      wander_total6n = wander_total6n + 1
      if npc_cell_bad6(target) then
        wander_bad6n = wander_bad6n + 1
      end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved6n = wander_moved6n + 1
      end
    end
  end
  math.random = saved_random6n
  check("Level 6 Passanten: 1000 Wanderziele bleiben auf der Aussenflaeche",
    wander_total6n == 1000 and wander_bad6n == 0 and wander_moved6n > 100,
    string.format("total=%d bad=%d moved=%d",
      wander_total6n, wander_bad6n, wander_moved6n))
  wander6.reset_navigation()

   painter_key6 = "altstadt-review-route"
   saved_storage6p = TagAgitator.graffiti.storage
   saved_persisted6p = storage_data["graffiti"]
   saved_objects6p = #objects_list
   saved_random6p = math.random
   painter_entry6 = {
    pos = vector.new(origin6.x + 1, 1, origin6.z + 9),
    dir = {x = 1, y = 0, z = 0},
  }
  TagAgitator.graffiti.storage = {[painter_key6] = painter_entry6}
   painter_target6 = vector.new(origin6.x + 2, 1, origin6.z + 9)
   random_values6 = {0.224444609188, 0.495901120946, 0, 0.5}
   random_calls6 = 0
  math.random = function()
    random_calls6 = random_calls6 + 1
    return random_values6[random_calls6] or 0.5
  end
   bad_spawn6 = TagAgitator.painter_path.find_spawn_pos(
    painter_entry6, painter_target6)
   default_calls6 = random_calls6
  bad_route6 = nil
  if bad_spawn6 then
    bad_route6 = TagAgitator.painter.find_path(bad_spawn6, painter_target6)
  end
   bad_free6 = bad_spawn6
    and TagAgitator.painter_path.free_spot(bad_spawn6) or false
   bad_cell_x6 = bad_spawn6
    and math.floor(bad_spawn6.x - origin6.x + 0.5) or -1
   bad_cell_z6 = bad_spawn6
    and math.floor(bad_spawn6.z - origin6.z + 0.5) or -1
   bad_char6 = map_char6(bad_cell_x6, bad_cell_z6)
  check("Level 6 Maler: Review-Spawn ist freier H-Innenraum ohne Lokalroute",
    bad_cell_x6 == 4 and bad_cell_z6 == 29 and bad_char6 == "H"
      and default_calls6 == 2 and bad_spawn6 ~= nil
      and math.abs(bad_spawn6.x - (origin6.x + 4.194982)) < 0.000001
      and math.abs(bad_spawn6.z - (origin6.z + 28.726544)) < 0.000001
      and bad_free6 and bad_route6 == nil,
    string.format("char=%s cell=%d,%d calls=%d spawn=%s free=%s route=%s",
      bad_char6, bad_cell_x6, bad_cell_z6, default_calls6,
      bad_spawn6 and string.format("%.3f,%.3f",
        bad_spawn6.x - origin6.x, bad_spawn6.z - origin6.z) or "nil",
      tostring(bad_free6), tostring(bad_route6 ~= nil)))

  random_calls6 = 0
   called6p = TagAgitator.painter.summon_near(painter_target6)
  math.random = saved_random6p
   painter_object6 = objects_list[#objects_list]
   painter_entity6 = painter_object6 and painter_object6:get_luaentity()
   painter_spawn6 = painter_object6 and painter_object6:get_pos()
   route_retry6 = called6p and painter_entity6 ~= nil
    and painter_entity6.route ~= nil and #painter_entity6.route >= 1
    and random_calls6 == 4 and painter_spawn6 ~= nil
    and math.abs(painter_spawn6.x - (origin6.x + 21)) < 0.001
    and math.abs(painter_spawn6.z - (origin6.z + 9)) < 0.001
  check("Level 6 Maler: summon_near wechselt nach fehlender Route den Spawn",
    route_retry6,
    string.format("called=%s calls=%d spawn=%s route=%s",
      tostring(called6p), random_calls6,
      painter_spawn6 and string.format("%.3f,%.3f",
        painter_spawn6.x - origin6.x, painter_spawn6.z - origin6.z) or "nil",
      tostring(painter_entity6 and painter_entity6.route ~= nil)))

   removed6p, removal_dist6p, removal_age6p = false, nil, nil
  if painter_entity6 then
    local painter_def6 = registered_entities["agitator_tag:painter"]
    for _ = 1, 400 do
      painter_def6.on_step(painter_entity6, 0.2)
      local pos = painter_entity6.object:get_pos()
      local dist = vector.distance(vector.new(pos.x, 0, pos.z),
        vector.new(painter_target6.x, 0, painter_target6.z))
      if not TagAgitator.graffiti.storage[painter_key6] then
        removed6p, removal_dist6p, removal_age6p = true, dist, painter_entity6.age
        break
      end
    end
  end
  check("Level 6 Maler: Anfahrt uebertuencht nah am Symbol statt per Timeout",
    removed6p and removal_dist6p < 0.8 and removal_age6p < 60,
    string.format("removed=%s dist=%s age=%s", tostring(removed6p),
      tostring(removal_dist6p), tostring(removal_age6p)))

  TagAgitator.painter.clear_summon(painter_key6)
  TagAgitator.graffiti.storage = saved_storage6p
  storage_data["graffiti"] = saved_persisted6p
  math.random = saved_random6p
  for i = #objects_list, saved_objects6p + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end

  vm_last = saved_vm6

   menu6 = make_player("altstadt_menu", {x=0, y=20, z=0})
  players_by_name["altstadt_menu"] = menu6
   saved_shown6 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu6, "agitator:levels", { level_sel = "Level 6" })
  end
   last6 = shown_formspecs[#shown_formspecs]
  check("Level 6 Altstadt: Menue mit Meta und Minimap",
    last6 ~= nil and last6.spec:find("agitator_mapgen_minimap_level6.png", 1, true) ~= nil
      and last6.spec:find("Zeit: 7:00", 1, true) ~= nil
      and last6.spec:find("Symbole: 7", 1, true) ~= nil
      and last6.spec:find("Cops: 8", 1, true) ~= nil
      and last6.spec:find("Passanten: 25", 1, true) ~= nil
      and last6.spec:find("Karte fuer 3 bis 8 Spieler ausgelegt.", 1, true) ~= nil
      and last6.spec:find("Tageszeit: Daemmerung", 1, true) ~= nil,
    tostring(last6 and last6.spec:sub(1, 240)))
  shown_formspecs = saved_shown6
  players_by_name["altstadt_menu"] = nil

   saved_players6, saved_pending6 = players_list, pending
   saved_random6 = math.random
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(5)
  agitator.level.running = true
  agitator.win_level()
   planned6 = #pending > 0 and agitator.current_level == 5
  for _, p in ipairs(pending) do p.f() end
   advanced6 = agitator.current_level == 6 and agitator.level.running == true
  check("Level 6 Altstadt: Auto-Advance von Level 5", planned6 and advanced6,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned6), tostring(advanced6), tostring(agitator.current_level)))

  players_list, pending = {}, {}
  agitator.start_level(6)
  for _, p in ipairs(pending) do p.f() end
