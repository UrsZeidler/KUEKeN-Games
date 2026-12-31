-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_10_regierung_produktiv_geladen.
  for y = 1, 24 do
    for x = 120, 137 do
      local expected = k_material10(x, 46, y)
      if y <= 7 and (x == 122 or x == 128 or x == 129 or x == 135) then
        expected = "agitator_nodes:government_stone"
      elseif y <= 7 and ((x >= 123 and x <= 127) or (x >= 130 and x <= 134)) then
        expected = "agitator_nodes:government_glass"
      end
      if y == 8 and x >= 122 and x <= 135 then
        expected = "agitator_nodes:government_stone"
      end
      for _, flag in ipairs({
        { key = "blue", x = 120 },
        { key = "black", x = 136 },
      }) do
        if (x == flag.x or x == flag.x + 1) and y >= 7 and y <= 10 then
          local column = flag.x + 1 - x
          local row = 10 - y
          expected = "agitator_nodes:government_flag_" .. flag.key
            .. "_" .. (column + 2 * row)
        end
      end
      geometry_expect10(nm10(x, y, 46) == expected,
        string.format("Kanzleramtstuer %d y=%d %s", x, y, expected))
    end
  end
  for x = 123, 134 do
    if x <= 127 or x >= 130 then
      for y = 1, 7 do
        geometry_expect10(nm10(x, y, 45) == "air", "Wand hinter Glastuer")
      end
    end
  end
  geometry_expect10(nm10(128, 12, 20) == "air", "Kubus innen nicht hohl")
  check("Level 10 Regierung: Regierungsmaterialien, H-Huellen, Nische, Fahnen, Grossbaeume, Brunnen und Schilder zellgenau",
    geometry10, geometry_bad10)

   doors_ok10 = door_pairs10 == 22 and #h_door_list10 == 22
  for _, door in ipairs(h_door_list10) do
    local x, z, ox, oz = door[1], door[2], door[3], door[4]
    doors_ok10 = doors_ok10
      and nm10(x, 1, z) == "agitator_nodes:government_door_lower"
      and nm10(x, 2, z) == "agitator_nodes:government_door_upper"
      and road10(map_char10(x + ox, z + oz))
      and nm10(x + ox, 1, z + oz) == "air"
      and nm10(x + ox, 2, z + oz) == "air"
  end
  for _, part in ipairs({ "lower", "upper" }) do
    local def = registered_nodes["agitator_nodes:government_door_" .. part]
    doors_ok10 = doors_ok10 and def ~= nil and def.walkable == true
      and def.groups ~= nil and def.groups.unbreakable == 1
      and def.tiles[1] == "agitator_door_" .. part .. ".png"
  end
  check("Level 10 Regierung: 22 geschlossene Haustueren an den Strassenseiten",
    doors_ok10, string.format("pairs=%d", door_pairs10))

   lawn_def10 = registered_nodes["agitator_nodes:government_lawn"]
   water_def10 = registered_nodes["agitator_nodes:government_water"]
   warning_ok10 = lawn_def10 ~= nil and lawn_def10.walkable == true
    and lawn_def10.groups ~= nil and lawn_def10.groups.protected_lawn == 1
    and lawn_def10.groups.npc_blocked == 1
    and water_def10 ~= nil and water_def10.walkable == false
    and water_def10.liquidtype == "source" and water_def10.drowning == 1
    and water_def10.liquid_renewable == false
    and water_def10.groups ~= nil and water_def10.groups.not_sprayable == 1
  for tile = 0, 3 do
    local def = registered_nodes["agitator_nodes:government_warning_" .. tile]
    local column, row = tile % 2, math.floor(tile / 2)
    local expected = "agitator_regierung_warning.png^[sheet:2x2:"
      .. column .. "," .. row .. "]"
    warning_ok10 = warning_ok10 and def ~= nil and def.tiles[5] == expected
      and def.light_source == 4 and def.groups ~= nil
      and def.groups.not_sprayable == 1 and def.groups.unbreakable == 1
  end
  check("Level 10 Regierung: Rasen-, Wasser- und vier Warnschild-Nodes mit korrekten Eigenschaften",
    warning_ok10, "Node-Definitionen")
   glass_def10 = registered_nodes["agitator_nodes:government_glass"]
   facade_nodes_ok10 = glass_def10 ~= nil and glass_def10.walkable == true
    and glass_def10.drawtype == "glasslike" and glass_def10.light_source == 3
    and glass_def10.groups ~= nil and glass_def10.groups.unbreakable == 1
    and glass_def10.groups.not_sprayable == 1
  for _, color in ipairs({ "blue", "black" }) do
    for tile = 0, 7 do
      local def = registered_nodes["agitator_nodes:government_flag_" .. color .. "_" .. tile]
      local column, row = tile % 2, math.floor(tile / 2)
      local expected = "agitator_regierung_flag_" .. color
        .. ".png^[sheet:2x4:" .. column .. "," .. row .. "]"
      facade_nodes_ok10 = facade_nodes_ok10 and def ~= nil and def.walkable == true
        and def.tiles[5] == expected and def.groups ~= nil
        and def.groups.unbreakable == 1 and def.groups.not_sprayable == 1
    end
  end
  check("Level 10 Regierung: Glas blockiert und sechzehn Fahnenkacheln sind unbespruehbar",
    facade_nodes_ok10, "Glas- und Fahnen-Node-Definitionen")
  check("Level 10 Regierung: Keine zusaetzlichen Wandlampen",
    lamp_count10 == 0, string.format("lamp_count=%d", lamp_count10))
   warning_key10 = minetest.pos_to_string(vector.new(origin10.x + 60, 1, origin10.z + 233))
   warning_direct10 = TagAgitator.graffiti.place_graffiti(
    vector.new(origin10.x + 60, 1, origin10.z + 233), { x = 0, y = 0, z = 1 }, nil)
  check("Level 10 Regierung: Warnschild nimmt kein Graffiti an",
    warning_direct10 == false and TagAgitator.graffiti.storage[warning_key10] == nil,
    string.format("direct=%s", tostring(warning_direct10)))
  TagAgitator.graffiti.remove_entry(warning_key10)

   free_map10, free_count10 = {}, 0
  for z = 0, 255 do
    for x = 0, 255 do
      local ground_def = registered_nodes[nm10(x, 0, z)]
      local feet_def = registered_nodes[nm10(x, 1, z)]
      local head_def = registered_nodes[nm10(x, 2, z)]
      local free = ground_def and ground_def.walkable
        and not (feet_def and feet_def.walkable)
        and not (head_def and head_def.walkable)
      if free then
        free_map10[z * 256 + x] = true
        free_count10 = free_count10 + 1
      end
    end
  end
   reached_map10 = { [244 * 256 + 128] = true }
   queue10 = { { 128, 244 } }
   head10 = 1
  while queue10[head10] do
    local cur = queue10[head10]
    head10 = head10 + 1
    for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      if nx >= 0 and nx < 256 and nz >= 0 and nz < 256 then
        local key = nz * 256 + nx
        if free_map10[key] and not reached_map10[key] then
          reached_map10[key] = true
          queue10[#queue10 + 1] = { nx, nz }
        end
      end
    end
  end
   reached_count10, sealed_h10, sealed_k10 = 0, 0, 0
   reach_ok10 = true
  for _ in pairs(reached_map10) do reached_count10 = reached_count10 + 1 end
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      local reached = reached_map10[z * 256 + x] == true
      local player_cell = open10(c) or c == "G"
      if reached ~= player_cell then reach_ok10 = false end
      if c == "H" and free_map10[z * 256 + x] and not reached then
        sealed_h10 = sealed_h10 + 1
      elseif c == "K" and free_map10[z * 256 + x] and not reached then
        sealed_k10 = sealed_k10 + 1
      end
    end
  end
  check("Level 10 Regierung: 52633 Spielerzellen erreicht, Rasen betretbar und H-/K-Innenraeume versiegelt",
    reach_ok10 and reached_count10 == 52633 and free_count10 > reached_count10
      and sealed_h10 > 0 and sealed_k10 > 0,
    string.format("free=%d reached=%d sealed_h=%d sealed_k=%d ok=%s",
      free_count10, reached_count10, sealed_h10, sealed_k10, tostring(reach_ok10)))

   npc_home10 = civilians10[1]
   npc_base_ok10 = agitator_npcs.wander.is_reachable_spot(npc_home10, 10, npc_home10)
   npc_lawn10 = vector.new(origin10.x + 56, 1, origin10.z + 144)
   npc_lawn_ok10 = not agitator_npcs.wander.is_reachable_spot(npc_lawn10, 10, npc_home10)
  check("Level 10 Regierung: NPC-Navigation sperrt geschuetzten Rasen",
    npc_base_ok10 and npc_lawn_ok10,
    string.format("base=%s lawn=%s", tostring(npc_base_ok10), tostring(npc_lawn_ok10)))

  npc_bad10 = function(pos)
    local x = math.floor(pos.x - origin10.x)
    local z = math.floor(pos.z - origin10.z)
    if x < 0 or x >= 256 or z < 0 or z >= 256 then return true end
    local c = map_char10(x, z)
    return reached_map10[z * 256 + x] ~= true or c == "G" or c == "T"
  end
   saved_random10_npc = math.random
   random_state10_npc = 1
  random10_npc = function(a, b)
    random_state10_npc = (random_state10_npc * 74 + 39) % 2147483647
    local value = random_state10_npc / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then return 1 + math.floor(value * a) end
    return value
  end
   saved_objects10_npc = #objects_list
  math.random = random10_npc
   spawned10_npc = agitator_npcs.spawn_civilians(10, 40)
   spawn_total10_npc, spawn_bad10_npc = 0, 0
  for index = saved_objects10_npc + 1, #objects_list do
    local obj = objects_list[index]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total10_npc = spawn_total10_npc + 1
      if npc_bad10(obj:get_pos()) then spawn_bad10_npc = spawn_bad10_npc + 1 end
    end
  end
  check("Level 10 Regierung: 40 NPC-Spawns auf erreichbaren Nicht-Rasen-Zellen",
    spawned10_npc == 40 and spawn_total10_npc == 40 and spawn_bad10_npc == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned10_npc, spawn_total10_npc, spawn_bad10_npc))
  for index = #objects_list, saved_objects10_npc + 1, -1 do
    objects_list[index]:remove()
    objects_list[index] = nil
  end
   wander_total10, wander_bad10, wander_moved10 = 0, 0, 0
  random_state10_npc = 991
  for _, base in ipairs(civilians10) do
    local entity = { home_origin = base,
      object = { get_pos = function() return base end } }
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total10 = wander_total10 + 1
      if npc_bad10(target) then wander_bad10 = wander_bad10 + 1 end
      if target.x ~= base.x or target.z ~= base.z then wander_moved10 = wander_moved10 + 1 end
    end
  end
  math.random = saved_random10_npc
  agitator_npcs.wander.reset_navigation()
  check("Level 10 Regierung: 800 Wanderziele bleiben auf Wegen und verlassen den Rasen nicht",
    wander_total10 == 800 and wander_bad10 == 0 and wander_moved10 > 40,
    string.format("total=%d bad=%d moved=%d",
      wander_total10, wander_bad10, wander_moved10))

  do
    local passant_def10 = registered_entities["agitator_npcs:passant"]
    local saved_objects10_move = #objects_list
    local saved_random10_move = math.random
    random_state10_npc = 6
    math.random = random10_npc
    local move_start10 = vector.new(origin10.x + 147, 1, origin10.z + 172)
    local move_obj10 = minetest.add_entity(move_start10, "agitator_npcs:passant",
      string.format("%d,%d,%d", move_start10.x, move_start10.y, move_start10.z))
    local move_ent10 = move_obj10 and move_obj10:get_luaentity()
    local move_setup_ok10 = move_ent10 ~= nil
    local lawn_entries10, first_lawn_entry10, target_changes10 = 0, nil, 0
    if move_ent10 then
      move_ent10.level_index = 10
      move_ent10.home_origin = move_start10
      move_ent10.check_timer = 999
      move_ent10.stuck_timer = 0
      move_ent10.block_log_timer = 999
      move_ent10.still_log_timer = 999
      move_ent10.target = vector.new(origin10.x + 161, 1, origin10.z + 172)
      local initial_ground10 = minetest.get_node(
        vector.new(origin10.x + 148, 0, origin10.z + 172))
      local initial_def10 = registered_nodes[initial_ground10.name]
      move_setup_ok10 = initial_def10 ~= nil and initial_def10.groups ~= nil
        and initial_def10.groups.npc_blocked == 1
      local previous_target10 = move_ent10.target
      for step = 1, 200 do
        passant_def10.on_step(move_ent10, 0.2)
        if move_ent10.target ~= previous_target10 then
          target_changes10 = target_changes10 + 1
          previous_target10 = move_ent10.target
        end
        local velocity10 = move_obj10:get_velocity()
        local pos10 = move_obj10:get_pos()
        move_obj10:set_pos(vector.new(pos10.x + velocity10.x * 0.2,
          pos10.y, pos10.z + velocity10.z * 0.2))
        local new_pos10 = move_obj10:get_pos()
        local ground_y10 = math.floor(new_pos10.y + 0.6) - 1
        local ground10 = minetest.get_node(vector.new(
          math.floor(new_pos10.x), ground_y10, math.floor(new_pos10.z)))
        local ground_def10 = registered_nodes[ground10.name]
        if ground_def10 and ground_def10.groups
            and ground_def10.groups.npc_blocked == 1 then
          lawn_entries10 = lawn_entries10 + 1
          if not first_lawn_entry10 then first_lawn_entry10 = step end
        end
      end
    end
    local move_final10 = move_obj10
      and minetest.pos_to_string(move_obj10:get_pos()) or "nil"
    math.random = saved_random10_move
    for index = #objects_list, saved_objects10_move + 1, -1 do
      objects_list[index]:remove()
      objects_list[index] = nil
    end
    agitator_npcs.wander.reset_navigation()
    check("Level 10 Regierung: Echte NPC-Bewegung und Ausweichen betreten keinen Rasen",
      move_setup_ok10 and lawn_entries10 == 0 and target_changes10 > 0,
      string.format("setup=%s entries=%d first=%s changes=%d final=%s",
        tostring(move_setup_ok10), lawn_entries10, tostring(first_lawn_entry10),
        target_changes10, move_final10))
  end
