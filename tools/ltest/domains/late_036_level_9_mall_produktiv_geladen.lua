-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_9_mall_produktiv_geladen.

   mg = agitator_mapgen
   cfg9 = mg.LEVELS[9]
   origin9 = mg.level_origin(9)
  check("Level 9 Mall: produktiv geladen",
    #mg.LEVELS == 10 and cfg9 ~= nil and cfg9.time_limit == 480
      and cfg9.required_symbols == 8 and cfg9.cops == 10
      and cfg9.civilians == 60 and cfg9.symbol_abstand == 25
      and cfg9.players_min == 4 and cfg9.players_max == 10
      and cfg9.seed == 9 and cfg9.skin == "mall"
      and cfg9.map.w == 192 and cfg9.map.h == 192
      and mg.LEVELS[8].skin == "stadion" and origin9.x == 2400
      and mg.level_origin(8).x + 192 < origin9.x,
    string.format("levels=%d cfg=%s origin=%s",
      #mg.LEVELS, tostring(cfg9 ~= nil), tostring(origin9.x)))

  map_char9 = function(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return "#" end
    return cfg9.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  mall_road9 = function(c)
    return c == "-" or c == "C" or c == "N" or c == "u"
  end
  mall_walk9 = function(c)
    return mall_road9(c) or c == "P"
  end

   cops9, civilians9 = mg.cop_spawns(9), mg.civilian_spawns(9)
   routes9 = #cops9 == 10 and #civilians9 == 60
   right_cops9 = 0
   min_spawn9, min_pair9, min_route9 = math.huge, math.huge, math.huge
   bad_routes9 = {}
  for index, pos in ipairs(cops9) do
    local x, z = pos.x - origin9.x, pos.z - origin9.z
    if x > 101 then right_cops9 = right_cops9 + 1 end
    local spawn_distance = (x - 75) ^ 2 + (z - 1) ^ 2
    min_spawn9 = math.min(min_spawn9, spawn_distance)
    for other = index + 1, #cops9 do
      local other_pos = cops9[other]
      local pair_distance = (pos.x - other_pos.x) ^ 2
        + (pos.z - other_pos.z) ^ 2
      min_pair9 = math.min(min_pair9, pair_distance)
    end
    local route = mg.patrol_route(9, pos, index * 131 + 7)
    local unique9, length9 = {}, 0
    local route_cells9 = true
    if route then
      for wp = 1, #route do
        local point = route[wp]
        unique9[string.format("%.0f,%.0f", point.x, point.z)] = true
        local rx = math.floor(point.x - origin9.x)
        local rz = math.floor(point.z - origin9.z)
        if not mall_road9(map_char9(rx, rz)) then route_cells9 = false end
        if wp > 1 then
          length9 = length9 + vector.distance(route[wp - 1], point)
        end
      end
    end
    local unique_count9 = 0
    for _ in pairs(unique9) do unique_count9 = unique_count9 + 1 end
    local valid9 = route ~= nil and #route >= 2 and route_cells9
      and unique_count9 >= 2 and length9 > 0
    routes9 = routes9 and valid9
    if not valid9 then bad_routes9[#bad_routes9 + 1] = index end
    min_route9 = math.min(min_route9, length9)
  end
  routes9 = routes9 and right_cops9 > 0 and min_spawn9 > 625 and min_pair9 > 225
  check("Level 9 Mall: 10 Cops, 60 Passanten und Routen auf beiden Wasserseiten", routes9,
    string.format("cops=%d civilians=%d right=%d routes=%s min_spawn=%.1f min_pair=%.1f min_route=%.1f bad=%s",
      #cops9, #civilians9, right_cops9, tostring(routes9), math.sqrt(min_spawn9),
      math.sqrt(min_pair9), min_route9, table.concat(bad_routes9, ",")))

   counts9 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      counts9[c] = (counts9[c] or 0) + 1
    end
  end
   counts_ok9 = counts9["#"] == 764 and counts9["-"] == 13069
    and counts9.A == 1750 and counts9.E == 350 and counts9.G == 72
    and counts9.B == 30 and counts9.C == 10 and counts9.M == 18152
    and counts9.N == 60 and counts9.O == 1644 and counts9.P == 1
    and counts9.S == 32 and counts9.V == 548 and counts9.W == 274
    and counts9.u == 108
   shop_rows9 = { { 1, 59 }, { 132, 190 } }
   shop_segments9 = {
    { 1, 14 }, { 15, 29 }, { 35, 53 }, { 54, 71 }, { 72, 89 },
    { 95, 113 }, { 114, 132 }, { 133, 149 }, { 155, 172 }, { 173, 190 },
  }
   shops_ok9 = true
  for _, row in ipairs(shop_rows9) do
    for _, segment in ipairs(shop_segments9) do
      for z = segment[1], segment[2] do
        for x = row[1], row[2] do
          local c = map_char9(x, z)
          if c ~= "M" and c ~= "W" and c ~= "V" and c ~= "O" and c ~= "S" then
            shops_ok9 = false
          end
        end
      end
    end
  end
   bridge_walk9 = counts9.u or 0
   bridges9 = bridge_walk9 + (counts9.G or 0)
   fences9 = (counts9.E or 0) + (counts9.G or 0)
  check("Level 9 Mall: 20 Shops, 822 Glasfronten, 32 S, 422 Zaun- und 180 Brueckenzellen",
    counts_ok9 and shops_ok9 and #shop_rows9 * #shop_segments9 == 20
      and counts9.W + counts9.V == 822 and counts9.O == 1644
      and counts9.S == 32 and counts9.A + counts9.E == 2100
      and bridge_walk9 == 108 and bridges9 == 180 and fences9 == 422,
    string.format("counts=%s shops=%s glass=%d products=%d water=%d walk=%d bridges=%d fences=%d",
      tostring(counts_ok9), tostring(shops_ok9),
      (counts9.W or 0) + (counts9.V or 0), counts9.O or 0,
      (counts9.A or 0) + (counts9.E or 0), bridge_walk9, bridges9, fences9))

   saved_vm9 = vm_last
   spawn9 = nil
  mg.build_level(9, function(spawn) spawn9 = spawn end)
  nm9 = function(x, y, z)
    return minetest.get_node(vector.new(origin9.x + x, y, origin9.z + z)).name
  end
   sign_defs9 = dofile("mods/agitator_nodes/mall_schilder.lua")
   display_defs9 = dofile("mods/agitator_nodes/mall_auslagen.lua")
   sign_at9 = {}
   sign_base_count9 = 0
  for _, sign in ipairs(sign_defs9) do
    for tile = 0, sign.tiles - 1 do
      local column = tile % sign.width
      local row = math.floor(tile / sign.width)
      local z = sign.z0 + column
      if sign.side == "xn" then
        z = sign.z0 + sign.width - 1 - column
      end
      local y = (sign.y0 or 6) - row
      sign_at9[sign.x .. "," .. y .. "," .. z] = sign.name .. "_" .. tile .. "_base"
      sign_base_count9 = sign_base_count9 + 1
    end
  end
  mall_wall9 = function(x, y, z)
    return sign_at9[x .. "," .. y .. "," .. z] or "agitator_nodes:mall_wall"
  end
   geometry9 = spawn9 ~= nil and vector.distance(spawn9,
    vector.new(origin9.x + 75, 1, origin9.z + 1)) < 0.01
   geometry_bad9 = "none"
  geometry_expect9 = function(ok, detail)
    if not ok and geometry_bad9 == "none" then geometry_bad9 = detail end
    geometry9 = geometry9 and ok
  end
  mall_light_name9 = function(x, z, c)
    if (c == "-" or c == "P" or c == "C" or c == "N" or c == "u")
        and x % 2 == 0 and z % 2 == 0 then
      local flicker = (math.floor(x / 2) * 3 + math.floor(z / 2) * 5) % 8 == 1
      return flicker and "agitator_nodes:mall_light_flicker" or "agitator_nodes:mall_light"
    end
    return "air"
  end
  mall_product_name9 = function(x, y, z)
    local index = (x * 7 + z * 11 + y * 3) % 6
    if index == 0 then return "agitator_nodes:mall_product" end
    return display_defs9.products[index].name
  end
   poster_at9 = {
    ["58,43"] = "agitator_nodes:mall_poster_rabe_xp",
    ["58,103"] = "agitator_nodes:mall_poster_baeckerei_xp",
    ["133,43"] = "agitator_nodes:mall_poster_lampen_xn",
    ["133,163"] = "agitator_nodes:mall_poster_lotterie_xn",
  }
  mall_display_name9 = function(x, y, z)
    local poster = poster_at9[x .. "," .. z]
    if poster and y == 2 then return poster end
    return mall_product_name9(x, y, z)
  end
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      if c == "M" then
        for y = 1, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z),
            string.format("M %d,%d y=%d %s", x, z, y, nm9(x, y, z)))
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "M-Decke")
      elseif c == "W" or c == "V" then
        local expected = c == "V" and "agitator_nodes:mall_glass_lit"
          or "agitator_nodes:mall_glass"
        geometry_expect9(nm9(x, 1, z) == "agitator_nodes:mall_wall", "Glas-Sockel")
        for y = 2, 4 do
          geometry_expect9(nm9(x, y, z) == expected,
            string.format("Glas %d,%d y=%d %s", x, z, y, nm9(x, y, z)))
        end
        for y = 5, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z), "Glas-Sturz")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Glas-Decke")
      elseif c == "O" then
        for y = 1, 4 do
          geometry_expect9(nm9(x, y, z) == mall_display_name9(x, y, z), "Auslage")
        end
        for y = 5, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z), "Produkt-Sturz")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Produkt-Decke")
      elseif c == "S" then
        for y = 1, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z), "Spruehwand")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Spruehwand-Decke")
      elseif c == "B" then
        geometry_expect9(nm9(x, 1, z) == "agitator_nodes:mall_bench", "Bank")
        for y = 2, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Bank-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Bank-Decke")
      elseif c == "A" then
        geometry_expect9(nm9(x, -1, z) == "agitator_nodes:mall_water", "Wasser-Tiefe")
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_water", "Wasser-Oberflaeche")
        for y = 1, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Wasser-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Wasser-Decke")
      elseif c == "E" then
        geometry_expect9(nm9(x, -1, z) == "agitator_nodes:mall_water", "Zaun-Wasser-Tiefe")
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_water", "Zaun-Wasser-Oberflaeche")
        for y = 1, 2 do
          geometry_expect9(nm9(x, y, z) == "agitator_nodes:fence", "Wasser-Zaun")
        end
        for y = 3, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Wasser-Zaun-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Wasser-Zaun-Decke")
      elseif c == "G" then
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_bridge", "Gelaender-Boden")
        for y = 1, 2 do
          geometry_expect9(nm9(x, y, z) == "agitator_nodes:fence", "Bruecken-Gelaender")
        end
        for y = 3, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Gelaender-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Gelaender-Decke")
      elseif c == "u" then
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_bridge", "Bruecken-Boden")
        for y = 1, 9 do
          geometry_expect9(nm9(x, y, z) == "air", "Bruecken-Luft")
        end
        geometry_expect9(nm9(x, 10, z) == mall_light_name9(x, z, c), "Bruecken-Licht")
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Bruecken-Decke")
      elseif c == "-" or c == "P" or c == "C" or c == "N" then
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_floor", "Gang-Boden")
        for y = 1, 9 do
          geometry_expect9(nm9(x, y, z) == "air", "Gang-Luft")
        end
        geometry_expect9(nm9(x, 10, z) == mall_light_name9(x, z, c), "Gang-Licht")
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Gang-Decke")
      end
      if c == "W" or c == "V" or c == "S" then
        local aisle9, product9 = false, false
        for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
          local nc = map_char9(x + d[1], z + d[2])
          if mall_walk9(nc) then aisle9 = true end
          if nc == "O" then product9 = true end
        end
        geometry_expect9(aisle9, string.format("Front-Zugang %d,%d", x, z))
        if c ~= "S" then
          geometry_expect9(product9, string.format("Produkt hinter %d,%d", x, z))
        end
      end
    end
  end
  check("Level 9 Mall: Shops, Wasser, Bruecken, Zaune und Lights zellgenau",
    geometry9, geometry_bad9)
