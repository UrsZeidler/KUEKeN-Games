-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 4a: Maler (painter.lua) — Branch-Tiefe fuer das
  -- zweitschwaechste Modul (89 % Zeilen). Abgedeckt: find_path-Grenzen
  -- (Box-Groesse Z96, unerreichbares Ziel Z121), summon_near-Guards
  -- (kein Symbol Z433, Spawn-Fehler Z442, keine Route Z457 + Direktlauf
  -- Z366), Maler-Lebenszyklus (TIMEOUT-Uebermalung Z318, Rueckweg ohne
  -- Heimat Z275, Symbol weg Z292, Route-Neuberechnung bei Blockade Z341,
  -- erschoepfte Route Z354, beidseitig blockiert Z200) und die Config-
  -- Defaults (call_radius Z25, walk_speed Z33, paint_time Z41).
  -- Weisse Box wo noetig (Entity-Felder via get_luaentity), Welten als
  -- eigene VMs; vm_last und Config werden restauriert.
  local painter_def = registered_entities["agitator_tag:painter"]
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  local saved_call_radius = TagAgitator.config.painter_call_radius
  local saved_speed = TagAgitator.config.painter_speed
  local saved_paint_time = TagAgitator.config.painter_paint_time
  TagAgitator.graffiti.clear_all()

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end

  -- Welt mit Boden (y=0) und optional zusaetzlichen Wandzellen {x,y,z}.
  local function build_world(x0, z0, x1, z1, walls)
    local vm = minetest.get_voxel_manip({x=x0, y=0, z=z0}, {x=x1, y=4, z=z1})
    local emin, emax = vm:get_emerged_area()
    local data = vm:get_data()
    local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
    local function set_cid(x, y, z, cid)
      data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
    end
    for x = x0, x1 do
      for z = z0, z1 do
        set_cid(x, 0, z, cobble)
      end
    end
    for _, w in ipairs(walls or {}) do
      set_cid(w[1], w[2], w[3], cobble)
    end
    vm:set_data(data)
    vm:write_to_map()
  end

  local function wall2(walls, x, z)
    walls[#walls + 1] = {x, 1, z}
    walls[#walls + 1] = {x, 2, z}
  end

  local function put_symbol(key, x, y, z, dx, dz)
    TagAgitator.graffiti.clear_all()
    TagAgitator.graffiti.storage[key] = {
      pos = { x = x, y = y, z = z },
      dir = { x = dx, y = 0, z = dz },
    }
  end

  local function spawn_painter(key, x, y, z)
    local o = minetest.add_entity({x=x, y=y, z=z}, "agitator_tag:painter", key)
    return o, o and o:get_luaentity()
  end

  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end

  local function flat_dist(a, b)
    return vector.distance(vector.new(a.x, 0, a.z), vector.new(b.x, 0, b.z))
  end

  -- S1: find_path Box-Groessengrenze (Z95-96) mit Kontrollee (kleine Box ok)
  build_world(-5, -5, 105, 105)
  local far = TagAgitator.painter.find_path({x=0, y=1, z=0}, {x=100, y=1, z=100})
  local near = TagAgitator.painter.find_path({x=0, y=1, z=0}, {x=10, y=1, z=0})
  check("Maler find_path: Box > 80x80 liefert nil, kleine Box Route",
    far == nil and near ~= nil,
    string.format("far=%s near=%s", tostring(far), tostring(near ~= nil)))

  -- S2: find_path bei ummauertem Ziel (Z120-121) mit Kontrolle
  local walls2 = {}
  for _, c in ipairs({{209, 210}, {211, 210}, {210, 209}, {210, 211}}) do
    wall2(walls2, c[1], c[2])
  end
  build_world(195, 195, 225, 225, walls2)
  local blocked = TagAgitator.painter.find_path({x=200, y=1, z=200},
    {x=210, y=1, z=210})
  local open = TagAgitator.painter.find_path({x=200, y=1, z=200},
    {x=205, y=1, z=200})
  check("Maler find_path: ummauertes Ziel nicht erreichbar (nil)",
    blocked == nil and open ~= nil,
    string.format("blocked=%s open=%s", tostring(blocked), tostring(open ~= nil)))

  -- S3: summon_near ohne Symbol im Radius (Z432-433)
  TagAgitator.graffiti.clear_all()
  local r3 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  check("Maler summon_near: ohne Symbol im Radius false", r3 == false,
    tostring(r3))

  -- S4: summon_near bei Spawn-Fehler (Z439-443)
  build_world(270, 270, 330, 330)
  put_symbol("k4", 300, 1, 300, 1, 0)
  local old_add = minetest.add_entity
  minetest.add_entity = function() return nil end
  local r4 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  minetest.add_entity = old_add
  check("Maler summon_near: Spawn-Fehler raeumt Beauftragung ab",
    r4 == false and TagAgitator.painter.is_summoned("k4") == false,
    string.format("r=%s summoned=%s", tostring(r4),
      tostring(TagAgitator.painter.is_summoned("k4"))))

  -- S5: summon_near ohne Route -> Log + Direktlauf (Z456-460, Z365-366)
  local walls5 = {}
  for _, c in ipairs({{300, 300}, {302, 300}, {301, 299}, {301, 301}}) do
    wall2(walls5, c[1], c[2])
  end
  build_world(270, 270, 330, 330, walls5)
  put_symbol("k5", 300, 1, 300, 1, 0)
  local nlog5 = #log_lines
  local r5 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  local o5 = objects_list[#objects_list]
  local e5 = o5 and o5:get_luaentity()
  check("Maler summon_near: keine Route -> Log, route nil, summoned",
    r5 == true and log_contains("keine Route", nlog5 + 1)
      and e5 ~= nil and e5.route == nil
      and TagAgitator.painter.is_summoned("k5"),
    string.format("r=%s log=%s route=%s", tostring(r5),
      tostring(log_contains("keine Route", nlog5 + 1)),
      tostring(e5 and e5.route)))
  local t5 = vector.new(301, 1, 300)
  local d5a = flat_dist(o5:get_pos(), t5)
  painter_def.on_step(e5, 0.1)
  local d5b = flat_dist(o5:get_pos(), t5)
  check("Maler ohne Route: walk_step laeuft direkt aufs Ziel zu",
    d5b < d5a, string.format("d=%.2f -> %.2f", d5a, d5b))

  -- S6: TIMEOUT-Uebermalung aus der Entfernung (Z317-320)
  build_world(395, 395, 425, 425)
  put_symbol("k6", 410, 1, 410, 1, 0)
  local o6, e6 = spawn_painter("k6", 400, 1, 400)
  e6.age = 61
  local nlog6 = #log_lines
  painter_def.on_step(e6, 0.1)
  check("Maler TIMEOUT: uebertuencht aus der Entfernung, geht zurueck",
    TagAgitator.graffiti.storage["k6"] == nil and e6.leaving == true
      and log_contains("fertig, geht zurueck", nlog6 + 1),
    string.format("storage=%s leaving=%s log=%s",
      tostring(TagAgitator.graffiti.storage["k6"]), tostring(e6.leaving),
      tostring(log_contains("fertig, geht zurueck", nlog6 + 1))))

  -- S7: Rueckweg ohne Spawnpunkt -> entfernen (Z273-276)
  local o7, e7 = spawn_painter("k7", 400, 1, 400)
  e7.leaving = true
  e7.spawn_pos = nil
  e7.leave_age = 0
  painter_def.on_step(e7, 0.1)
  check("Maler Rueckweg: ohne Heimat entfernt er sich", o7.removed == true,
    tostring(o7.removed))

  -- S8: Symbol inzwischen weg -> Beauftragung aufloesen + entfernen (Z288-294)
  build_world(270, 270, 330, 330)
  put_symbol("k8", 300, 1, 300, 1, 0)
  local r8 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  local o8 = objects_list[#objects_list]
  local e8 = o8 and o8:get_luaentity()
  local summoned8 = TagAgitator.painter.is_summoned("k8")
  TagAgitator.graffiti.clear_all()
  painter_def.on_step(e8, 0.1)
  check("Maler: Symbol weg -> summoned aufgeloest, Entity entfernt",
    r8 == true and summoned8 and o8.removed == true
      and TagAgitator.painter.is_summoned("k8") == false,
    string.format("r=%s summoned=%s removed=%s now=%s", tostring(r8),
      tostring(summoned8), tostring(o8.removed),
      tostring(TagAgitator.painter.is_summoned("k8"))))

  -- S9: blockiert >= 3 s -> Route neu berechnen (Z338-344)
  build_world(470, 470, 530, 530)
  put_symbol("k9", 500, 1, 500, 1, 0)
  local r9 = TagAgitator.painter.summon_near({x=500, y=1, z=500})
  local o9 = objects_list[#objects_list]
  local e9 = o9 and o9:get_luaentity()
  -- Unbedingter Check (Review-Erkenntnis aus Refactoring PR painter_path:
  -- der aeltere Check "Maler: Route wird abgelaufen" laeuft nur
  -- `if painter and painter.route` und waere bei kaputter
  -- Route-Vorberechnung still uebersprungen worden):
  local route9_initial = e9 and e9.route
  check("Maler summon_near: Route bei Beauftragung vorausberechnet",
    r9 == true and route9_initial ~= nil and #route9_initial >= 1,
    string.format("r=%s route=%s", tostring(r9),
      tostring(route9_initial and #route9_initial)))
  e9.route = nil
  e9.blocked_time = 2.95
  e9.last_walk_pos = o9:get_pos()
  painter_def.on_step(e9, 0.1)
  check("Maler blockiert >= 3 s: Route neu berechnet",
    r9 == true and e9.blocked_time == 0 and e9.route ~= nil
      and e9.route_index == 1,
    string.format("r=%s blocked=%.2f route=%s idx=%s", tostring(r9),
      e9.blocked_time, tostring(e9.route ~= nil), tostring(e9.route_index)))

  -- S10: Route erschoepft -> direkt aufs Ziel (Z352-354)
  e9.route_index = 99
  local t9 = vector.new(501, 1, 500)
  local d9a = flat_dist(o9:get_pos(), t9)
  painter_def.on_step(e9, 0.1)
  local d9b = flat_dist(o9:get_pos(), t9)
  check("Maler Route erschoepft: walk_step direkt aufs Ziel", d9b < d9a,
    string.format("d=%.2f -> %.2f", d9a, d9b))

  -- S11: walk_step beidseitig blockiert -> Stand-Animation (Z186-201)
  build_world(595, 595, 615, 615, {{600, 1, 600}, {600, 2, 600}})
  put_symbol("k11", 600, 1, 610, 0, 1)
  local o11, e11 = spawn_painter("k11", 600, 1, 600)
  e11.anim_name = "walk"
  local p11a = o11:get_pos()
  painter_def.on_step(e11, 0.1)
  local p11b = o11:get_pos()
  check("Maler walk_step beidseitig blockiert: Stand, Position hält",
    e11.anim_name == "stand" and p11b.x == p11a.x and p11b.z == p11a.z,
    string.format("anim=%s pos=%.2f,%.2f -> %.2f,%.2f", tostring(e11.anim_name),
      p11a.x, p11a.z, p11b.x, p11b.z))

  -- S12a: paint_time Config-Default (Z38-44)
  build_world(695, 695, 715, 715)
  put_symbol("k12a", 705, 1, 705, 1, 0)
  local o12a, e12a = spawn_painter("k12a", 706, 1, 705)
  TagAgitator.config.painter_paint_time = 0
  painter_def.on_step(e12a, 0.1)
  TagAgitator.config.painter_paint_time = saved_paint_time
  check("Maler Config: paint_time 0 -> Default 20 s", e12a.painting == 20,
    tostring(e12a.painting))

  -- S12b: walk_speed Config-Default (Z30-36)
  build_world(695, 695, 715, 715)
  put_symbol("k12b", 705, 1, 705, 1, 0)
  local o12b, e12b = spawn_painter("k12b", 700, 1, 705)
  TagAgitator.config.painter_speed = 0
  local p12a = o12b:get_pos()
  painter_def.on_step(e12b, 0.1)
  local p12b = o12b:get_pos()
  TagAgitator.config.painter_speed = saved_speed
  local moved12 = flat_dist(p12a, p12b)
  check("Maler Config: speed 0 -> Default 1.6 (Schritt 0.16)",
    math.abs(moved12 - 0.16) < 0.001, string.format("moved=%.3f", moved12))

  -- S12c: call_radius Config-Default (Z22-28)
  build_world(770, 770, 830, 830)
  put_symbol("k12c", 800, 1, 800, 1, 0)
  TagAgitator.config.painter_call_radius = 0
  local r12c = TagAgitator.painter.summon_near({x=802.5, y=1, z=800})
  TagAgitator.config.painter_call_radius = saved_call_radius
  check("Maler Config: call_radius 0 -> Default 3.0 (Summon bei 2.5)",
    r12c == true and TagAgitator.painter.is_summoned("k12c"),
    string.format("r=%s summoned=%s", tostring(r12c),
      tostring(TagAgitator.painter.is_summoned("k12c"))))

  -- S13: summon_near ohne freien Spawnpunkt (Luft-Welt, kein Boden ->
  -- free_spot ueberall false) -> find_spawn_pos nil (Z410) + false (Z437)
  vm_last = nil
  put_symbol("k13", 300, 1, 300, 1, 0)
  local r13 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  check("Maler summon_near: kein Spawnpunkt (Luft) -> false",
    r13 == false and TagAgitator.painter.is_summoned("k13") == false,
    string.format("r=%s summoned=%s", tostring(r13),
      tostring(TagAgitator.painter.is_summoned("k13"))))

  -- S14: summon_near bei fehlendem Storage (Load-Order-Guard Z419)
  local saved_storage = TagAgitator.graffiti.storage
  TagAgitator.graffiti.storage = nil
  local r14 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  TagAgitator.graffiti.storage = saved_storage
  check("Maler summon_near: Storage nil -> false", r14 == false,
    tostring(r14))

  -- Aufraeumen
  for _, k in ipairs({"k4", "k5", "k6", "k7", "k8", "k9", "k11",
      "k12a", "k12b", "k12c", "k13"}) do
    TagAgitator.painter.clear_summon(k)
  end
  TagAgitator.graffiti.clear_all()
  TagAgitator.config.painter_call_radius = saved_call_radius
  TagAgitator.config.painter_speed = saved_speed
  TagAgitator.config.painter_paint_time = saved_paint_time
  vm_last = saved_vm
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end
