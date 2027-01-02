-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  local mg = agitator_mapgen
  local saved_vm_fr = vm_last
  local rows_fr = {}
  for z = 0, 16 do
    local row = {}
    for x = 0, 16 do row[x + 1] = "." end
    rows_fr[z + 1] = table.concat(row)
  end
  local function put_fr(x, z, c)
    local row = rows_fr[z + 1]
    rows_fr[z + 1] = row:sub(1, x) .. c .. row:sub(x + 2)
  end
  for i = 0, 16 do
    put_fr(i, 0, "#")
    put_fr(i, 16, "#")
    put_fr(0, i, "#")
    put_fr(16, i, "#")
  end
  for z = 2, 4 do
    for x = 2, 8 do put_fr(x, z, "F") end
  end
  put_fr(8, 3, "S")
  put_fr(10, 10, "R")

  local function bau_fr(idx, skin)
    mg.LEVELS[idx] = { skin = skin,
      map = { w = 17, h = 17, meta = {}, rows = rows_fr } }
    local ret = mg.build_level(idx, function() end)
    local o = mg.level_origin(idx)
    local function nm(x, y, z)
      return minetest.get_node(vector.new(o.x + x, y, o.z + z)).name
    end
    local erg = {
      ret = ret,
      f_ground = nm(5, 0, 3), f_wall = nm(5, 7, 3),
      f_cornice = nm(6, 8, 2), f_roof = nm(5, 9, 3),
      f_air = nm(5, 10, 3), f_raised = nm(3, 10, 3),
      f_window = nm(6, 6, 2), s_gate = nm(8, 2, 3),
      r_ground = nm(10, 0, 10), r_shaft = nm(10, 16, 10),
      r_edge = nm(13, 1, 10), r_corner = nm(13, 1, 13),
      r_band = nm(10, 17, 10), r_cap = nm(10, 18, 10),
      r_rim = nm(14, 18, 10), r_out = nm(15, 18, 10),
      r_above = nm(10, 19, 10),
    }
    mg.LEVELS[idx] = nil
    return erg
  end
  local ind_fr = bau_fr(94, "industrie")
  local def_fr = bau_fr(93, nil)

  check("Issue #103: F baut Fabrikmaterialien und Sheddach",
    ind_fr.ret == true
      and ind_fr.f_ground == "agitator_nodes:concrete"
      and ind_fr.f_wall == "agitator_nodes:factory_wall"
      and ind_fr.f_cornice == "agitator_nodes:factory_wall"
      and ind_fr.f_roof == "agitator_nodes:roof_shed"
      and ind_fr.f_raised == "agitator_nodes:roof_shed"
      and ind_fr.s_gate == "agitator_nodes:gate_metal",
    string.format("ret=%s boden=%s wand=%s dach=%s tor=%s",
      tostring(ind_fr.ret), tostring(ind_fr.f_ground),
      tostring(ind_fr.f_wall), tostring(ind_fr.f_roof),
      tostring(ind_fr.s_gate)))

  check("Issue #103: F Default bleibt im Bestands-Material",
    def_fr.ret == true
      and def_fr.f_ground == "agitator_nodes:courtyard"
      and def_fr.f_wall == "agitator_nodes:wall_cream"
      and def_fr.f_cornice == "agitator_nodes:cornice"
      and def_fr.f_roof == "agitator_nodes:roof"
      and def_fr.f_raised == "agitator_nodes:roof"
      and def_fr.s_gate == "agitator_nodes:facade",
    string.format("ret=%s boden=%s wand=%s krans=%s dach=%s tor=%s",
      tostring(def_fr.ret), tostring(def_fr.f_ground),
      tostring(def_fr.f_wall), tostring(def_fr.f_cornice),
      tostring(def_fr.f_roof), tostring(def_fr.s_gate)))

  check("Issue #103: F Geometrie mit Fensterband und Dachstaffel",
    ind_fr.f_air == "air" and def_fr.f_air == "air"
      and ind_fr.f_window == "agitator_nodes:window"
      and def_fr.f_window == "agitator_nodes:window"
      and ind_fr.f_raised == "agitator_nodes:roof_shed"
      and def_fr.f_raised == "agitator_nodes:roof",
    string.format("luft=%s/%s fenster=%s/%s staffel=%s/%s",
      tostring(ind_fr.f_air), tostring(def_fr.f_air),
      tostring(ind_fr.f_window), tostring(def_fr.f_window),
      tostring(ind_fr.f_raised), tostring(def_fr.f_raised)))

  check("Issue #103: R baut runden Industrieschornstein",
    ind_fr.r_ground == "agitator_nodes:concrete"
      and ind_fr.r_shaft == "agitator_nodes:factory_wall"
      and ind_fr.r_edge == "agitator_nodes:factory_wall"
      and ind_fr.r_band == "agitator_nodes:asphalt"
      and ind_fr.r_cap == "agitator_nodes:asphalt"
      and ind_fr.r_rim == "agitator_nodes:factory_wall",
    string.format("boden=%s schaft=%s band=%s kappe=%s kranz=%s",
      tostring(ind_fr.r_ground), tostring(ind_fr.r_shaft),
      tostring(ind_fr.r_band), tostring(ind_fr.r_cap),
      tostring(ind_fr.r_rim)))

  check("Issue #103: R Default nutzt Bestands-Material",
    def_fr.r_ground == "agitator_nodes:courtyard"
      and def_fr.r_shaft == "agitator_nodes:rusticated"
      and def_fr.r_edge == "agitator_nodes:rusticated"
      and def_fr.r_band == "agitator_nodes:asphalt"
      and def_fr.r_cap == "agitator_nodes:asphalt"
      and def_fr.r_rim == "agitator_nodes:cornice",
    string.format("boden=%s schaft=%s band=%s kappe=%s kranz=%s",
      tostring(def_fr.r_ground), tostring(def_fr.r_shaft),
      tostring(def_fr.r_band), tostring(def_fr.r_cap),
      tostring(def_fr.r_rim)))

  check("Issue #103: R Kreisform und Hoehenlimit",
    ind_fr.r_corner == "air" and def_fr.r_corner == "air"
      and ind_fr.r_out == "air" and def_fr.r_out == "air"
      and ind_fr.r_above == "air" and def_fr.r_above == "air"
      and ind_fr.r_edge == "agitator_nodes:factory_wall"
      and def_fr.r_edge == "agitator_nodes:rusticated",
    string.format("ecke=%s/%s ausserhalb=%s/%s darueber=%s/%s",
      tostring(ind_fr.r_corner), tostring(def_fr.r_corner),
      tostring(ind_fr.r_out), tostring(def_fr.r_out),
      tostring(ind_fr.r_above), tostring(def_fr.r_above)))

  vm_last = saved_vm_fr
