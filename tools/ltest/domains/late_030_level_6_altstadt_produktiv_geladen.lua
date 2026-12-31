-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_6_altstadt_produktiv_geladen.

   mg = agitator_mapgen
   cfg6 = mg.LEVELS[6]
  check("Level 6 Altstadt: produktiv geladen",
    #mg.LEVELS == 10 and cfg6 ~= nil and cfg6.time_limit == 420
      and cfg6.required_symbols == 7 and cfg6.cops == 8
      and cfg6.civilians == 25 and cfg6.symbol_abstand == 20
      and cfg6.players_min == 3 and cfg6.players_max == 8
      and cfg6.seed == 6 and cfg6.tageszeit == 0.75
      and cfg6.police_speed == 3.0 and cfg6.skin == "altstadt"
      and cfg6.house_floors == 2 and mg.LEVELS[5].house_floors == nil
      and cfg6.house_doors == "closed" and mg.LEVELS[5].house_doors == "open"
      and cfg6.map.w == 128 and cfg6.map.h == 128,
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg6 ~= nil)))

   cops6, civilians6 = mg.cop_spawns(6), mg.civilian_spawns(6)
   points6 = mg.street_points(6)
   routes6 = #cops6 == 8 and #civilians6 == 25 and #points6 > 0
  for index, pos in ipairs(cops6) do
    local route = mg.patrol_route(6, pos, index)
    routes6 = routes6 and route ~= nil and #route >= 2
  end
  check("Level 6 Altstadt: Marker und alle Patrouillenrouten", routes6,
    string.format("cops=%d civilians=%d points=%d routes=%s",
      #cops6, #civilians6, #points6, tostring(routes6)))

   saved_vm6 = vm_last
   spawn6 = nil
  mg.build_level(6, function(spawn) spawn6 = spawn end)
   origin6 = mg.level_origin(6)
  nm6 = function(x, y, z)
    return minetest.get_node(vector.new(origin6.x + x, y, origin6.z + z)).name
  end
   walls6 = spawn6 ~= nil and vector.distance(spawn6,
    vector.new(origin6.x + 66, 1, origin6.z + 64)) < 0.01
   lanterns6 = true
   spray_count6, lantern_count6 = 0, 0
   wall_bad6 = "none"
  for z = 0, 127 do
    local row = cfg6.map.rows[z + 1]
    for x = 0, 127 do
      local c = row:sub(x + 1, x + 1)
      if c == "S" then
        spray_count6 = spray_count6 + 1
        local wall_ok = nm6(x, 1, z) == "agitator_nodes:rusticated"
        for y = 2, 4 do
          wall_ok = wall_ok and nm6(x, y, z) == "agitator_nodes:fachwerk"
        end
        wall_ok = wall_ok and nm6(x, 5, z) == "air"
        if not wall_ok and wall_bad6 == "none" then
          wall_bad6 = string.format("%d,%d nodes=%s/%s/%s/%s/%s",
            x, z, nm6(x, 1, z), nm6(x, 2, z), nm6(x, 3, z),
            nm6(x, 4, z), nm6(x, 5, z))
        end
        walls6 = walls6 and wall_ok
      elseif c == "L" then
        lantern_count6 = lantern_count6 + 1
        for y = 1, 3 do
          lanterns6 = lanterns6 and nm6(x, y, z) == "agitator_nodes:lantern_post"
        end
        lanterns6 = lanterns6 and nm6(x, 4, z) == "agitator_nodes:lantern_on"
          and nm6(x, 5, z) == "air"
      end
    end
  end
  check("Level 6 Altstadt: Spawn und 28 Spruehwaende gebaut",
    walls6 and spray_count6 == 28,
    string.format("spawn=%s local=%d,%d,%d walls=%d bad=%s", tostring(spawn6),
      spawn6 and spawn6.x - origin6.x or -1,
      spawn6 and spawn6.y or -1, spawn6 and spawn6.z - origin6.z or -1,
      spray_count6, wall_bad6))

  map_char6 = function(x, z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then return "#" end
    return cfg6.map.rows[z + 1]:sub(x + 1, x + 1)
  end
   house_cells6, narrow6, trees6 = 0, 0, 0
   ground_bad6 = "none"
  for z = 0, 127 do
    for x = 0, 127 do
      local c = map_char6(x, z)
      if c == "H" then
        house_cells6 = house_cells6 + 1
        if nm6(x, 0, z) == "air" and ground_bad6 == "none" then
          ground_bad6 = string.format("%d,%d", x, z)
        end
      elseif c == "," then
        local horizontal = map_char6(x - 1, z) == "H"
          and map_char6(x + 1, z) == "H"
        local vertical = map_char6(x, z - 1) == "H"
          and map_char6(x, z + 1) == "H"
        if horizontal or vertical then narrow6 = narrow6 + 1 end
      end
      if nm6(x, 1, z) == "agitator_nodes:tree_trunk" then
        trees6 = trees6 + 1
      end
    end
  end
  check("Level 6 Altstadt: 10060 H-Zellen ohne Ein-Zellen-Luecken",
    house_cells6 == 10060 and narrow6 == 0 and ground_bad6 == "none",
    string.format("H=%d enge=%d boden=%s", house_cells6, narrow6, ground_bad6))
  check("Level 6 Altstadt: 11 Hofbaeume in sicheren H-Regionen",
    trees6 == 11, tostring(trees6))
  check("Level 6 Altstadt: 14 Laternen gebaut",
    lanterns6 and lantern_count6 == 14,
    string.format("lanterns=%d ok=%s", lantern_count6, tostring(lanterns6)))

  exterior_wall6 = function(x, z)
    return map_char6(x, z) == "H" and (map_char6(x - 1, z) ~= "H"
      or map_char6(x + 1, z) ~= "H" or map_char6(x, z - 1) ~= "H"
      or map_char6(x, z + 1) ~= "H")
  end
   exterior6, height_bad6 = 0, "none"
  for z = 0, 127 do
    for x = 0, 127 do
      if exterior_wall6(x, z) then
        exterior6 = exterior6 + 1
        if (nm6(x, 5, z) ~= "agitator_nodes:fachwerk"
          or nm6(x, 8, z) ~= "agitator_nodes:cornice"
          or nm6(x, 9, z) ~= "agitator_nodes:roof"
          or nm6(x, 11, z) ~= "air") and height_bad6 == "none" then
          height_bad6 = string.format("%d,%d nodes=%s/%s/%s/%s", x, z,
            nm6(x, 5, z), nm6(x, 8, z), nm6(x, 9, z), nm6(x, 11, z))
        end
      end
    end
  end
  check("Level 6 Altstadt: genau zwei Fachwerk-Geschosse",
    exterior6 == 1828 and height_bad6 == "none",
    string.format("exterior=%d height=%s", exterior6, height_bad6))

   window_names6 = {
    "agitator_nodes:window_altstadt",
    "agitator_nodes:window_altstadt_curtain",
    "agitator_nodes:window_altstadt_dark",
    "agitator_nodes:window_altstadt_lit",
  }
   window_counts6, old_windows6 = {}, 0
  for _, y in ipairs({3, 7}) do
    for z = 0, 127 do
      for x = 0, 127 do
        if exterior_wall6(x, z) then
          local name = nm6(x, y, z)
          if name == "agitator_nodes:window"
            or name == "agitator_nodes:window_lit" then
            old_windows6 = old_windows6 + 1
          end
          if name:find("window_altstadt", 1, true) then
            local k = name .. "@" .. y
            window_counts6[k] = (window_counts6[k] or 0) + 1
          end
        end
      end
    end
  end
   windows_ok6 = old_windows6 == 0
    and registered_nodes["agitator_nodes:window_altstadt_lit"].light_source == 6
   window_detail6 = {}
  for _, name in ipairs(window_names6) do
    local lower = window_counts6[name .. "@3"] or 0
    local upper = window_counts6[name .. "@7"] or 0
    windows_ok6 = windows_ok6 and lower > 0 and upper > 0
    window_detail6[#window_detail6 + 1] = string.format("%s=%d/%d",
      name:match("([^:]+)$"), lower, upper)
  end
  check("Level 6 Altstadt: vier Fensterarten in beiden Geschossen",
    windows_ok6, table.concat(window_detail6, ",")
      .. string.format(" old=%d", old_windows6))

  voxel_key6 = function(x, z) return z * 128 + x end
  free_cell6 = function(x, z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then return false end
    return nm6(x, 0, z) ~= "air" and nm6(x, 1, z) == "air"
      and nm6(x, 2, z) == "air"
  end
   free_voxels6 = {}
  for z = 0, 127 do
    for x = 0, 127 do
      if free_cell6(x, z) then free_voxels6[voxel_key6(x, z)] = true end
    end
  end
   reached_voxels6 = {}
   queue6 = {}
   start_key6 = voxel_key6(66, 64)
  if free_voxels6[start_key6] then
    reached_voxels6[start_key6] = true
    queue6[1] = {66, 64}
  end
   head6 = 1
  while queue6[head6] do
    local cur = queue6[head6]
    head6 = head6 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key6(nx, nz)
      if nx >= 0 and nx < 128 and nz >= 0 and nz < 128
        and free_voxels6[key] and not reached_voxels6[key] then
        reached_voxels6[key] = true
        queue6[#queue6 + 1] = {nx, nz}
      end
    end
  end
   doors6, door_count6 = true, 0
   door_bad6 = "none"
  for _, pos in ipairs({
      {5, 8, 5, 9}, {10, 54, 10, 55}, {10, 104, 10, 105},
      {5, 112, 5, 111}, {42, 20, 42, 21}, {44, 64, 44, 65},
      {44, 104, 44, 105}, {52, 100, 52, 99}, {78, 20, 78, 21},
      {87, 48, 87, 49}, {92, 106, 92, 107}, {84, 100, 84, 99},
      {115, 58, 115, 59}, {115, 106, 115, 107}, {120, 8, 120, 9},
      {120, 114, 120, 113}}) do
    local dx, dz, ox, oz = pos[1], pos[2], pos[3], pos[4]
    local ix, iz = dx - (ox - dx), dz - (oz - dz)
    local inside_key = voxel_key6(ix, iz)
    local closed = nm6(dx, 1, dz) == "agitator_nodes:door_lower"
      and nm6(dx, 2, dz) == "agitator_nodes:door_upper"
    local outside = nm6(ox, 1, oz) == "air" and nm6(ox, 2, oz) == "air"
      and reached_voxels6[voxel_key6(ox, oz)] == true
    local sealed = not free_voxels6[inside_key] or not reached_voxels6[inside_key]
    local ok = closed and outside and sealed
    if not ok and door_bad6 == "none" then
      door_bad6 = string.format(
        "%d,%d -> %d,%d nodes=%s/%s outside=%s inside=%s",
        dx, dz, ox, oz, nm6(dx, 1, dz), nm6(dx, 2, dz),
        tostring(outside), tostring(reached_voxels6[inside_key]))
    end
    doors6 = doors6 and ok
    door_count6 = door_count6 + 1
  end
  check("Level 6 Altstadt: 16 geschlossene Tueren mit Textur",
    doors6 and door_count6 == 16, door_bad6)

   interiors6, interior_bad6 = true, "none"
  for z = 0, 127 do
    for x = 0, 127 do
      local key = voxel_key6(x, z)
      if map_char6(x, z) == "H" and free_voxels6[key]
        and reached_voxels6[key] then
        interiors6 = false
        if interior_bad6 == "none" then
          interior_bad6 = string.format("%d,%d erreicht", x, z)
        end
      end
    end
  end
  check("Level 6 Altstadt: H-Innenraeume sind geschlossen",
    interiors6, interior_bad6)

   free_count6, reached_count6, sealed_count6 = 0, 0, 0
   outside_samples6 = {}
  for z = 0, 127 do
    for x = 0, 127 do
      local key = voxel_key6(x, z)
      if free_voxels6[key] then
        free_count6 = free_count6 + 1
        if reached_voxels6[key] then
          reached_count6 = reached_count6 + 1
        else
          sealed_count6 = sealed_count6 + 1
          if map_char6(x, z) ~= "H" and #outside_samples6 < 12 then
            outside_samples6[#outside_samples6 + 1] = string.format(
              "%d,%d:%s", x, z, map_char6(x, z))
          end
        end
      end
    end
  end
  check("Level 6 Altstadt: Aussenwege zusammenhaengend und Innenraeume zu",
    free_count6 == 13953 and reached_count6 == 5774
      and sealed_count6 == 8179 and #outside_samples6 == 0,
    string.format("free=%d reached=%d sealed=%d outside=%s",
      free_count6, reached_count6, sealed_count6,
      table.concat(outside_samples6, ",")))

   wander6 = agitator_npcs.wander
   home6 = civilians6[1]
   sealed6 = vector.new(origin6.x + 4, 1, origin6.z + 29)
  wander6.reset_navigation(6)
  check("Level 6 Passanten: Aussen- und Innenzellen werden unterschieden",
    home6 ~= nil and wander6.is_reachable_spot(home6, 6, home6)
      and free_voxels6[voxel_key6(4, 29)]
      and not reached_voxels6[voxel_key6(4, 29)]
      and not wander6.is_reachable_spot(sealed6, 6, home6),
    string.format("home=%s sealed_free=%s sealed_reached=%s",
      tostring(home6 ~= nil and wander6.is_reachable_spot(home6, 6, home6)),
      tostring(free_voxels6[voxel_key6(4, 29)]),
      tostring(reached_voxels6[voxel_key6(4, 29)])))
   saved_civilians6b = agitator_mapgen.civilian_spawns
   saved_random6b = math.random
   saved_objects6b = #objects_list
  agitator_mapgen.civilian_spawns = function() return {sealed6} end
  math.random = function(a, b)
    if a == -6 and b == 6 then return -6 end
    if a ~= nil and b == nil then return 1 end
    return 0.5
  end
   sealed_spawned6b = agitator_npcs.spawn_civilians(6, 1)
  agitator_mapgen.civilian_spawns = saved_civilians6b
  math.random = saved_random6b
  for i = #objects_list, saved_objects6b + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
