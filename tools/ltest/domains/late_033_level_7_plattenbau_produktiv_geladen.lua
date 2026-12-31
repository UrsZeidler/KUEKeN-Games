-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.


do
  local mg = agitator_mapgen
  local cfg7 = mg.LEVELS[7]
  check("Level 7 Plattenbau: produktiv geladen",
    #mg.LEVELS == 10 and cfg7 ~= nil and cfg7.time_limit == 540
      and cfg7.required_symbols == 9 and cfg7.cops == 12
      and cfg7.civilians == 35 and cfg7.symbol_abstand == 15
      and cfg7.players_min == 4 and cfg7.players_max == 10
      and cfg7.seed == 7 and cfg7.skin == "plattenbau"
      and cfg7.map.w == 192 and cfg7.map.h == 192
      and mg.LEVELS[6].map.w == 128 and mg.LEVELS[6].skin == "altstadt",
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg7 ~= nil)))

  local cops7, civilians7 = mg.cop_spawns(7), mg.civilian_spawns(7)
  local routes7 = #cops7 == 12 and #civilians7 == 35
  for index, pos in ipairs(cops7) do
    local route = mg.patrol_route(7, pos, index)
    routes7 = routes7 and route ~= nil and #route >= 2
  end
  check("Level 7 Plattenbau: Marker und alle Patrouillenrouten", routes7,
    string.format("cops=%d civilians=%d routes=%s",
      #cops7, #civilians7, tostring(routes7)))

  local saved_vm7 = vm_last
  local spawn7 = nil
  mg.build_level(7, function(spawn) spawn7 = spawn end)
  local origin7 = mg.level_origin(7)
  local function nm7(x, y, z)
    return minetest.get_node(vector.new(origin7.x + x, y, origin7.z + z)).name
  end
  local function map_char7(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return "#" end
    return cfg7.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  local geometry7 = spawn7 ~= nil and vector.distance(spawn7,
    vector.new(origin7.x + 80, 1, origin7.z + 80)) < 0.01
  local house_cells7, facade_cells7, open_doors7 = 0, 0, 0
  local spray_count7, lantern_count7 = 0, 0
  local geometry_bad7 = "none"
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char7(x, z)
      if c == "H" then
        house_cells7 = house_cells7 + 1
        local exterior = map_char7(x - 1, z) ~= "H"
          or map_char7(x + 1, z) ~= "H" or map_char7(x, z - 1) ~= "H"
          or map_char7(x, z + 1) ~= "H"
        if exterior then
          facade_cells7 = facade_cells7 + 1
          local base = nm7(x, 1, z)
          local face = nm7(x, 2, z)
          local open_door = base == "air" and face == "air"
          if open_door then open_doors7 = open_doors7 + 1 end
          local valid_face = face == "agitator_nodes:plattenbau"
            or face:find("agitator_nodes:billboard_wall_", 1, true) == 1
          if not open_door
            and (base ~= "agitator_nodes:rusticated" or not valid_face)
            and geometry_bad7 == "none" then
            geometry_bad7 = string.format("%d,%d nodes=%s/%s",
              x, z, base, face)
          end
        end
        if nm7(x, 0, z) == "air" and geometry_bad7 == "none" then
          geometry_bad7 = string.format("%d,%d fehlender Boden", x, z)
        end
      elseif c == "S" then
        spray_count7 = spray_count7 + 1
        local valid = nm7(x, 1, z) == "agitator_nodes:rusticated"
          and nm7(x, 5, z) == "air"
        for y = 2, 4 do
          valid = valid and nm7(x, y, z) == "agitator_nodes:plattenbau"
        end
        if not valid and geometry_bad7 == "none" then
          geometry_bad7 = string.format("S %d,%d", x, z)
        end
      elseif c == "L" then
        lantern_count7 = lantern_count7 + 1
        local valid = nm7(x, 4, z) == "agitator_nodes:lantern_on"
          and nm7(x, 5, z) == "air"
        for y = 1, 3 do
          valid = valid and nm7(x, y, z) == "agitator_nodes:lantern_post"
        end
        if not valid and geometry_bad7 == "none" then
          geometry_bad7 = string.format("L %d,%d", x, z)
        end
      end
    end
  end
  check("Level 7 Plattenbau: 25 Bloecke, Fassade, 32 S und 20 L",
    geometry7 and house_cells7 == 12009 and facade_cells7 == 2088
      and open_doors7 == 25 and nm7(23, 1, 180) == "air"
      and nm7(23, 2, 180) == "air" and spray_count7 == 32
      and lantern_count7 == 20 and geometry_bad7 == "none",
    string.format("spawn=%s H=%d facade=%d doors=%d S=%d L=%d bad=%s",
      tostring(spawn7), house_cells7, facade_cells7, open_doors7,
      spray_count7, lantern_count7, geometry_bad7))

  local function voxel_key7(x, z) return z * 192 + x end
  local function free_cell7(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return false end
    return nm7(x, 0, z) ~= "air" and nm7(x, 1, z) == "air"
      and nm7(x, 2, z) == "air"
  end
  local free_voxels7 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      if free_cell7(x, z) then free_voxels7[voxel_key7(x, z)] = true end
    end
  end
  local reached_voxels7 = {}
  local queue7 = {{80, 80}}
  reached_voxels7[voxel_key7(80, 80)] = true
  local head7 = 1
  while queue7[head7] do
    local cur = queue7[head7]
    head7 = head7 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key7(nx, nz)
      if nx >= 0 and nx < 192 and nz >= 0 and nz < 192
        and free_voxels7[key] and not reached_voxels7[key] then
        reached_voxels7[key] = true
        queue7[#queue7 + 1] = {nx, nz}
      end
    end
  end
  local free_count7, reached_count7, sealed_count7 = 0, 0, 0
  local outside_samples7 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      local key = voxel_key7(x, z)
      if free_voxels7[key] then
        free_count7 = free_count7 + 1
        if reached_voxels7[key] then
          reached_count7 = reached_count7 + 1
        else
          sealed_count7 = sealed_count7 + 1
          if map_char7(x, z) ~= "H" and #outside_samples7 < 12 then
            outside_samples7[#outside_samples7 + 1] = string.format(
              "%d,%d:%s", x, z, map_char7(x, z))
          end
        end
      end
    end
  end
  check("Level 7 Plattenbau: offene Tueren und zusammenhaengende Fluchtwege",
    free_count7 == 33800 and reached_count7 == 33800 and sealed_count7 == 0
      and #outside_samples7 == 0,
    string.format("free=%d reached=%d sealed=%d outside=%s",
      free_count7, reached_count7, sealed_count7,
      table.concat(outside_samples7, ",")))

  local saved_random7 = math.random
  local random_state7 = 1
  local function random7(a, b)
    random_state7 = (random_state7 * 74 + 39) % 2147483647
    local value = random_state7 / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then
      return 1 + math.floor(value * a)
    end
    return value
  end
  local function npc_bad7(pos)
    local x = math.floor(pos.x - origin7.x)
    local z = math.floor(pos.z - origin7.z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return true end
    return not reached_voxels7[voxel_key7(x, z)]
  end
  local saved_objects7 = #objects_list
  math.random = random7
  local spawned7 = agitator_npcs.spawn_civilians(7, 35)
  local spawn_total7, spawn_bad7 = 0, 0
  for i = saved_objects7 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total7 = spawn_total7 + 1
      if npc_bad7(obj:get_pos()) then spawn_bad7 = spawn_bad7 + 1 end
    end
  end
  check("Level 7 Plattenbau: 35 NPC-Spawns auf erreichbaren Zellen",
    spawned7 == 35 and spawn_total7 == 35 and spawn_bad7 == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned7, spawn_total7, spawn_bad7))
  for i = #objects_list, saved_objects7 + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  local wander_total7, wander_bad7, wander_moved7 = 0, 0, 0
  random_state7 = 991
  for _, base in ipairs(civilians7) do
    local entity = {home_origin = base,
      object = {get_pos = function() return base end}}
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total7 = wander_total7 + 1
      if npc_bad7(target) then wander_bad7 = wander_bad7 + 1 end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved7 = wander_moved7 + 1
      end
    end
  end
  math.random = saved_random7
  agitator_npcs.wander.reset_navigation()
  check("Level 7 Plattenbau: 700 Wanderziele bleiben im 192er-Level",
    wander_total7 == 700 and wander_bad7 == 0 and wander_moved7 > 50,
    string.format("total=%d bad=%d moved=%d",
      wander_total7, wander_bad7, wander_moved7))

  local saved_current7 = agitator.current_level
  agitator.current_level = 7
  local edge_player7 = make_player("plattenbau_edge",
    vector.new(origin7.x + 191, 1, origin7.z + 191))
  local edge_texture7 = agitator.minimap_texture(edge_player7)
  check("Level 7 Plattenbau: Bereich und HUD nutzen 192er-Grenzen",
    agitator.in_level_area(vector.new(origin7.x + 191, 1, origin7.z + 191))
      and not agitator.in_level_area(vector.new(origin7.x + 192, 1, origin7.z))
      and not agitator.in_level_area(vector.new(origin7.x, 1, origin7.z + 192))
      and edge_texture7 ~= nil and edge_texture7:find(
        "144x144:-432,-432=agitator_mapgen_minimap_level7.png", 1, true) ~= nil,
    tostring(edge_texture7 and edge_texture7:sub(1, 180)))
  agitator.current_level = saved_current7
  vm_last = saved_vm7

  local menu7 = make_player("plattenbau_menu", {x=0, y=20, z=0})
  players_by_name["plattenbau_menu"] = menu7
  local saved_shown7 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu7, "agitator:levels", { level_sel = "Level 7" })
  end
  local last7 = shown_formspecs[#shown_formspecs]
  check("Level 7 Plattenbau: Menue mit Meta und 576er-Minimap",
    last7 ~= nil and last7.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level7.png]", 1, true) ~= nil
      and last7.spec:find("Zeit: 9:00", 1, true) ~= nil
      and last7.spec:find("Symbole: 9", 1, true) ~= nil
      and last7.spec:find("Cops: 12", 1, true) ~= nil
      and last7.spec:find("Passanten: 35", 1, true) ~= nil
      and last7.spec:find("Karte fuer 4 bis 10 Spieler ausgelegt.", 1, true) ~= nil
      and last7.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last7 and last7.spec:sub(1, 240)))
  shown_formspecs = saved_shown7
  players_by_name["plattenbau_menu"] = nil

  local saved_players7, saved_pending7 = players_list, pending
  local saved_random7_final = math.random
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(7)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  local far7 = minetest.add_entity(
    vector.new(origin7.x + 191, 1, origin7.z + 191),
    "agitator_npcs:passant", "1800,1,191")
  agitator.level.running = true
  agitator.level.symbols = cfg7.required_symbols
  agitator.win_level()
  local planned7_advance = #pending > 0 and agitator.current_level == 7
    and agitator.level.running == false
  local cleanup7 = far7 ~= nil and far7.removed == true
  for _, p in ipairs(pending) do p.f() end
  local advanced7 = agitator.current_level == 8 and agitator.level.running == true
  check("Level 7 Plattenbau: Auto-Advance zu Level 8",
    planned7_advance and advanced7,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned7_advance), tostring(advanced7),
      tostring(agitator.current_level)))
  check("Level 7 Plattenbau: Cleanup erreicht die 192er-Ecke", cleanup7,
    tostring(far7 and far7.removed))
  pending = {}
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random7_final
  players_list, pending = saved_players7, saved_pending7
end
