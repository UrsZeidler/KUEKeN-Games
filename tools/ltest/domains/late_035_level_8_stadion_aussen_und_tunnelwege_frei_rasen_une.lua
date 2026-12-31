-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_8_stadion_produktiv_geladen.
  for z = 0, 191 do
    for x = 0, 191 do
      if free_cell8(x, z) then free_voxels8[voxel_key8(x, z)] = true end
    end
  end
   reached_voxels8 = {}
   queue8 = {{96, 12}}
  reached_voxels8[voxel_key8(96, 12)] = true
   head8 = 1
  while queue8[head8] do
    local cur = queue8[head8]
    head8 = head8 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key8(nx, nz)
      if nx >= 0 and nx < 192 and nz >= 0 and nz < 192
        and free_voxels8[key] and not reached_voxels8[key] then
        reached_voxels8[key] = true
        queue8[#queue8 + 1] = {nx, nz}
      end
    end
  end
   free_count8, reached_count8, sealed_count8 = 0, 0, 0
   sealed_grass8, sealed_other8 = 0, 0
   outside_samples8 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      local key = voxel_key8(x, z)
      if free_voxels8[key] then
        free_count8 = free_count8 + 1
        if reached_voxels8[key] then
          reached_count8 = reached_count8 + 1
        else
          sealed_count8 = sealed_count8 + 1
          if map_char8(x, z) == "G" then
            sealed_grass8 = sealed_grass8 + 1
          else
            sealed_other8 = sealed_other8 + 1
            if #outside_samples8 < 12 then
              outside_samples8[#outside_samples8 + 1] = string.format(
                "%d,%d:%s", x, z, map_char8(x, z))
            end
          end
        end
      end
    end
  end
  check("Level 8 Stadion: Aussen- und Tunnelwege frei, Rasen unerreichbar",
    free_count8 == 26036 and reached_count8 == 18736
      and sealed_count8 == 7300 and sealed_grass8 == 7300
      and sealed_other8 == 0 and #outside_samples8 == 0,
    string.format("free=%d reached=%d sealed=%d grass=%d other=%d outside=%s",
      free_count8, reached_count8, sealed_count8, sealed_grass8,
      sealed_other8, table.concat(outside_samples8, ",")))

   saved_objects8 = #objects_list
   saved_logs8 = #log_lines
   spawned8 = agitator_npcs.spawn_civilians(8, 0)
   spawn_total8 = 0
  for i = saved_objects8 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total8 = spawn_total8 + 1
    end
  end
   no_spawn_warning8 = true
  for i = saved_logs8 + 1, #log_lines do
    if log_lines[i]:find("keine Strassenpunkte", 1, true) then
      no_spawn_warning8 = false
    end
  end
  check("Level 8 Stadion: Nullspawn ohne Fallback bei 50 Passanten",
    spawned8 == 0 and spawn_total8 == 0 and #civilians8 == 50
      and cfg8.civilians == 50 and no_spawn_warning8,
    string.format("spawned=%d total=%d points=%d warning=%s",
      spawned8, spawn_total8, #civilians8, tostring(no_spawn_warning8)))

   saved_random8_npc = math.random
   random_state8_npc = 1
  random8_npc = function(a, b)
    random_state8_npc = (random_state8_npc * 74 + 39) % 2147483647
    local value = random_state8_npc / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then return 1 + math.floor(value * a) end
    return value
  end
  npc_bad8 = function(pos)
    local x = math.floor(pos.x - origin8.x)
    local z = math.floor(pos.z - origin8.z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return true end
    return not reached_voxels8[voxel_key8(x, z)]
  end
   saved_objects8_npc = #objects_list
  math.random = random8_npc
   spawned8_npc = agitator_npcs.spawn_civilians(8, 50)
   spawn_total8_npc, spawn_bad8_npc = 0, 0
  for i = saved_objects8_npc + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total8_npc = spawn_total8_npc + 1
      if npc_bad8(obj:get_pos()) then spawn_bad8_npc = spawn_bad8_npc + 1 end
    end
  end
  check("Level 8 Stadion: 50 NPC-Spawns auf erreichbaren Zellen",
    spawned8_npc == 50 and spawn_total8_npc == 50 and spawn_bad8_npc == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned8_npc, spawn_total8_npc, spawn_bad8_npc))
  for i = #objects_list, saved_objects8_npc + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
   wander_total8, wander_bad8, wander_moved8 = 0, 0, 0
  random_state8_npc = 991
  for _, base in ipairs(civilians8) do
    local entity = {home_origin = base,
      object = {get_pos = function() return base end}}
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total8 = wander_total8 + 1
      if npc_bad8(target) then wander_bad8 = wander_bad8 + 1 end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved8 = wander_moved8 + 1
      end
    end
  end
  math.random = saved_random8_npc
  agitator_npcs.wander.reset_navigation()
  check("Level 8 Stadion: 1000 Wanderziele bleiben auf Stadion-Wegen",
    wander_total8 == 1000 and wander_bad8 == 0 and wander_moved8 > 50,
    string.format("total=%d bad=%d moved=%d",
      wander_total8, wander_bad8, wander_moved8))

   saved_current8 = agitator.current_level
  agitator.current_level = 8
   edge_player8 = make_player("stadion_edge",
    vector.new(origin8.x + 191, 1, origin8.z + 191))
   edge_texture8 = agitator.minimap_texture(edge_player8)
  check("Level 8 Stadion: Bereich und HUD nutzen 192er-Grenzen",
    agitator.in_level_area(vector.new(origin8.x + 191, 1, origin8.z + 191))
      and not agitator.in_level_area(vector.new(origin8.x + 192, 1, origin8.z))
      and not agitator.in_level_area(vector.new(origin8.x, 1, origin8.z + 192))
      and edge_texture8 ~= nil and edge_texture8:find(
        "144x144:-432,-432=agitator_mapgen_minimap_level8.png", 1, true) ~= nil,
    tostring(edge_texture8 and edge_texture8:sub(1, 180)))
  agitator.current_level = saved_current8
  vm_last = saved_vm8

   menu8 = make_player("stadion_menu", {x=0, y=20, z=0})
  players_by_name["stadion_menu"] = menu8
   saved_shown8 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu8, "agitator:levels", { level_sel = "Level 8" })
  end
   last8 = shown_formspecs[#shown_formspecs]
  check("Level 8 Stadion: Menue mit Meta und 576er-Minimap",
    last8 ~= nil and last8.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level8.png]", 1, true) ~= nil
      and last8.spec:find("Zeit: 10:00", 1, true) ~= nil
      and last8.spec:find("Symbole: 10", 1, true) ~= nil
      and last8.spec:find("Cops: 15", 1, true) ~= nil
      and last8.spec:find("Passanten: 50", 1, true) ~= nil
      and last8.spec:find("Karte fuer 5 bis 12 Spieler ausgelegt.", 1, true) ~= nil
      and last8.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last8 and last8.spec:sub(1, 240)))
  shown_formspecs = saved_shown8
  players_by_name["stadion_menu"] = nil

   saved_level8 = agitator.current_level
   saved_running8 = agitator.level.running
   saved_symbols8 = agitator.level.symbols
   saved_counted8 = agitator.counted_symbols
  TagAgitator.graffiti.clear_all()
  agitator.current_level = 8
  agitator.level.running = true
   base_symbol8 = vector.new(origin8.x + 2, 1, origin8.z + 2)
   exact_symbol8 = vector.new(origin8.x + 27, 1, origin8.z + 2)
   beyond_symbol8 = vector.new(origin8.x + 28, 1, origin8.z + 2)
  TagAgitator.graffiti.place_graffiti(base_symbol8, {x=0, y=0, z=1}, nil)
  TagAgitator.graffiti.place_graffiti(exact_symbol8, {x=0, y=0, z=1}, nil)
   exact_count8 = agitator.level.symbols
  TagAgitator.graffiti.place_graffiti(beyond_symbol8, {x=0, y=0, z=1}, nil)
  check("Level 8 Stadion: Symbolabstand 25, genau 25 nicht und 26 gezaehlt",
    exact_count8 == 1 and agitator.level.symbols == 2
      and agitator.counted_symbols[minetest.pos_to_string(exact_symbol8)] == nil
      and agitator.counted_symbols[minetest.pos_to_string(beyond_symbol8)] ~= nil,
    string.format("exact=%d beyond=%d", exact_count8, agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  agitator.current_level = saved_level8
  agitator.level.running = saved_running8
  agitator.level.symbols = saved_symbols8
  agitator.counted_symbols = saved_counted8

   saved_players8, saved_pending8 = players_list, pending
   saved_random8_final = math.random
   saved_objects_final8 = #objects_list
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(8)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
   started_civilians8 = 0
  for i = saved_objects_final8 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      started_civilians8 = started_civilians8 + 1
    end
  end
   far8 = minetest.add_entity(
    vector.new(origin8.x + 191, 1, origin8.z + 191),
    "agitator_npcs:passant", "2100,1,191")
  agitator.level.running = true
  agitator.level.symbols = cfg8.required_symbols
  agitator.win_level()
   planned8_advance = #pending > 0 and agitator.current_level == 8
    and agitator.level.running == false and started_civilians8 == 50
  for _, p in ipairs(pending) do p.f() end
   advanced8 = agitator.current_level == 9 and agitator.level.running == true
  check("Level 8 Stadion: Auto-Advance zu Level 9",
    planned8_advance and advanced8,
    string.format("planned=%s advanced=%s current=%s civilians=%d",
      tostring(planned8_advance), tostring(advanced8),
      tostring(agitator.current_level), started_civilians8))
  pending = {}
   cleaned_civilians8 = 0
  for i = saved_objects_final8 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" and obj.removed then
      cleaned_civilians8 = cleaned_civilians8 + 1
    end
  end
  check("Level 8 Stadion: Cleanup erreicht Ecke und alle 50 Passanten",
    far8 ~= nil and far8.removed == true
      and cleaned_civilians8 == started_civilians8 + 1,
    string.format("far=%s cleaned=%d started=%d",
      tostring(far8 and far8.removed), cleaned_civilians8, started_civilians8))
  pending = {}
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random8_final
  players_list, pending = saved_players8, saved_pending8
