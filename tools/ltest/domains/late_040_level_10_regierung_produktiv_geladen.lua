-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_10_regierung_produktiv_geladen.

   mg = agitator_mapgen
   cfg10 = mg.LEVELS[10]
   origin10 = mg.level_origin(10)
  check("Level 10 Regierung: produktiv geladen",
    #mg.LEVELS == 10 and cfg10 ~= nil and cfg10.time_limit == 720
      and cfg10.required_symbols == 12 and cfg10.cops == 30
      and cfg10.civilians == 40 and cfg10.symbol_abstand == 25
      and cfg10.players_min == 5 and cfg10.players_max == 12
      and cfg10.seed == 10 and cfg10.tageszeit == 0.75
      and cfg10.police_speed == 3.4 and cfg10.skin == "regierung"
      and cfg10.house_floors == 3 and cfg10.house_doors == "closed"
      and cfg10.map.w == 256 and cfg10.map.h == 256
      and origin10.x == 2700 and mg.level_origin(9).x == 2400,
    string.format("levels=%d cfg=%s origin=%s",
      #mg.LEVELS, tostring(cfg10 ~= nil), tostring(origin10.x)))

   spacing10 = true
  for index = 2, #mg.LEVELS do
    local previous = mg.LEVELS[index - 1]
    local previous_origin = mg.level_origin(index - 1)
    local current_origin = mg.level_origin(index)
    if previous_origin.x + previous.map.w > current_origin.x then
      spacing10 = false
    end
  end
  check("Level 10 Regierung: saemtliche Level-Origins ueberlappen nicht",
    spacing10 and mg.level_origin(9).x + 192 <= origin10.x
      and origin10.x + 256 <= 3000,
    string.format("L9ende=%d L10origin=%d L10ende=%d",
      mg.level_origin(9).x + 192, origin10.x, origin10.x + 256))

  map_char10 = function(x, z)
    if x < 0 or x >= 256 or z < 0 or z >= 256 then return "#" end
    return cfg10.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  open10 = function(c)
    return c == "-" or c == "," or c == "." or c == "P"
      or c == "C" or c == "N"
  end
  road10 = function(c)
    return c == "-" or c == "," or c == "C" or c == "N"
  end

   counts10 = {}
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      counts10[c] = (counts10[c] or 0) + 1
    end
  end
   expected_counts10 = {
    ["#"] = 1020, [","] = 26085, ["-"] = 20246, A = 8, B = 184,
    C = 30, G = 6231, H = 8820, I = 64, K = 1950, N = 40,
    P = 1, S = 24, T = 8, W = 613, Z = 212,
  }
   counts_ok10 = true
   counts_bad10 = "none"
  for c, expected in pairs(expected_counts10) do
    if counts10[c] ~= expected then
      counts_ok10 = false
      counts_bad10 = string.format("%s=%s erwartet=%d",
        c, tostring(counts10[c]), expected)
      break
    end
  end
  check("Level 10 Regierung: 256er-Raster mit elf Rasenbereichen, acht Baeumen und Brunnenring",
    counts_ok10 and counts10.G == 6231 and counts10.T == 8 and counts10.K == 1950
      and counts10.H == 8820 and counts10.I == 64 and counts10.A == 8,
    counts_bad10)

   central_path10 = true
  for x = 120, 132 do
    for z = 144, 232 do
      if not open10(map_char10(x, z)) then central_path10 = false end
    end
  end
  check("Level 10 Regierung: Mittlerer Laengsweg und restliche Wegedurchgaenge frei",
    central_path10 and map_char10(40, 105) == "-"
      and map_char10(208, 105) == "-" and map_char10(124, 129) == "-"
      and map_char10(125, 233) ~= "A" and map_char10(126, 233) ~= "A",
    "zentraler Korridor oder Wegeschneide blockiert")

   cops10, civilians10 = mg.cop_spawns(10), mg.civilian_spawns(10)
   routes10 = #cops10 == 30 and #civilians10 == 40
   min_spawn10, min_pair10, min_route10 = math.huge, math.huge, math.huge
   bad_routes10 = {}
  for index, pos in ipairs(cops10) do
    local x, z = pos.x - origin10.x, pos.z - origin10.z
    min_spawn10 = math.min(min_spawn10, (x - 128) ^ 2 + (z - 244) ^ 2)
    for other = index + 1, #cops10 do
      local other_pos = cops10[other]
      min_pair10 = math.min(min_pair10,
        (pos.x - other_pos.x) ^ 2 + (pos.z - other_pos.z) ^ 2)
    end
    local route = mg.patrol_route(10, pos, index * 131 + 7)
    local unique10, length10, route_cells10 = {}, 0, true
    if route then
      for wp = 1, #route do
        local point = route[wp]
        unique10[string.format("%.0f,%.0f", point.x, point.z)] = true
        local rx = math.floor(point.x - origin10.x)
        local rz = math.floor(point.z - origin10.z)
        if not road10(map_char10(rx, rz)) then route_cells10 = false end
        if wp > 1 then
          length10 = length10 + vector.distance(route[wp - 1], point)
        end
      end
    end
    local unique_count10 = 0
    for _ in pairs(unique10) do unique_count10 = unique_count10 + 1 end
    local valid10 = route ~= nil and #route >= 2 and route_cells10
      and unique_count10 >= 2 and length10 > 0
    routes10 = routes10 and valid10
    if not valid10 then bad_routes10[#bad_routes10 + 1] = index end
    min_route10 = math.min(min_route10, length10)
  end
  routes10 = routes10 and min_spawn10 > 1600 and min_pair10 > 400
  check("Level 10 Regierung: 30 verteilte Cops, 40 Passanten und positive Routen",
    routes10,
    string.format("cops=%d civilians=%d routes=%s min_spawn=%.1f min_pair=%.1f min_route=%.1f bad=%s",
      #cops10, #civilians10, tostring(routes10), math.sqrt(min_spawn10),
      math.sqrt(min_pair10), min_route10, table.concat(bad_routes10, ",")))

   saved_vm10 = vm_last
   spawn10 = nil
  mg.build_level(10, function(spawn) spawn10 = spawn end)
  nm10 = function(x, y, z)
    return minetest.get_node(vector.new(origin10.x + x, y, origin10.z + z)).name
  end
   geometry10 = spawn10 ~= nil and vm_last.emax.y == 32
    and vector.distance(spawn10, vector.new(origin10.x + 128, 1, origin10.z + 244)) < 0.01
   geometry_bad10 = "none"
  geometry_expect10 = function(ok, detail)
    if not ok and geometry_bad10 == "none" then geometry_bad10 = detail end
    geometry10 = geometry10 and ok
  end
   pal10 = mg.skin_palette("regierung")
  expected_ground10 = function(x, z)
    local c = map_char10(x, z)
    if c == "P" or c == "C" or c == "N" or c == "n" then
      local counts, order = {}, {}
      for dz = -1, 1 do
        for dx = -1, 1 do
          if dx ~= 0 or dz ~= 0 then
            local g = pal10.ground[map_char10(x + dx, z + dz)]
            if g then
              counts[g] = (counts[g] or 0) + 1
              if counts[g] == 1 then order[#order + 1] = g end
            end
          end
        end
      end
      local best, bn = nil, 0
      for _, g in ipairs(order) do
        if counts[g] > bn then best, bn = g, counts[g] end
      end
      return "agitator_nodes:" .. (best or pal10.ground_default)
    end
    return "agitator_nodes:" .. (pal10.ground[c] or pal10.ground_default)
  end
  h_shell10 = function(x, z)
    if map_char10(x, z) ~= "H" then return false end
    return map_char10(x - 1, z) ~= "H" or map_char10(x + 1, z) ~= "H"
      or map_char10(x, z - 1) ~= "H" or map_char10(x, z + 1) ~= "H"
  end
  k_material10 = function(x, z, y)
    local shell = map_char10(x - 1, z) ~= "K" or map_char10(x + 1, z) ~= "K"
      or map_char10(x, z - 1) ~= "K" or map_char10(x, z + 1) ~= "K"
    if not shell then return "air" end
    if y == 1 or y == 24 then return "agitator_nodes:government_stone" end
    if y % 4 == 0 and (x + z + y) % 5 ~= 0 then
      return ((x + z + y) % 7 == 0)
        and "agitator_nodes:government_window_lit"
        or "agitator_nodes:government_window"
    end
    return "agitator_nodes:government_wall"
  end
   h_regions10 = {
    { 62, 8, 103, 46 }, { 154, 8, 191, 46 },
    { 8, 42, 37, 84 }, { 218, 42, 247, 84 },
    { 8, 125, 22, 228 }, { 233, 125, 247, 228 },
  }
   h_door_list10 = {
    { 82, 46, 0, 1 }, { 82, 8, 0, -1 }, { 62, 27, -1, 0 },
    { 172, 46, 0, 1 }, { 172, 8, 0, -1 }, { 191, 27, 1, 0 },
    { 22, 84, 0, 1 }, { 22, 42, 0, -1 }, { 8, 63, -1, 0 }, { 37, 63, 1, 0 },
    { 232, 84, 0, 1 }, { 232, 42, 0, -1 }, { 218, 63, -1, 0 }, { 247, 63, 1, 0 },
    { 15, 228, 0, 1 }, { 15, 125, 0, -1 }, { 8, 176, -1, 0 }, { 22, 176, 1, 0 },
    { 240, 228, 0, 1 }, { 240, 125, 0, -1 }, { 233, 176, -1, 0 }, { 247, 176, 1, 0 },
  }
   h_door_at10 = {}
  for _, door in ipairs(h_door_list10) do
    h_door_at10[door[1] .. "," .. door[2]] = true
  end
  h_material10 = function(x, z, y)
    for _, region in ipairs(h_regions10) do
      if x >= region[1] and x <= region[3]
          and z >= region[2] and z <= region[4] then
        local along = (z == region[2] or z == region[4]) and x or z
        if y == 1 or y == 12 then return "agitator_nodes:government_stone" end
        if along % 3 == 1 and y >= 3 and y < 12 and y % 4 == 3 then
          return ((along + y) % 7 == 0)
            and "agitator_nodes:government_window_lit"
            or "agitator_nodes:government_window"
        end
        return "agitator_nodes:government_wall"
      end
    end
    return "air"
  end
   lamp_count10, door_pairs10 = 0, 0
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      if nm10(x, 4, z) == "agitator_nodes:lantern_on" then
        lamp_count10 = lamp_count10 + 1
      end
      if c == "#" then
        for y = 1, 6 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:perimeter",
            string.format("Perimeter %d,%d y=%d", x, z, y))
        end
      elseif c == "K" then
        local facade = z == 46 and x >= 120 and x <= 137
        if not facade then
          for y = 1, 24 do
            local expected = k_material10(x, z, y)
            geometry_expect10(nm10(x, y, z) == expected,
              string.format("K-Huelle %d,%d y=%d %s", x, z, y, expected))
          end
        end
        geometry_expect10(nm10(x, 25, z) == "agitator_nodes:government_roof", "K-Dach")
        geometry_expect10(nm10(x, 26, z) == "air", "K-Luft")
      elseif c == "H" then
        local boundary = h_shell10(x, z)
        if boundary then
          for y = 1, 12 do
            local expected = h_material10(x, z, y)
            if h_door_at10[x .. "," .. z] and y == 1 then
              expected = "agitator_nodes:government_door_lower"
            elseif h_door_at10[x .. "," .. z] and y == 2 then
              expected = "agitator_nodes:government_door_upper"
            end
            geometry_expect10(nm10(x, y, z) == expected,
              string.format("H-Wand %d,%d y=%d %s", x, z, y, expected))
          end
        end
        if nm10(x, 1, z) == "agitator_nodes:government_door_lower"
            and nm10(x, 2, z) == "agitator_nodes:government_door_upper" then
          door_pairs10 = door_pairs10 + 1
        end
        geometry_expect10(nm10(x, 13, z) == "agitator_nodes:government_roof", "H-Dach")
        local second_ring = not boundary and (h_shell10(x - 1, z)
          or h_shell10(x + 1, z) or h_shell10(x, z - 1) or h_shell10(x, z + 1))
        if second_ring then
          geometry_expect10(nm10(x, 14, z) == "agitator_nodes:government_roof", "H-Dachrand")
        end
      elseif c == "I" then
        for y = 1, 16 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:government_column",
            string.format("Saeule %d,%d y=%d", x, z, y))
        end
        geometry_expect10(nm10(x, 17, z) == "agitator_nodes:government_stone", "Saeulenkappe")
        geometry_expect10(nm10(x, 18, z) == "air", "Saeulenluft")
      elseif c == "W" then
        geometry_expect10(nm10(x, -1, z) == "agitator_nodes:government_stone", "Wassergrund")
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_water", "Wasser")
        geometry_expect10(nm10(x, 1, z) == "air", "Wasserluft")
      elseif c == "B" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_stone", "Brunnenrandboden")
        geometry_expect10(nm10(x, 1, z) == "agitator_nodes:government_stone", "Brunnenrand")
        geometry_expect10(nm10(x, 2, z) == "air", "Brunnenrandluft")
      elseif c == "Z" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_stone", "Zaunboden")
        for y = 1, 2 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:fence", "Brunnenzaun")
        end
        geometry_expect10(nm10(x, 3, z) == "air", "Zaunluft")
      elseif c == "A" then
        local column = map_char10(x + 1, z) == "A" and 1 or 0
        geometry_expect10(nm10(x, 1, z) == "agitator_nodes:government_warning_"
          .. (2 + column), "Warnschild unten")
        geometry_expect10(nm10(x, 2, z) == "agitator_nodes:government_warning_"
          .. column, "Warnschild oben")
        geometry_expect10(nm10(x, 3, z) == "air", "Warnschildluft")
      elseif c == "T" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_lawn", "Baumrasen")
        for y = 1, 10 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:tree_trunk",
            string.format("Grossbaumstamm %d,%d y=%d", x, z, y))
        end
        for y = 7, 13 do
          local rad = (y == 7 or y == 13) and 2 or 3
          for dx = -rad, rad do
            for dz = -rad, rad do
              if dx * dx + dz * dz <= rad * rad + 2 then
                local expected = (dx == 0 and dz == 0 and y <= 10)
                  and "agitator_nodes:tree_trunk" or "agitator_nodes:tree_leaves"
                geometry_expect10(nm10(x + dx, y, z + dz) == expected,
                  string.format("Grossbaumkrone %d,%d y=%d dx=%d dz=%d", x, z, y, dx, dz))
              end
            end
          end
        end
        geometry_expect10(nm10(x, 14, z) == "air", "Grossbaumluft")
      elseif c == "G" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_lawn", "Geschuetzter Rasen")
        geometry_expect10(nm10(x, 1, z) == "air", "Rasenluft")
      elseif c == "S" then
        geometry_expect10(nm10(x, 1, z) == "agitator_nodes:government_stone", "S-Sockel")
        for y = 2, 4 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:government_wall", "S-Wand")
        end
        geometry_expect10(nm10(x, 5, z) == "air", "S-Luft")
      elseif c == "-" or c == "P" or c == "C" or c == "N" then
        geometry_expect10(nm10(x, 0, z) == expected_ground10(x, z), "Boden " .. c)
        geometry_expect10(nm10(x, 1, z) == "air" and nm10(x, 2, z) == "air", "Strassenluft")
      elseif c == "," then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:cobble", "Platz")
        geometry_expect10(nm10(x, 1, z) == "air" and nm10(x, 2, z) == "air", "Platzluft")
      end
    end
  end

  spawn_ground_ok10, spawn_ground_bad10 = true, "none"
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      if c == "P" or c == "C" or c == "N" or c == "n" then
        local ok = nm10(x, 0, z) == expected_ground10(x, z)
        if not ok and spawn_ground_bad10 == "none" then
          spawn_ground_bad10 = string.format("%d,%d -> %s", x, z, nm10(x, 0, z))
        end
        spawn_ground_ok10 = spawn_ground_ok10 and ok
      end
    end
  end
  check("Issue #170: Spawn-Boden (P/C/N/n) stammt aus den Nachbarzellen",
    spawn_ground_ok10, spawn_ground_bad10)
