-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  local mg = agitator_mapgen
  local saved_vm_seed = vm_last
  local function geometry_hash_seed(level)
    mg.build_level(level, function() end)
    local origin = mg.level_origin(level)
    local hash, modulus = 12345, 2147483647
    for z = 0, 127 do
      for y = -1, 21 do
        for x = 0, 127 do
          local cid = node_at(origin.x + x, y, origin.z + z)
          local name = cid_name[cid] or "air"
          for i = 1, #name do
            hash = (hash * 65599 + name:byte(i)) % modulus
          end
          hash = (hash * 65599 + 45) % modulus
        end
      end
    end
    return hash
  end
  local function route_hash_seed(level)
    local origin = mg.level_origin(level)
    local route = mg.patrol_route(level,
      vector.new(origin.x + 2, 1, origin.z + 1), 1)
    local text = tostring(route and #route or -1) .. ";"
    if route then
      for _, waypoint in ipairs(route) do
        text = text .. string.format("%.0f,%.0f;",
          waypoint.x - origin.x, waypoint.z - origin.z)
      end
    end
    local hash, modulus = 12345, 2147483647
    for i = 1, #text do
      hash = (hash * 65599 + text:byte(i)) % modulus
    end
    return hash
  end
  check("Review PR #106 P2: Kartenseeds fuer Bestandslevel",
    mg.LEVELS[1].seed == 1 and mg.LEVELS[2].seed == 1
      and mg.LEVELS[3].seed == 2 and mg.LEVELS[4].seed == 3,
    string.format("seeds=%s/%s/%s/%s", tostring(mg.LEVELS[1].seed),
      tostring(mg.LEVELS[2].seed), tostring(mg.LEVELS[3].seed),
      tostring(mg.LEVELS[4].seed)))
  local geometry2, geometry3, geometry4 = geometry_hash_seed(2),
    geometry_hash_seed(3), geometry_hash_seed(4)
  local route2, route3, route4 = route_hash_seed(2),
    route_hash_seed(3), route_hash_seed(4)
  check("Review PR #106 P2: Shift erhaelt Voxel-Geometrie und Routen",
    geometry2 == 2052678371 and geometry3 == 526787882
      and geometry4 == 1865919884 and route2 == 598861076
      and route3 == 1894994976 and route4 == 470504527,
    string.format("geo=%d/%d/%d route=%d/%d/%d",
      geometry2, geometry3, geometry4, route2, route3, route4))
  vm_last = saved_vm_seed
end

do
  local mg = agitator_mapgen
  local saved_vm_gates = vm_last
  mg.build_level(1, function() end)
  local origin_gates = mg.level_origin(1)
  local function nm_gate(x, y, z)
    return minetest.get_node(vector.new(
      origin_gates.x + x, y, origin_gates.z + z)).name
  end
  local cases = {
    { name = "Sued", sx = 64, sz = 74, ox = 0, oz = 1,
      cells = { { 63, 74 }, { 62, 74 }, { 61, 74 } },
      inward = { { 63, 73 }, { 62, 73 }, { 61, 73 } },
      deep = { { 63, 72 }, { 62, 72 }, { 61, 72 } },
      beyond = { 60, 74 } },
    { name = "West", sx = 22, sz = 60, ox = 1, oz = 0,
      cells = { { 22, 61 }, { 22, 62 }, { 22, 63 } },
      inward = { { 21, 61 }, { 21, 62 }, { 21, 63 } },
      deep = { { 20, 61 }, { 20, 62 }, { 20, 63 } },
      beyond = { 22, 64 } },
    { name = "Nord", sx = 80, sz = 47, ox = 0, oz = -1,
      cells = { { 81, 47 }, { 82, 47 }, { 83, 47 } },
      inward = { { 81, 48 }, { 82, 48 }, { 83, 48 } },
      deep = { { 81, 49 }, { 82, 49 }, { 83, 49 } },
      beyond = { 84, 47 } },
  }
  for _, case in ipairs(cases) do
    local open = nm_gate(case.sx + case.ox, 1, case.sz + case.oz) == "air"
      and nm_gate(case.sx + case.ox, 2, case.sz + case.oz) == "air"
    for y = 1, 4 do
      open = open and nm_gate(case.sx, y, case.sz) == "agitator_nodes:gate_metal"
        and nm_gate(case.beyond[1], y, case.beyond[2]) == "agitator_nodes:gate_metal"
    end
    open = open and nm_gate(case.sx, 5, case.sz) ~= "agitator_nodes:gate_metal"
      and nm_gate(case.beyond[1], 5, case.beyond[2]) ~= "agitator_nodes:gate_metal"
    for index, cell in ipairs(case.cells) do
      local inside = case.inward[index]
      local deep = case.deep[index]
      for y = 1, 4 do
        open = open and nm_gate(cell[1], y, cell[2]) == "air"
          and nm_gate(inside[1], y, inside[2]) == "air"
          and nm_gate(deep[1], y, deep[2]) == "air"
      end
      open = open and nm_gate(cell[1], 0, cell[2]) == "agitator_nodes:concrete"
        and nm_gate(cell[1], 5, cell[2]) ~= "air"
    end
    check("Review PR #106 P2: Hallentor " .. case.name .. " ist 3x4 begehbar und beidseitig 4 hoch",
      open, case.name)
  end

  local hills_ok = true
  for _, center in ipairs({{14, 18}, {114, 18}, {14, 110}, {114, 110}}) do
    for y = 0, 6 do
      hills_ok = hills_ok and nm_gate(center[1], y, center[2])
        == "agitator_nodes:gravel"
    end
    hills_ok = hills_ok and nm_gate(center[1], 7, center[2]) == "air"
      and nm_gate(center[1] + 6, 1, center[2]) == "agitator_nodes:gravel"
      and nm_gate(center[1] + 6, 2, center[2]) == "air"
      and nm_gate(center[1] + 7, 1, center[2]) == "air"
  end
  check("Industrie: Vier Schotterhuegel maximal sechs Nodes hoch",
    hills_ok, tostring(hills_ok))

  local small_hills_ok = true
  for _, center in ipairs({{46, 95}, {82, 95}}) do
    for y = 0, 4 do
      small_hills_ok = small_hills_ok and nm_gate(center[1], y, center[2])
        == "agitator_nodes:gravel"
    end
    small_hills_ok = small_hills_ok and nm_gate(center[1], 5, center[2]) == "air"
      and nm_gate(center[1] + 4, 1, center[2]) == "agitator_nodes:gravel"
      and nm_gate(center[1] + 4, 2, center[2]) == "air"
      and nm_gate(center[1] + 5, 1, center[2]) == "air"
  end
  check("Industrie: Zwei kleine Schotterhuegel maximal vier Nodes hoch",
    small_hills_ok, tostring(small_hills_ok))
  vm_last = saved_vm_gates
end

do
  local mg = agitator_mapgen
  local cfg5 = mg.LEVELS[5]
  check("Level 5 Stadtpark: produktiv geladen",
    cfg5 ~= nil and cfg5.time_limit == 420
      and cfg5.required_symbols == 8 and cfg5.cops == 7
      and cfg5.civilians == 18 and cfg5.symbol_abstand == 24
      and cfg5.players_min == 2 and cfg5.players_max == 6
      and cfg5.seed == 5 and cfg5.tageszeit == 0.5
      and cfg5.police_speed == 2.0 and cfg5.skin == "default"
      and cfg5.map.w == 128 and cfg5.map.h == 128,
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg5 ~= nil)))

  local cops5, civilians5 = mg.cop_spawns(5), mg.civilian_spawns(5)
  local points5 = mg.street_points(5)
  local first5 = cops5[1]
  local route5 = first5 and mg.patrol_route(5, first5, 1) or nil
  check("Level 5 Stadtpark: Marker und Patrouillenroute",
    #cops5 == 7 and #civilians5 == 18 and #points5 > 0
      and route5 ~= nil and #route5 >= 2,
    string.format("cops=%d civilians=%d points=%d route=%d",
      #cops5, #civilians5, #points5, route5 and #route5 or -1))

  local saved_vm5 = vm_last
  local spawn5 = nil
  mg.build_level(5, function(spawn) spawn5 = spawn end)
  local origin5 = mg.level_origin(5)
  local function nm5(x, y, z)
    return minetest.get_node(vector.new(origin5.x + x, y, origin5.z + z)).name
  end
  local walls5 = spawn5 ~= nil and vector.distance(spawn5,
    vector.new(origin5.x + 64, 1, origin5.z + 88)) < 0.01
  for _, pos in ipairs({{44, 31}, {84, 31}, {54, 54}, {74, 74},
      {24, 48}, {104, 48}, {24, 80}, {104, 80}}) do
    walls5 = walls5 and nm5(pos[1], 1, pos[2]) == "agitator_nodes:rusticated"
    for y = 2, 4 do
      walls5 = walls5 and nm5(pos[1], y, pos[2]) == "agitator_nodes:facade"
    end
    walls5 = walls5 and nm5(pos[1], 5, pos[2]) == "air"
  end
  check("Level 5 Stadtpark: Spawn und acht Spruehwaende gebaut", walls5,
    string.format("spawn=%s", tostring(spawn5)))
  local buildings5 = true
  for _, pos in ipairs({{38, 20}, {78, 20}, {38, 93}, {50, 103}}) do
    buildings5 = buildings5 and nm5(pos[1], 1, pos[2]) == "agitator_nodes:rusticated"
  end
  buildings5 = buildings5 and nm5(45, 0, 109) == "agitator_nodes:cobble"
  check("Level 5 Stadtpark: drei Gebaeude und Gartenhausweg", buildings5,
    string.format("gartenhaus=%s weg=%s", nm5(38, 1, 93), nm5(45, 0, 109)))

  local function voxel_key5(x, z) return z * 128 + x end
  local function free_cell5(x, z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then return false end
    return nm5(x, 0, z) ~= "air" and nm5(x, 1, z) == "air"
      and nm5(x, 2, z) == "air"
  end
  local free_voxels5 = {}
  for z = 0, 127 do
    for x = 0, 127 do
      if free_cell5(x, z) then free_voxels5[voxel_key5(x, z)] = true end
    end
  end
  local reached_voxels5 = {}
  local queue5 = {}
  local start_key5 = voxel_key5(64, 88)
  if free_voxels5[start_key5] then
    reached_voxels5[start_key5] = true
    queue5[1] = {64, 88}
  end
  local head5 = 1
  while queue5[head5] do
    local cur = queue5[head5]
    head5 = head5 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key5(nx, nz)
      if nx >= 0 and nx < 128 and nz >= 0 and nz < 128
        and free_voxels5[key] and not reached_voxels5[key] then
        reached_voxels5[key] = true
        queue5[#queue5 + 1] = {nx, nz}
      end
    end
  end
  local doors5 = nm5(44, 1, 28) == "air" and nm5(44, 2, 28) == "air"
    and nm5(84, 1, 28) == "air" and nm5(84, 2, 28) == "air"
    and nm5(44, 1, 103) == "air" and nm5(44, 2, 103) == "air"
    and reached_voxels5[voxel_key5(44, 27)] == true
    and reached_voxels5[voxel_key5(84, 27)] == true
    and reached_voxels5[voxel_key5(44, 102)] == true
  check("Level 5 Stadtpark: Tueren und Innenraeume im Voxelgitter erreichbar", doors5,
    string.format("cafe=%s/%s pavillon=%s/%s gartenhaus=%s/%s",
      tostring(nm5(44, 1, 28)), tostring(reached_voxels5[voxel_key5(44, 27)]),
      tostring(nm5(84, 1, 28)), tostring(reached_voxels5[voxel_key5(84, 27)]),
      tostring(nm5(44, 1, 103)), tostring(reached_voxels5[voxel_key5(44, 102)])))
  local free_count5, reached_count5 = 0, 0
  for key in pairs(free_voxels5) do
    free_count5 = free_count5 + 1
    if reached_voxels5[key] then reached_count5 = reached_count5 + 1 end
  end
  check("Level 5 Stadtpark: Gesamtes freies Voxelgitter zusammenhaengend",
    free_count5 == 15527 and reached_count5 == free_count5,
    string.format("free=%d reached=%d unreachable=%d",
      free_count5, reached_count5, free_count5 - reached_count5))
  vm_last = saved_vm5

  local menu5 = make_player("stadtpark_menu", {x=0, y=20, z=0})
  players_by_name["stadtpark_menu"] = menu5
  local saved_shown5 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu5, "agitator:levels", { level_sel = "Level 5" })
  end
  local last5 = shown_formspecs[#shown_formspecs]
  check("Level 5 Stadtpark: Menue mit Meta und Minimap",
    last5 ~= nil and last5.spec:find("agitator_mapgen_minimap_level5.png", 1, true) ~= nil
      and last5.spec:find("Zeit: 7:00", 1, true) ~= nil
      and last5.spec:find("Symbole: 8", 1, true) ~= nil
      and last5.spec:find("Cops: 7", 1, true) ~= nil
      and last5.spec:find("Passanten: 18", 1, true) ~= nil
      and last5.spec:find("Karte fuer 2 bis 6 Spieler ausgelegt.", 1, true) ~= nil
      and last5.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last5 and last5.spec:sub(1, 240)))
  shown_formspecs = saved_shown5
  players_by_name["stadtpark_menu"] = nil

  local saved_players5, saved_pending5 = players_list, pending
  local saved_random5 = math.random
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(4)
  agitator.level.running = true
  agitator.win_level()
  local planned5 = #pending > 0 and agitator.current_level == 4
  for _, p in ipairs(pending) do p.f() end
  local advanced5 = agitator.current_level == 5 and agitator.level.running == true
  check("Level 5 Stadtpark: Auto-Advance von Level 4", planned5 and advanced5,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned5), tostring(advanced5), tostring(agitator.current_level)))
  math.random = saved_random5
  players_list, pending = saved_players5, saved_pending5
end