end

do
  local mg = agitator_mapgen
  local saved_vm_actual = vm_last
  local cfg1 = mg.LEVELS[1]
  check("Issue #103: Levelreihenfolge und Tutorial-Meta",
    cfg1.time_limit == 480 and cfg1.required_symbols == 3
      and cfg1.cops == 3 and cfg1.civilians == 6
      and cfg1.skin == "industrie" and cfg1.police_speed == 1.8
      and mg.LEVELS[2].time_limit == 300
      and mg.LEVELS[3].time_limit == 360
      and mg.LEVELS[4].time_limit == 420
      and mg.LEVELS[4].tageszeit == 0.95,
    string.format("L1=%d/%s/%.1f L2=%d L3=%d L4=%d/%.2f",
      cfg1.time_limit, tostring(cfg1.skin), cfg1.police_speed,
      mg.LEVELS[2].time_limit, mg.LEVELS[3].time_limit,
      mg.LEVELS[4].time_limit, mg.LEVELS[4].tageszeit))

  mg.build_level(1, function() end)
  local origin_actual = mg.level_origin(1)
  local function nm_actual(x, y, z)
    return minetest.get_node(vector.new(
      origin_actual.x + x, y, origin_actual.z + z)).name
  end
  local points_actual = mg.street_points(1)
  local first_actual = points_actual[1]
  check("Issue #103: Streetpoint-Fallback und Marker am echten Level",
    #points_actual > 0 and first_actual ~= nil
      and minetest.get_node(vector.new(first_actual.x, 0, first_actual.z)).name
        == "agitator_nodes:asphalt"
      and #mg.cop_spawns(1) == 3 and #mg.civilian_spawns(1) == 6,
    string.format("points=%d first=%s cops=%d passanten=%d",
      #points_actual, tostring(first_actual and minetest.pos_to_string(first_actual)),
      #mg.cop_spawns(1), #mg.civilian_spawns(1)))

  check("Issue #103: Grosse Fabrikhalle ist 10 Nodes hoch und hohl",
    nm_actual(64, 10, 47) == "agitator_nodes:factory_wall"
      and nm_actual(64, 10, 60) == "air"
      and nm_actual(112, 7, 60) == "agitator_nodes:factory_wall"
      and nm_actual(64, 11, 60) == "agitator_nodes:roof_shed"
      and nm_actual(64, 12, 60) == "air",
    string.format("wand=%s innen=%s dach=%s darueber=%s",
      tostring(nm_actual(64, 10, 47)), tostring(nm_actual(64, 10, 60)),
      tostring(nm_actual(64, 11, 60)), tostring(nm_actual(64, 12, 60))))

  check("Issue #103: Schornstein am echten Level bis Node 18",
    nm_actual(64, 16, 20) == "agitator_nodes:factory_wall"
      and nm_actual(64, 17, 20) == "agitator_nodes:asphalt"
      and nm_actual(64, 18, 20) == "agitator_nodes:asphalt"
      and nm_actual(68, 18, 20) == "agitator_nodes:factory_wall"
      and nm_actual(64, 19, 20) == "air",
    string.format("y16=%s y17=%s y18=%s rim=%s y19=%s",
      tostring(nm_actual(64, 16, 20)), tostring(nm_actual(64, 17, 20)),
      tostring(nm_actual(64, 18, 20)), tostring(nm_actual(68, 18, 20)),
      tostring(nm_actual(64, 19, 20))))

  local gates_actual = true
  for _, pos in ipairs({{64, 74, 60, 74}, {22, 60, 22, 64}, {80, 47, 84, 47}}) do
    for y = 1, 4 do
      if nm_actual(pos[1], y, pos[2]) ~= "agitator_nodes:gate_metal"
        or nm_actual(pos[3], y, pos[4]) ~= "agitator_nodes:gate_metal" then
        gates_actual = false
      end
    end
  end
  check("Issue #103: Hallentor-Rahmen beidseitig ab Boden mit finaler Textur",
    gates_actual, tostring(gates_actual))

  vm_last = saved_vm_actual
end

do
  local mg = agitator_mapgen
  local saved_vm_shift = vm_last
  local saved_players_shift = players_list
  local saved_objects_shift = #objects_list
  local saved_painter_speed = TagAgitator.config.painter_speed

  mg.build_level(3, function() end)
  local origin_shift = mg.level_origin(3)
  local function node_shift(x, y, z)
    return minetest.get_node(vector.new(
      origin_shift.x + x, y, origin_shift.z + z)).name
  end
  check("Issue #103: Haus-Tuer und Pflasterweg am Marktviertel",
    node_shift(22, 1, 29) == "air"
      and node_shift(22, 2, 29) == "air"
      and node_shift(22, 0, 30) == "agitator_nodes:cobble"
      and node_shift(22, 0, 31) == "agitator_nodes:cobble",
    string.format("tuer=%s/%s weg=%s/%s",
      node_shift(22, 1, 29), node_shift(22, 2, 29),
      node_shift(22, 0, 30), node_shift(22, 0, 31)))

  local cobble_shift
  for id, name in pairs(cid_name) do
    if name == "agitator_nodes:cobble" then cobble_shift = id end
  end
  local vm_shift = minetest.get_voxel_manip(
    {x=5980, y=0, z=5980}, {x=6120, y=4, z=6120})
  local emin_shift, emax_shift = vm_shift:get_emerged_area()
  local data_shift = vm_shift:get_data()
  local w_shift = emax_shift.x - emin_shift.x + 1
  local h_shift = emax_shift.y - emin_shift.y + 1
  local function set_shift(x, y, z, cid)
    data_shift[(z - emin_shift.z) * w_shift * h_shift
      + (y - emin_shift.y) * w_shift + (x - emin_shift.x) + 1] = cid
  end
  for x = 5980, 6120 do
    for z = 5980, 6120 do
      set_shift(x, 0, z, cobble_shift)
    end
  end
  set_shift(6000, 1, 6001, cobble_shift)
  set_shift(6000, 2, 6001, cobble_shift)
  vm_shift:set_data(data_shift)
  vm_shift:write_to_map()

  TagAgitator.config.painter_speed = 1.6
  local key_shift = minetest.pos_to_string(vector.new(6000, 1, 6001))
  TagAgitator.graffiti.storage[key_shift] = {
    pos = vector.new(6000, 1, 6001), dir = vector.new(0, 0, 1),
  }
  local painter_object_shift = minetest.add_entity(
    {x=6000, y=1, z=6000}, "agitator_tag:painter", key_shift)
  local painter_shift = painter_object_shift:get_luaentity()
  registered_entities["agitator_tag:painter"].on_step(painter_shift, 0.5)
  local painter_pos_shift = painter_object_shift:get_pos()
  check("Issue #103: Maler weicht seitlich aus",
    math.abs(painter_pos_shift.x - 5999.2) < 0.001
      and math.abs(painter_pos_shift.z - 6000) < 0.001,
    string.format("pos=%.3f,%.3f", painter_pos_shift.x, painter_pos_shift.z))
  TagAgitator.graffiti.storage[key_shift] = nil
  TagAgitator.painter.clear_summon(key_shift)

  players_list = {}
  local cop_shift = make_player("copshift", {x=6100, y=1, z=6100})
  local state_shift = {ai = {
    state = "patrol", yaw = 0, wp_index = 1,
    waypoints = {vector.new(6100, 1, 6100), vector.new(6100, 1, 6110)},
    lost_timer = 0, suspicion_timer = 0, target_name = nil,
    last_known = nil, target = nil, target_age = 0,
  }}
  TagAgitator.cop_ai.ai_step(cop_shift, state_shift, 0.1)
  local cop_pos_shift = cop_shift:get_pos()
  check("Issue #103: Cop-Wegpunktwechsel bei Nulldistanz",
    state_shift.ai.wp_index == 2
      and math.abs(cop_pos_shift.x - 6100) < 0.001
      and math.abs(cop_pos_shift.z - 6100) < 0.001,
    string.format("index=%d pos=%.3f,%.3f", state_shift.ai.wp_index,
      cop_pos_shift.x, cop_pos_shift.z))

  for i = #objects_list, saved_objects_shift + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  players_list = saved_players_shift
  TagAgitator.config.painter_speed = saved_painter_speed
  vm_last = saved_vm_shift
end
