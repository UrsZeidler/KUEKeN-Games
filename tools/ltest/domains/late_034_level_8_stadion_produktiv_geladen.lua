-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_8_stadion_produktiv_geladen.

   mg = agitator_mapgen
   cfg8 = mg.LEVELS[8]
  check("Level 8 Stadion: produktiv geladen",
    #mg.LEVELS == 10 and cfg8 ~= nil and cfg8.time_limit == 600
      and cfg8.required_symbols == 10 and cfg8.cops == 15
      and cfg8.civilians == 50 and cfg8.symbol_abstand == 25
      and cfg8.players_min == 5 and cfg8.players_max == 12
      and cfg8.seed == 8 and cfg8.skin == "stadion"
      and cfg8.house_solid == nil and cfg8.map.w == 192 and cfg8.map.h == 192
      and mg.LEVELS[7].map.w == 192 and mg.LEVELS[7].skin == "plattenbau",
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg8 ~= nil)))

   origin8 = mg.level_origin(8)
   cops8, civilians8 = mg.cop_spawns(8), mg.civilian_spawns(8)
   routes8 = #cops8 == 15 and #civilians8 == 50
   min_spawn8, min_pair8, min_route8 = math.huge, math.huge, math.huge
   bad_routes8 = {}
  for index, pos in ipairs(cops8) do
    local x, z = pos.x - origin8.x, pos.z - origin8.z
    local dx, dz = (x - 95.5) / 88, (z - 95.5) / 70
    local outside = dx * dx + dz * dz > 1
    local spawn_distance = (x - 96) ^ 2 + (z - 12) ^ 2
    min_spawn8 = math.min(min_spawn8, spawn_distance)
    for other = index + 1, #cops8 do
      local other_pos = cops8[other]
      local pair_distance = (x - other_pos.x + origin8.x) ^ 2
        + (z - other_pos.z + origin8.z) ^ 2
      min_pair8 = math.min(min_pair8, pair_distance)
    end
    local route = mg.patrol_route(8, pos, index * 131 + 7)
    local unique8, length8 = {}, 0
    if route then
      for wp = 1, #route do
        local point = route[wp]
        unique8[string.format("%.0f,%.0f", point.x, point.z)] = true
        if wp > 1 then
          length8 = length8 + vector.distance(route[wp - 1], point)
        end
      end
    end
    local unique_count8 = 0
    for _ in pairs(unique8) do unique_count8 = unique_count8 + 1 end
    local valid8 = route ~= nil and #route >= 2
      and unique_count8 >= 2 and length8 > 0
    routes8 = routes8 and outside and valid8
    if not valid8 then bad_routes8[#bad_routes8 + 1] = index end
    min_route8 = math.min(min_route8, length8)
  end
  routes8 = routes8 and min_spawn8 > 2500 and min_pair8 > 400
  check("Level 8 Stadion: 15 Cops außen verteilt, 50 Passanten und positive Routen", routes8,
    string.format("cops=%d civilians=%d routes=%s min_spawn=%.1f min_pair=%.1f min_route=%.1f bad=%s",
      #cops8, #civilians8, tostring(routes8), math.sqrt(min_spawn8),
      math.sqrt(min_pair8), min_route8, table.concat(bad_routes8, ",")))

   saved_vm8 = vm_last
   spawn8 = nil
  mg.build_level(8, function(spawn) spawn8 = spawn end)
  nm8 = function(x, y, z)
    return minetest.get_node(vector.new(origin8.x + x, y, origin8.z + z)).name
  end
  map_char8 = function(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return "#" end
    return cfg8.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  ellipse8 = function(x, z, rx, rz)
    local dx, dz = (x - 95.5) / rx, (z - 95.5) / rz
    return dx * dx + dz * dz <= 1
  end
  tunnel_path8 = function(x, z)
    return ellipse8(x, z, 76, 58) and not ellipse8(x, z, 72, 54)
  end
   spawn_dx8 = (96 - 95.5) / 88
   spawn_dz8 = (12 - 95.5) / 70
   geometry8 = spawn8 ~= nil and vector.distance(spawn8,
    vector.new(origin8.x + 96, 1, origin8.z + 12)) < 0.01
    and spawn_dx8 * spawn_dx8 + spawn_dz8 * spawn_dz8 > 1
   step_heights8 = {
    ["1"] = 1, ["2"] = 2, ["3"] = 3, ["4"] = 4,
    ["5"] = 5, ["6"] = 6, ["7"] = 7, ["8"] = 8,
    ["9"] = 9, ["a"] = 10, ["b"] = 11, ["c"] = 12,
    ["Q"] = 12,
  }
   tunnel_heights8 = {
    ["d"] = 7, ["e"] = 8, ["f"] = 9,
    ["g"] = 10, ["i"] = 11, ["j"] = 12, ["q"] = 12,
  }
   step_cells8, grass_cells8, fence_cells8 = 0, 0, 0
   tunnel_cells8, covered_cells8, path_cells8 = 0, 0, 0
   guard_cells8, tunnel_lantern_count8 = 0, 0
   spray_count8, lantern_count8 = 0, 0
   civilian_count8, civilian_outside8, civilian_inside8 = 0, 0, 0
   civilian_path_count8 = 0
   geometry_bad8, forbidden8, tunnel_bad8 = "none", "none", "none"
   guard_bad8 = "none"
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char8(x, z)
      if tunnel_path8(x, z) then path_cells8 = path_cells8 + 1 end
      local height = step_heights8[c]
      if height then
        step_cells8 = step_cells8 + 1
        for y = 1, height do
          local expected = y == height and "agitator_nodes:concrete"
            or "agitator_nodes:plattenbau"
          if nm8(x, y, z) ~= expected and geometry_bad8 == "none" then
            geometry_bad8 = string.format("Stufe %s %d,%d y=%d %s",
              c, x, z, y, nm8(x, y, z))
          end
        end
        if c == "Q" then
          guard_cells8 = guard_cells8 + 1
          for y = height + 1, height + 2 do
            if nm8(x, y, z) ~= "agitator_nodes:fence" and guard_bad8 == "none" then
              guard_bad8 = string.format("Q %d,%d y=%d %s", x, z, y, nm8(x, y, z))
            end
          end
          if nm8(x, height + 3, z) ~= "air" and guard_bad8 == "none" then
            guard_bad8 = string.format("Q %d,%d oben %s", x, z, nm8(x, height + 3, z))
          end
        elseif nm8(x, height + 1, z) ~= "air" and geometry_bad8 == "none" then
          geometry_bad8 = string.format("Stufe %s %d,%d Decke", c, x, z)
        end
      elseif c == "U" then
        tunnel_cells8 = tunnel_cells8 + 1
        for y = 1, 5 do
          if nm8(x, y, z) ~= "air" and tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("U %d,%d y=%d %s", x, z, y, nm8(x, y, z))
          end
        end
        if nm8(x, 6, z) ~= "agitator_nodes:concrete"
          or nm8(x, 7, z) ~= "air" then
          if tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("U %d,%d Decke %s/%s",
              x, z, nm8(x, 6, z), nm8(x, 7, z))
          end
        end
      elseif tunnel_heights8[c] then
        local tunnel_height = tunnel_heights8[c]
        covered_cells8 = covered_cells8 + 1
        for y = 1, 5 do
          if nm8(x, y, z) ~= "air" and tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("%s %d,%d y=%d %s",
              c, x, z, y, nm8(x, y, z))
          end
        end
        if nm8(x, 6, z) ~= "agitator_nodes:concrete"
          and tunnel_bad8 == "none" then
          tunnel_bad8 = string.format("%s %d,%d Decke %s",
            c, x, z, nm8(x, 6, z))
        end
        for y = 7, tunnel_height do
          local expected = y == tunnel_height and "agitator_nodes:concrete"
            or "agitator_nodes:plattenbau"
          if nm8(x, y, z) ~= expected and tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("%s %d,%d y=%d %s",
              c, x, z, y, nm8(x, y, z))
          end
        end
        if c == "q" then
          guard_cells8 = guard_cells8 + 1
          for y = tunnel_height + 1, tunnel_height + 2 do
            if nm8(x, y, z) ~= "agitator_nodes:fence" and guard_bad8 == "none" then
              guard_bad8 = string.format("q %d,%d y=%d %s", x, z, y, nm8(x, y, z))
            end
          end
          if nm8(x, tunnel_height + 3, z) ~= "air" and guard_bad8 == "none" then
            guard_bad8 = string.format("q %d,%d oben %s",
              x, z, nm8(x, tunnel_height + 3, z))
          end
        elseif nm8(x, tunnel_height + 1, z) ~= "air"
          and tunnel_bad8 == "none" then
          tunnel_bad8 = string.format("%s %d,%d oben", c, x, z)
        end
      elseif c == "Z" then
        fence_cells8 = fence_cells8 + 1
        for y = 1, 12 do
          if nm8(x, y, z) ~= "agitator_nodes:fence"
            and geometry_bad8 == "none" then
            geometry_bad8 = string.format("Zaun %d,%d y=%d %s",
              x, z, y, nm8(x, y, z))
          end
        end
        if nm8(x, 13, z) ~= "air" and geometry_bad8 == "none" then
          geometry_bad8 = string.format("Zaun %d,%d Decke", x, z)
        end
      elseif c == "G" then
        grass_cells8 = grass_cells8 + 1
        local ground = nm8(x, 0, z)
        if ((ground ~= "agitator_nodes:grass" and ground ~= "agitator_nodes:curb")
          or nm8(x, 1, z) ~= "air" or nm8(x, 2, z) ~= "air")
          and geometry_bad8 == "none" then
          geometry_bad8 = string.format("G %d,%d %s/%s/%s",
            x, z, ground, nm8(x, 1, z), nm8(x, 2, z))
        end
      elseif c == "S" then
        spray_count8 = spray_count8 + 1
        local valid = nm8(x, 1, z) == "agitator_nodes:plattenbau"
          and nm8(x, 5, z) == "air"
        for y = 2, 4 do
          valid = valid and nm8(x, y, z) == "agitator_nodes:concrete"
        end
        if not valid and geometry_bad8 == "none" then
          geometry_bad8 = string.format("S %d,%d", x, z)
        end
      elseif c == "L" or c == "l" then
        lantern_count8 = lantern_count8 + 1
        local tunnel_lantern = c == "l"
        if tunnel_lantern then tunnel_lantern_count8 = tunnel_lantern_count8 + 1 end
        local wall_adjacent = not tunnel_lantern
        if tunnel_lantern then
          wall_adjacent = false
          for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
            local neighbor = map_char8(x + d[1], z + d[2])
            if step_heights8[neighbor] or tunnel_heights8[neighbor] then
              local def = registered_nodes[nm8(x + d[1], 4, z + d[2])]
              if def and def.walkable then wall_adjacent = true end
            end
          end
        end
        local valid = wall_adjacent
          and nm8(x, 4, z) == "agitator_nodes:lantern_on"
          and nm8(x, 5, z) == "air"
        if tunnel_lantern then
          for y = 1, 3 do
            valid = valid and nm8(x, y, z) == "air"
          end
          valid = valid and nm8(x, 6, z) == "agitator_nodes:concrete"
            and nm8(x, 7, z) == "air"
        else
          for y = 1, 3 do
            valid = valid and nm8(x, y, z) == "agitator_nodes:lantern_post"
          end
        end
        if not valid and tunnel_lantern and tunnel_bad8 == "none" then
          tunnel_bad8 = string.format("l %d,%d wand=%s",
            x, z, tostring(wall_adjacent))
        elseif not valid and not tunnel_lantern and geometry_bad8 == "none" then
          geometry_bad8 = string.format("L %d,%d", x, z)
        end
      elseif c == "N" or c == "n" then
        civilian_count8 = civilian_count8 + 1
        if ellipse8(x, z, 88, 70) then
          civilian_inside8 = civilian_inside8 + 1
        else
          civilian_outside8 = civilian_outside8 + 1
        end
        if c == "n" then civilian_path_count8 = civilian_path_count8 + 1 end
        local valid = nm8(x, 1, z) == "air" and nm8(x, 2, z) == "air"
        for y = 3, 5 do
          valid = valid and nm8(x, y, z) == "air"
        end
        if c == "n" then
          valid = valid and nm8(x, 6, z) == "agitator_nodes:concrete"
            and nm8(x, 7, z) == "air"
        end
        if not valid and geometry_bad8 == "none" then
          geometry_bad8 = string.format("%s %d,%d", c, x, z)
        end
      end
      for y = 1, 14 do
        local node = nm8(x, y, z)
        if (node:find("agitator_nodes:window", 1, true) == 1
          or node:find("agitator_nodes:door_", 1, true) == 1
          or node:find("agitator_nodes:billboard_", 1, true) == 1)
          and forbidden8 == "none" then
          forbidden8 = string.format("%d,%d y=%d %s", x, z, y, node)
        end
      end
    end
  end
  check("Level 8 Stadion: Stufen 1-6/7-12 aus Plattenbau/Beton ohne Fenster/Tueren",
    geometry8 and step_cells8 == 9384 and grass_cells8 == 7300
      and fence_cells8 == 624 and spray_count8 == 32 and lantern_count8 == 40
      and civilian_count8 == 50 and civilian_outside8 == 30
      and civilian_inside8 == 20 and civilian_path_count8 == 12
      and geometry_bad8 == "none" and forbidden8 == "none",
    string.format("spawn=%s Stufen=%d G=%d Z=%d S=%d L=%d N=%d/%d/%d/%d bad=%s verboten=%s",
      tostring(spawn8), step_cells8, grass_cells8, fence_cells8,
      spray_count8, lantern_count8, civilian_count8, civilian_outside8,
      civilian_inside8, civilian_path_count8, geometry_bad8, forbidden8))

  check("Level 8 Stadion: Aeusserer Rang mit 628 Gitter-Zellen gesichert",
    guard_cells8 == 628 and guard_bad8 == "none",
    string.format("guard=%d bad=%s", guard_cells8, guard_bad8))

  check("Level 8 Stadion: Tunnel begehbar, ueberdacht und mit 16 Laternen",
    path_cells8 == 1640 and tunnel_cells8 == 1612 and covered_cells8 == 200
      and tunnel_lantern_count8 == 16 and tunnel_bad8 == "none",
    string.format("path=%d U=%d zugaenge=%d L=%d bad=%s",
      path_cells8, tunnel_cells8, covered_cells8,
      tunnel_lantern_count8, tunnel_bad8))

   fence_def8 = registered_nodes["agitator_nodes:fence"]
   fence_box8 = fence_def8 and fence_def8.collision_box
   fence_fixed8 = fence_box8 and fence_box8.fixed and fence_box8.fixed[1]
   fence_texture8 = io.open(minetest.get_modpath("agitator_nodes")
    .. "/textures/agitator_fence.png", "rb")
  if fence_texture8 then fence_texture8:close() end
  check("Level 8 Stadion: Zaun ist voll kollisionsaktiv und nicht kletterbar",
    fence_def8 ~= nil and fence_def8.walkable == true
      and fence_def8.climbable == false and fence_def8.drawtype == "glasslike"
      and fence_box8 ~= nil and fence_box8.type == "fixed"
      and fence_fixed8 ~= nil and fence_fixed8[1] == -0.5
      and fence_fixed8[2] == -0.5 and fence_fixed8[3] == -0.5
      and fence_fixed8[4] == 0.5 and fence_fixed8[5] == 0.5
      and fence_fixed8[6] == 0.5 and fence_texture8 ~= nil,
    tostring(fence_def8 ~= nil))

   origins_ok8 = origin8.x == 2100
  for index, cfg in ipairs(mg.LEVELS) do
    local current_origin = mg.level_origin(index)
    local next_origin = mg.level_origin(index + 1)
    origins_ok8 = origins_ok8
      and current_origin.x + cfg.map.w <= next_origin.x
  end
  check("Level 8 Stadion: Origins ohne Ueberlappung", origins_ok8,
    string.format("origin8=%d", origin8.x))

  voxel_key8 = function(x, z) return z * 192 + x end
  free_cell8 = function(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return false end
    return nm8(x, 0, z) ~= "air" and nm8(x, 1, z) == "air"
      and nm8(x, 2, z) == "air"
  end
   free_voxels8 = {}
