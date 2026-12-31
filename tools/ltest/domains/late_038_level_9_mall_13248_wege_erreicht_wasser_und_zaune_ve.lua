-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_9_mall_produktiv_geladen.
  for z = 0, 191 do
    for x = 0, 191 do
      local ground_def = registered_nodes[nm9(x, 0, z)]
      local feet_def = registered_nodes[nm9(x, 1, z)]
      local head_def = registered_nodes[nm9(x, 2, z)]
      local free = ground_def and ground_def.walkable
        and not (feet_def and feet_def.walkable)
        and not (head_def and head_def.walkable)
      if free then
        free_map9[z * 192 + x] = true
        free_count9 = free_count9 + 1
      end
    end
  end
   reached_map9 = { [1 * 192 + 75] = true }
   queue9 = { { 75, 1 } }
   head9 = 1
  while queue9[head9] do
    local cur = queue9[head9]
    head9 = head9 + 1
    for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      if nx >= 0 and nx < 192 and nz >= 0 and nz < 192 then
        local key = nz * 192 + nx
        if free_map9[key] and not reached_map9[key] then
          reached_map9[key] = true
          queue9[#queue9 + 1] = { nx, nz }
        end
      end
    end
  end
   reached_count9 = 0
  for _ in pairs(reached_map9) do reached_count9 = reached_count9 + 1 end
   sealed_ok9 = true
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      local free = free_map9[z * 192 + x] == true
      if free and not mall_walk9(c) then sealed_ok9 = false end
      if not free and c ~= "#" and c ~= "M" and c ~= "W" and c ~= "V"
          and c ~= "O" and c ~= "S" and c ~= "B" and c ~= "A"
          and c ~= "E" and c ~= "G" then
        sealed_ok9 = false
      end
    end
  end
  check("Level 9 Mall: 13248 Wege erreicht, Wasser und Zaune versiegelt, Bruecken begehbar",
    free_count9 == 13248 and reached_count9 == free_count9 and sealed_ok9,
    string.format("free=%d reached=%d sealed=%s",
      free_count9, reached_count9, tostring(sealed_ok9)))

   light_map9 = {}
   light_total9, light_static9, light_flicker9 = 0, 0, 0
   light_rule_bad9 = "none"
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      local expected9 = mall_light_name9(x, z, c)
      local actual9 = nm9(x, 10, z)
      local actual_light9 = actual9 == "agitator_nodes:mall_light"
        or actual9 == "agitator_nodes:mall_light_flicker"
      if actual_light9 then
        light_total9 = light_total9 + 1
        light_map9[z * 192 + x] = true
        if actual9 == "agitator_nodes:mall_light_flicker" then
          light_flicker9 = light_flicker9 + 1
        else
          light_static9 = light_static9 + 1
        end
      end
      if mall_walk9(c) then
        if actual9 ~= expected9 and light_rule_bad9 == "none" then
          light_rule_bad9 = string.format("%d,%d %s expected=%s actual=%s",
            x, z, c, expected9, actual9)
        end
      elseif actual_light9 and light_rule_bad9 == "none" then
        light_rule_bad9 = string.format("Licht ueber %s %d,%d", c, x, z)
      end
    end
  end
   light_offsets9 = {}
  for dz = -2, 2 do
    for dx = -2, 2 do
      if math.abs(dx) + math.abs(dz) <= 2 then
        light_offsets9[#light_offsets9 + 1] = { dx, dz }
      end
    end
  end
   light_bad9, light_worst9 = 0, 0
  for key in pairs(reached_map9) do
    local x, z = key % 192, math.floor(key / 192)
    local best9 = 99
    for _, d in ipairs(light_offsets9) do
      local lx, lz = x + d[1], z + d[2]
      if lx >= 0 and lx < 192 and lz >= 0 and lz < 192
          and light_map9[lz * 192 + lx] then
        best9 = math.min(best9, math.abs(d[1]) + math.abs(d[2]))
      end
    end
    if best9 > 2 then light_bad9 = light_bad9 + 1 end
    light_worst9 = math.max(light_worst9, best9)
  end
  check("Level 9 Mall: 3393 prozedurale Lights im 2er-Raster mit maximal 2 Nodes Abstand",
    light_total9 == 3393 and light_static9 == 2971 and light_flicker9 == 422
      and light_rule_bad9 == "none" and light_bad9 == 0 and light_worst9 == 2,
    string.format("lights=%d static=%d flicker=%d bad=%d worst=%d rule=%s",
      light_total9, light_static9, light_flicker9, light_bad9, light_worst9,
      light_rule_bad9))

  npc_bad9 = function(pos)
    local x = math.floor(pos.x - origin9.x)
    local z = math.floor(pos.z - origin9.z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return true end
    return reached_map9[z * 192 + x] ~= true
  end
   saved_random9_npc = math.random
   random_state9_npc = 1
  random9_npc = function(a, b)
    random_state9_npc = (random_state9_npc * 74 + 39) % 2147483647
    local value = random_state9_npc / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then return 1 + math.floor(value * a) end
    return value
  end
   saved_objects9_npc = #objects_list
  math.random = random9_npc
   spawned9_npc = agitator_npcs.spawn_civilians(9, 60)
   spawn_total9_npc, spawn_bad9_npc = 0, 0
  for i = saved_objects9_npc + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total9_npc = spawn_total9_npc + 1
      if npc_bad9(obj:get_pos()) then spawn_bad9_npc = spawn_bad9_npc + 1 end
    end
  end
  check("Level 9 Mall: 60 NPC-Spawns auf erreichbaren Zellen",
    spawned9_npc == 60 and spawn_total9_npc == 60 and spawn_bad9_npc == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned9_npc, spawn_total9_npc, spawn_bad9_npc))
  for i = #objects_list, saved_objects9_npc + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
   wander_total9, wander_bad9, wander_moved9 = 0, 0, 0
  random_state9_npc = 991
  for _, base in ipairs(civilians9) do
    local entity = { home_origin = base,
      object = { get_pos = function() return base end } }
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total9 = wander_total9 + 1
      if npc_bad9(target) then wander_bad9 = wander_bad9 + 1 end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved9 = wander_moved9 + 1
      end
    end
  end
  math.random = saved_random9_npc
  agitator_npcs.wander.reset_navigation()
  check("Level 9 Mall: 1200 Wanderziele bleiben auf Mall-Wegen und Bruecken",
    wander_total9 == 1200 and wander_bad9 == 0 and wander_moved9 > 60,
    string.format("total=%d bad=%d moved=%d",
      wander_total9, wander_bad9, wander_moved9))

   flicker_abm9 = nil
  for _, def in ipairs(registered_abms) do
    if def.label == "Mall-Deckenlicht flackert deterministisch" then
      flicker_abm9 = def
      break
    end
  end
   flicker9 = flicker_abm9 ~= nil and flicker_abm9.interval == 1
    and flicker_abm9.chance == 1 and flicker_abm9.nodenames[1] == "agitator_nodes:mall_light_flicker"
    and flicker_abm9.nodenames[2] == "agitator_nodes:mall_light_dim"
  if flicker_abm9 then
    local saved_time9 = minetest.get_us_time
    local saved_swap9 = minetest.swap_node
    local saved_random9_flicker = math.random
    local swaps9 = {}
    minetest.swap_node = function(_, node) swaps9[#swaps9 + 1] = node.name end
    math.random = function() error("Unerwarteter Zufall im Flacker-ABM") end
    local function flicker_at9(us, name)
      minetest.get_us_time = function() return us end
      flicker_abm9.action({ x = 0, y = 10, z = 0 }, { name = name })
    end
    flicker_at9(0, "agitator_nodes:mall_light_flicker")
    flicker_at9(180000, "agitator_nodes:mall_light_dim")
    flicker_at9(360000, "agitator_nodes:mall_light_flicker")
    flicker9 = flicker9 and #swaps9 == 2
      and swaps9[1] == "agitator_nodes:mall_light_dim"
      and swaps9[2] == "agitator_nodes:mall_light_flicker"
    minetest.get_us_time = saved_time9
    minetest.swap_node = saved_swap9
    math.random = saved_random9_flicker
  end
  check("Level 9 Mall: Flacker-ABM schaltet deterministisch hell und gedimmt",
    flicker9, string.format("abm=%s", tostring(flicker_abm9 ~= nil)))
