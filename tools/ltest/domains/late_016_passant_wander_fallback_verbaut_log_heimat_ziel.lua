-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 4b: Passanten (agitator_npcs/init.lua) — Branch-Tiefe
  -- fuer das schwaechste Modul (82 % Zeilen). Abgedeckt: wander_target-
  -- Fallback bei komplett verbauter Umgebung (Z138-143), Ziel erreicht
  -- (Z293-295), Wand-Log + 90-Grad-Drehung + Eck-Erkennung (Z305-308,
  -- Z312-317), Stuck-Diagnose-Log (Z250-259), Stand-Animation bei
  -- stehendem Entity (Z331-338), Debug-Spawn-Log (Z179-182) und
  -- spawn_civilians-Guards (keine Strassenpunkte Z346-348, Basis-Fallback
  -- Z368-369). Weisse Box wo noetig; vm_last, Config und Monkey-Patches
  -- werden restauriert.
  local passant_def = registered_entities["agitator_npcs:passant"]
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  local saved_debug = TagAgitator.config.debug

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end

  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end

  -- VM mit optionalen Wandzellen; ohne floor-Parameter nur Wände.
  local function build_cells(x0, z0, x1, z1, cells)
    local vm = minetest.get_voxel_manip({x=x0, y=0, z=z0}, {x=x1, y=4, z=z1})
    local emin, emax = vm:get_emerged_area()
    local data = vm:get_data()
    local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
    for _, c in ipairs(cells) do
      data[(c[3] - emin.z) * W * H + (c[2] - emin.y) * W
        + (c[1] - emin.x) + 1] = cobble
    end
    vm:set_data(data)
    vm:write_to_map()
  end

  local function spawn_passant(x, y, z)
    local o = minetest.add_entity({x=x, y=y, z=z}, "agitator_npcs:passant")
    return o, o and o:get_luaentity()
  end

  -- fallback_log_timer (modul-lokal) auf 0 ziehen, damit der naechste
  -- Wander-Fallback wieder loggt: ein Scratch-Passant in Luft mit
  -- grossem dtime baut den Timer ab (Dort ist jedes Ziel frei).
  vm_last = nil
  local o_drain, e_drain = spawn_passant(900, 1, 900)
  passant_def.on_step(e_drain, 100)

  -- N1+N4: komplett verbaute 49x49-Umgebung (y=1,2 ueberall Wand).
  -- is_free_spot prueft nur Fuss/Kopf, kein Boden -> alles blockiert.
  local cells = {}
  for x = 176, 224 do
    for z = 176, 224 do
      cells[#cells + 1] = {x, 1, z}
      cells[#cells + 1] = {x, 2, z}
    end
  end
  build_cells(176, 176, 224, 224, cells)

  -- N1: wander_target-Fallback -> Log + Heimat als Ziel (Z138-143)
  local o1, e1 = spawn_passant(200, 1, 200)
  e1.check_timer = 999
  e1.stuck_timer = 0
  e1.target = nil
  local nlog1 = #log_lines
  passant_def.on_step(e1, 0.1)
  check("Passant Wander-Fallback: verbaut -> Log + Heimat-Ziel",
    log_contains("kein freies Wanderziel", nlog1 + 1)
      and e1.target ~= nil and e1.target.x == 200 and e1.target.z == 200,
    string.format("log=%s target=%s",
      tostring(log_contains("kein freies Wanderziel", nlog1 + 1)),
      tostring(e1.target)))

  -- N4: Ecke -> gedrehte Seite auch zu -> neues Wanderziel (Z314-315)
  local o4, e4 = spawn_passant(200, 1, 200)
  e4.check_timer = 999
  e4.stuck_timer = 0
  e4.block_log_timer = 999
  e4.target = {x = 200, y = 1, z = 206}
  passant_def.on_step(e4, 0.1)
  check("Passant Ecke: Front und Seite zu -> Wanderziel Heimat",
    e4.target ~= nil and e4.target.x == 200 and e4.target.z == 200,
    string.format("target=%s", tostring(e4.target)))

  -- N3: Wand vorn -> Debug-Log, Drehung, Seitliche frei -> Ziel seitlich
  build_cells(1995, 1995, 2010, 2010, {{2000, 1, 2001}, {2000, 2, 2001}})
  local o3, e3 = spawn_passant(2000, 1, 2000)
  e3.check_timer = 999
  e3.stuck_timer = 0
  e3.block_log_timer = 0
  e3.target = {x = 2000, y = 1, z = 2006}
  TagAgitator.config.debug = true
  local nlog3 = #log_lines
  passant_def.on_step(e3, 0.1)
  TagAgitator.config.debug = saved_debug
  check("Passant Wand: Block-Log + 90-Grad-Drehung + neues Seitenziel",
    log_contains("blockiert bei", nlog3 + 1)
      and e3.target ~= nil and e3.target.x == 2006 and e3.target.z == 2000,
    string.format("log=%s target=%s",
      tostring(log_contains("blockiert bei", nlog3 + 1)),
      tostring(e3.target)))

  -- Ab hier Luft-Welt (vm_last = nil): is_free_spot ueberall true.
  vm_last = nil

  -- N2: Ziel erreicht (dist < 0.5) -> neues Wanderziel (Z293-295)
  local o2, e2 = spawn_passant(300, 1, 300)
  e2.check_timer = 999
  e2.stuck_timer = 0
  e2.target = {x = 300.3, y = 1, z = 300}
  passant_def.on_step(e2, 0.1)
  check("Passant Ziel erreicht: neues ganzzahliges Wanderziel",
    e2.target ~= nil and e2.target.x == math.floor(e2.target.x)
      and e2.target.z == math.floor(e2.target.z)
      and not (e2.target.x == 300.3 and e2.target.z == 300),
    string.format("target=%s", tostring(e2.target)))

  -- N5: Stuck-Diagnose-Log (Z250-259)
  local o5, e5 = spawn_passant(400, 1, 400)
  e5.check_timer = 999
  e5.stuck_timer = 1.5
  e5.stuck_anchor = {x = 400, y = 1, z = 400}
  e5.still_log_timer = 0
  e5.target = {x = 410, y = 1, z = 400}
  TagAgitator.config.debug = true
  local nlog5 = #log_lines
  passant_def.on_step(e5, 0.1)
  TagAgitator.config.debug = saved_debug
  check("Passant Stuck: Diagnose-Log 'bewegt sich nicht'",
    log_contains("bewegt sich nicht", nlog5 + 1),
    tostring(log_contains("bewegt sich nicht", nlog5 + 1)))

  -- N6: alte Velocity 0 -> Stand-Animation (Z331-338)
  local o6, e6 = spawn_passant(500, 1, 500)
  e6.check_timer = 999
  e6.stuck_timer = 0
  e6.target = {x = 510, y = 1, z = 500}
  e6.anim = "walk"
  o6:set_velocity({x = 0, y = 0, z = 0})
  passant_def.on_step(e6, 0.1)
  check("Passant Animation: stehend -> anim 'stand'", e6.anim == "stand",
    tostring(e6.anim))

  -- N7: Debug-Spawn-Log (Z179-182)
  TagAgitator.config.debug = true
  local nlog7 = #log_lines
  local o7, e7 = spawn_passant(600, 1, 600)
  TagAgitator.config.debug = saved_debug
  check("Passant Spawn: Debug-Log 'Passant gespawnt bei'",
    log_contains("Passant gespawnt bei", nlog7 + 1),
    tostring(log_contains("Passant gespawnt bei", nlog7 + 1)))

  -- N8: spawn_civilians ohne Strassenpunkte (Z346-348)
  local old_civ = agitator_mapgen.civilian_spawns
  agitator_mapgen.civilian_spawns = function() return {} end
  local nlog8 = #log_lines
  local n8 = agitator_npcs.spawn_civilians(1, 3)
  agitator_mapgen.civilian_spawns = old_civ
  check("Passant spawn_civilians: keine Punkte -> 0 + Warnung",
    n8 == 0 and log_contains("keine Strassenpunkte", nlog8 + 1),
    string.format("n=%s log=%s", tostring(n8),
      tostring(log_contains("keine Strassenpunkte", nlog8 + 1))))

  -- N9: spawn_civilians Basis-Fallback (Z368-369): alle 8 Zufalls-
  -- kandidaten blockiert (math.random gepatcht auf +6/+6), Basis frei.
  local rows9 = {}
  for z = 0, 14 do
    local row = {}
    for x = 0, 14 do
      row[x + 1] = (x == 7 and z == 7) and "N" or "."
    end
    rows9[z + 1] = table.concat(row)
  end
  agitator_mapgen.LEVELS[98] = {
    map = {w = 15, h = 15, meta = {}, rows = rows9}}
  local origin9 = agitator_mapgen.level_origin(98)
  local base9 = agitator_mapgen.civilian_spawns(98)[1]
  local cells9 = {}
  for x = 0, 14 do
    for z = 0, 14 do
      cells9[#cells9 + 1] = {origin9.x + x, 0, origin9.z + z}
    end
  end
  cells9[#cells9 + 1] = {base9.x + 6, 1, base9.z + 6}
  cells9[#cells9 + 1] = {base9.x + 6, 2, base9.z + 6}
  local saved_vm9 = vm_last
  build_cells(origin9.x - 1, origin9.z - 1,
    origin9.x + 15, origin9.z + 15, cells9)
  local old_random = math.random
  math.random = function(a, b)
    if b ~= nil then
      if a == -6 and b == 6 then return 6 end
      return old_random(a, b)
    elseif a ~= nil then
      return old_random(a)
    else
      return old_random()
    end
  end
  local n9 = agitator_npcs.spawn_civilians(98, 1)
  math.random = old_random
  local o9 = objects_list[#objects_list]
  local p9 = o9 and o9:get_pos()
  check("Passant spawn_civilians: Kandidaten zu -> Spawn auf Basis",
    n9 == 1 and p9 ~= nil and p9.x == base9.x and p9.y == base9.y
      and p9.z == base9.z,
    string.format("n=%s pos=%s", tostring(n9), tostring(p9)))
  agitator_mapgen.LEVELS[98] = nil
  agitator_npcs.wander.reset_navigation(98)
  vm_last = saved_vm9

  -- N10: has_graffiti_near bei Storage nil -> false, happy bleibt false
  local o10, e10 = spawn_passant(650, 1, 650)
  e10.check_timer = 0.05
  e10.stuck_timer = 0
  e10.target = {x = 660, y = 1, z = 650}
  local saved_storage10 = TagAgitator.graffiti.storage
  TagAgitator.graffiti.storage = nil
  passant_def.on_step(e10, 0.1)
  TagAgitator.graffiti.storage = saved_storage10
  check("Passant Graffiti-Prädikat: Storage nil -> false, happy false",
    e10.happy == false, tostring(e10.happy))

  -- Aufraeumen
  TagAgitator.config.debug = saved_debug
  vm_last = saved_vm
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end
