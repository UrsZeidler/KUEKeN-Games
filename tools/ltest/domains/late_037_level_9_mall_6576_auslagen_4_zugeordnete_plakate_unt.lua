-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_9_mall_produktiv_geladen.
  do
    local product_expected9 = {
      ["agitator_nodes:mall_product"] = 1104,
      ["agitator_nodes:mall_product_kleidung"] = 1088,
      ["agitator_nodes:mall_product_spielzeug"] = 1094,
      ["agitator_nodes:mall_product_flaschen"] = 1104,
      ["agitator_nodes:mall_product_schuhe"] = 1088,
      ["agitator_nodes:mall_product_huete"] = 1094,
    }
    local poster_expected9 = {
      baeckerei = 1, rabe = 1, drogerie = 0, lampen = 1, lotterie = 1,
    }
    local side_expected9 = { xp = 2, xn = 2, zp = 0, zn = 0 }
    local product_counts9, poster_counts9, side_counts9 = {}, {}, {}
    local display_total9, poster_total9 = 0, 0
    local displays_ok9 = true
    local display_bad9 = "none"
    local function display_expect9(ok, detail)
      if not ok then
        displays_ok9 = false
        if display_bad9 == "none" then display_bad9 = detail end
      end
    end
    for z = 0, 191 do
      for x = 0, 191 do
        if map_char9(x, z) == "O" then
          for y = 1, 4 do
            local name = nm9(x, y, z)
            display_total9 = display_total9 + 1
            local key, side = name:match("^agitator_nodes:mall_poster_([a-z]+)_([a-z][a-z])$")
            if key then
              poster_total9 = poster_total9 + 1
              poster_counts9[key] = (poster_counts9[key] or 0) + 1
              side_counts9[side] = (side_counts9[side] or 0) + 1
              display_expect9(y == 2,
                string.format("Plakat-Hoehe x=%d z=%d y=%d %s", x, z, y, name))
            else
              product_counts9[name] = (product_counts9[name] or 0) + 1
            end
          end
        end
      end
    end
    display_expect9(display_total9 == 6576 and poster_total9 == 4,
      string.format("total=%d posters=%d", display_total9, poster_total9))
    for name, expected in pairs(product_expected9) do
      display_expect9(product_counts9[name] == expected,
        string.format("%s=%s expected=%d", name, tostring(product_counts9[name]), expected))
    end
    for key, expected in pairs(poster_expected9) do
      display_expect9((poster_counts9[key] or 0) == expected,
        string.format("poster %s=%s expected=%d", key, tostring(poster_counts9[key]), expected))
    end
    for side, expected in pairs(side_expected9) do
      display_expect9((side_counts9[side] or 0) == expected,
        string.format("side %s=%s expected=%d", side, tostring(side_counts9[side]), expected))
    end
    local poster_faces9 = { xp = 3, xn = 4, zp = 5, zn = 6 }
    for _, product in ipairs(display_defs9.products) do
      local def = registered_nodes[product.name]
      display_expect9(def ~= nil and def.tiles[1] == product.texture
        and def.walkable == true and def.groups ~= nil
        and def.groups.unbreakable == 1 and not def.groups.shop_window,
        "Produkt-Node " .. product.key)
    end
    for _, poster in ipairs(display_defs9.posters) do
      for side, face in pairs(poster_faces9) do
        local name = poster.name .. "_" .. side
        local def = registered_nodes[name]
        display_expect9(def ~= nil and def.light_source == 6
          and def.paramtype == "light" and def.walkable == true
          and def.groups ~= nil and def.groups.unbreakable == 1
          and not def.groups.shop_window, "Plakat-Node " .. name)
        if def then
          for index = 1, 6 do
            local expected = index == face and poster.texture or "agitator_mall_product.png"
            display_expect9(def.tiles[index] == expected,
              string.format("Plakat-Tile %s %d", name, index))
          end
        end
      end
    end
    check("Level 9 Mall: 6576 Auslagen, 4 zugeordnete Plakate unten auf y=2, L04 ohne Plakat und sechs Produktsorten",
      displays_ok9, display_bad9)
  end

  do
    local signs_ok9 = #sign_defs9 == 21 and sign_base_count9 == 492
    local sign_bad9 = "none"
    for _, sign in ipairs(sign_defs9) do
      for tile = 0, sign.tiles - 1 do
        local column = tile % sign.width
        local row = math.floor(tile / sign.width)
        local z = sign.z0 + column
        if sign.side == "xn" then
          z = sign.z0 + sign.width - 1 - column
        end
        local y = (sign.y0 or 6) - row
        local expected = sign.name .. "_" .. tile .. "_base"
        local actual = nm9(sign.x, y, z)
        if actual ~= expected and sign_bad9 == "none" then
          sign_bad9 = string.format("%s %d,%d,%d expected=%s actual=%s",
            sign.id, sign.x, y, z, expected, actual)
        end
        signs_ok9 = signs_ok9 and actual == expected
      end
    end
    check("Level 9 Mall: 21 Leuchtreklamen mit 492 korrekt orientierten Basis-Nodes",
      signs_ok9, string.format("count=%d bad=%s", sign_base_count9, sign_bad9))
  end

  do
    local left01, right01 = sign_defs9[1], sign_defs9[11]
    local uv_ok9 = left01 ~= nil and right01 ~= nil
      and nm9(left01.x, 6, left01.z0) == left01.name .. "_0_base"
      and nm9(left01.x, 6, left01.z0 + left01.width - 1)
        == left01.name .. "_" .. (left01.width - 1) .. "_base"
      and nm9(left01.x, 5, left01.z0)
        == left01.name .. "_" .. left01.width .. "_base"
      and nm9(right01.x, 6, right01.z0)
        == right01.name .. "_" .. (right01.width - 1) .. "_base"
      and nm9(right01.x, 6, right01.z0 + right01.width - 1)
        == right01.name .. "_0_base"
      and nm9(right01.x, 5, right01.z0 + right01.width - 1)
        == right01.name .. "_" .. right01.width .. "_base"
    check("Level 9 Mall: Schilder-UV folgt +X mit z und -X entgegen z", uv_ok9,
      string.format("L01=%s R01=%s",
        nm9(left01.x, 6, left01.z0), nm9(right01.x, 6, right01.z0)))
  end

  do
    local variant_count9 = 0
    local variants_ok9 = true
    local variant_bad9 = "none"
    local function variant_expect9(ok, detail)
      if not ok then
        variants_ok9 = false
        if variant_bad9 == "none" then variant_bad9 = detail end
      end
    end
    for _, sign in ipairs(sign_defs9) do
      for _, state in ipairs(sign.states) do
        local atlas = sign.texture .. "_" .. state.suffix .. ".png"
        local file = io.open(minetest.get_modpath("agitator_nodes")
          .. "/textures/" .. atlas, "rb")
        variant_expect9(file ~= nil, "Atlas fehlt " .. atlas)
        if file then file:close() end
        for tile = 0, sign.tiles - 1 do
          local name = sign.name .. "_" .. tile .. "_" .. state.suffix
          variant_count9 = variant_count9 + 1
          local def = registered_nodes[name]
          variant_expect9(def ~= nil, "Node fehlt " .. name)
          if def then
            variant_expect9(def.light_source == state.light
              and def.walkable == true and def.groups ~= nil
              and def.groups.unbreakable == 1,
              "Node-Eigenschaften " .. name)
            local face = sign.side == "xp" and 3 or 4
            local column = tile % sign.width
            local row = math.floor(tile / sign.width)
            local sign_texture = sign.texture .. "_" .. state.suffix
              .. ".png^[sheet:" .. sign.width .. "x2:" .. column .. "," .. row
            for index = 1, 6 do
              local expected = index == face and sign_texture
                or "agitator_mall_wall.png"
              variant_expect9(def.tiles[index] == expected,
                string.format("Tile %s %d expected=%s actual=%s",
                  name, index, expected, tostring(def.tiles[index])))
            end
          end
        end
      end
    end
    check("Level 9 Mall: 582 Schilder-Varianten mit Atlas, Licht und Kollision",
      variant_count9 == 582 and variants_ok9,
      string.format("count=%d bad=%s", variant_count9, variant_bad9))
  end

  do
    local sign_abms9 = {}
    for _, def in ipairs(registered_abms) do
      local id = def.label and def.label:match(
        "^Mall%-Leuchtreklame (%u%d%d) deterministisch$")
      if id then sign_abms9[id] = def end
    end
    local abm_count9 = 0
    for _ in pairs(sign_abms9) do abm_count9 = abm_count9 + 1 end
    local animations_ok9 = abm_count9 == 4
    local animation_bad9 = "none"
    local saved_time9_signs = minetest.get_us_time
    local saved_swap9_signs = minetest.swap_node
    local saved_random9_signs = math.random
    local swaps9_signs = {}
    minetest.swap_node = function(_, node)
      swaps9_signs[#swaps9_signs + 1] = node.name
    end
    math.random = function() error("Unerwarteter Zufall im Schilder-ABM") end
    for _, sign in ipairs(sign_defs9) do
      if sign.effect ~= "static" then
        local def = sign_abms9[sign.id]
        local valid = def ~= nil and def.interval == 1 and def.chance == 1
          and #def.nodenames == sign.tiles * #sign.states
        animations_ok9 = animations_ok9 and valid
        if not valid and animation_bad9 == "none" then
          animation_bad9 = "ABM " .. sign.id
        end
        if def then
          local base_us = ((sign.switch - sign.phase - 0.5) % sign.period) * 1000000
          local alternate_us = ((sign.switch - sign.phase) % sign.period) * 1000000
          local base_name = sign.name .. "_0_" .. sign.states[1].suffix
          local alternate_name = sign.name .. "_0_" .. sign.states[2].suffix
          local before = #swaps9_signs
          minetest.get_us_time = function() return base_us end
          def.action({ x = 0, y = 5, z = 0 }, { name = alternate_name })
          minetest.get_us_time = function() return alternate_us end
          def.action({ x = 0, y = 5, z = 0 }, { name = base_name })
          def.action({ x = 0, y = 5, z = 0 }, { name = alternate_name })
          if sign.id == "L01" then
            def.action({ x = 0, y = 5, z = 0 }, { name = "invalid" })
          end
          local switches_ok = #swaps9_signs == before + 2
            and swaps9_signs[before + 1] == base_name
            and swaps9_signs[before + 2] == alternate_name
          animations_ok9 = animations_ok9 and switches_ok
          if not switches_ok and animation_bad9 == "none" then
            animation_bad9 = "Schedule " .. sign.id
          end
        end
      end
    end
    minetest.get_us_time = saved_time9_signs
    minetest.swap_node = saved_swap9_signs
    math.random = saved_random9_signs
    check("Level 9 Mall: Vier Schilder-ABMs schalten deterministisch ohne Zufall",
      animations_ok9, string.format("abms=%d bad=%s", abm_count9, animation_bad9))
  end

   fences_ok9 = true
   fence_bad9 = "none"
  fence_expect9 = function(ok, detail)
    if not ok and fence_bad9 == "none" then fence_bad9 = detail end
    fences_ok9 = fences_ok9 and ok
  end
  mall_cross9 = function(z)
    return (z >= 30 and z <= 34) or (z >= 90 and z <= 94)
      or (z >= 150 and z <= 154)
  end
  for z = 1, 190 do
    if not mall_cross9(z) then
      for _, x in ipairs({ 90, 101 }) do
        fence_expect9(map_char9(x, z) == "E",
          string.format("Wasser-Zaun fehlt %d,%d", x, z))
        for y = 1, 2 do
          fence_expect9(nm9(x, y, z) == "agitator_nodes:fence",
            string.format("Wasser-Zaun %d,%d y=%d", x, z, y))
        end
        for y = 3, 10 do
          fence_expect9(nm9(x, y, z) == "air",
            string.format("Wasser-Zaun-Luft %d,%d y=%d", x, z, y))
        end
      end
    end
  end
  for _, z in ipairs({ 30, 34, 90, 94, 150, 154 }) do
    for x = 90, 101 do
      fence_expect9(map_char9(x, z) == "G",
        string.format("Gelaender fehlt %d,%d", x, z))
      for y = 1, 2 do
        fence_expect9(nm9(x, y, z) == "agitator_nodes:fence",
          string.format("Gelaender %d,%d y=%d", x, z, y))
      end
      for y = 3, 10 do
        fence_expect9(nm9(x, y, z) == "air",
          string.format("Gelaender-Luft %d,%d y=%d", x, z, y))
      end
    end
  end
  check("Level 9 Mall: Durchgehende Wasser-Zaune und Bruecken-Gelaender auf y=1..2",
    fences_ok9, fence_bad9)

   glass_def9 = registered_nodes["agitator_nodes:mall_glass"]
   lit_glass_def9 = registered_nodes["agitator_nodes:mall_glass_lit"]
   water_def9 = registered_nodes["agitator_nodes:mall_water"]
   bridge_def9 = registered_nodes["agitator_nodes:mall_bridge"]
   fence_def9 = registered_nodes["agitator_nodes:fence"]
   fence_box9 = fence_def9 and fence_def9.collision_box
    and fence_def9.collision_box.fixed and fence_def9.collision_box.fixed[1]
  check("Level 9 Mall: Glas, Wasser, Bruecken und Stadionzaun mit korrekten Node-Eigenschaften",
    glass_def9 ~= nil and lit_glass_def9 ~= nil
      and glass_def9.drawtype == "glasslike" and lit_glass_def9.drawtype == "glasslike"
      and glass_def9.walkable == true and lit_glass_def9.walkable == true
      and glass_def9.use_texture_alpha == true and lit_glass_def9.use_texture_alpha == true
      and glass_def9.groups ~= nil and glass_def9.groups.shop_window == 1
      and lit_glass_def9.groups ~= nil and lit_glass_def9.groups.shop_window == 1
      and glass_def9.light_source == 3 and lit_glass_def9.light_source == 10
      and water_def9 ~= nil and water_def9.drawtype == "liquid"
      and water_def9.walkable == false and water_def9.liquidtype == "source"
      and water_def9.drowning == 1 and water_def9.liquid_renewable == false
      and water_def9.pointable == false and water_def9.diggable == false
      and bridge_def9 ~= nil and bridge_def9.walkable == true
      and bridge_def9.groups ~= nil and bridge_def9.groups.unbreakable == 1
      and fence_def9 ~= nil and fence_def9.drawtype == "glasslike"
      and fence_def9.walkable == true and fence_def9.climbable == false
      and fence_def9.groups ~= nil and fence_def9.groups.unbreakable == 1
      and fence_def9.groups.not_sprayable == 1
      and fence_box9 ~= nil and fence_box9[1] == -0.5 and fence_box9[2] == -0.5
      and fence_box9[3] == -0.5 and fence_box9[4] == 0.5
      and fence_box9[5] == 0.5 and fence_box9[6] == 0.5,
    string.format("glass=%s water=%s bridge=%s fence=%s box=%s",
      tostring(glass_def9 ~= nil), tostring(water_def9 ~= nil),
      tostring(bridge_def9 ~= nil), tostring(fence_def9 ~= nil),
      tostring(fence_box9 ~= nil)))

   light_def9 = registered_nodes["agitator_nodes:mall_light"]
   flicker_def9 = registered_nodes["agitator_nodes:mall_light_flicker"]
   dim_def9 = registered_nodes["agitator_nodes:mall_light_dim"]
  check("Level 9 Mall: Wasser und Restlicht auf 6, helle Deckenlampen maximal 14",
    water_def9 ~= nil and water_def9.paramtype == "light"
      and water_def9.light_source == 6
      and light_def9 ~= nil and light_def9.light_source == 14
      and flicker_def9 ~= nil and flicker_def9.light_source == 14
      and dim_def9 ~= nil and dim_def9.light_source == 6,
    string.format("water=%s dim=%s bright=%s flicker=%s",
      tostring(water_def9 and water_def9.light_source),
      tostring(dim_def9 and dim_def9.light_source),
      tostring(light_def9 and light_def9.light_source),
      tostring(flicker_def9 and flicker_def9.light_source)))

   free_map9 = {}
   free_count9 = 0
