-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 2b: RETURN-Zustand (return_step, police.lua:684, wurde
  -- nie aufgerufen). Gleiche Testwelt wie Batch 2a (vm_last steht noch).
  local police_def = registered_entities["tag_agitator:police"]
  local saved_players = players_list
  local saved_objects_n = #objects_list
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  -- G1: Verhaftung im Chase -> enter_return -> RETURN; der naechste
  -- on_step laeuft return_step und bewegt mit Patrouillen-Tempo.
  local vic = make_player("returnvic", {x=5, y=1, z=6})
  vic:set_hp(20)
  players_list = {vic}
  players_by_name["returnvic"] = vic
  local old_spawn = TagAgitator.config.spawn_pos
  TagAgitator.config.spawn_pos = {x=2, y=1, z=2}
  local o1 = minetest.add_entity({x=5, y=1, z=5}, "tag_agitator:police")
  local e1 = o1 and o1:get_luaentity()
  if e1 then
    e1.waypoints = {vector.new(9, 1, 9)}
    e1.waypoint_index = 1
    e1.state = "CHASE"
    e1.target = vic
    e1.last_known = vic:get_pos()
    police_def.on_step(e1, 0.2)  -- Sicht + Distanz < 1.5 -> Verhaftung
    check("Return: Verhaftung im Chase schaltet auf RETURN",
      TagAgitator.captured.is_captured("returnvic") and e1.state == "RETURN",
      string.format("captured=%s state=%s",
        tostring(TagAgitator.captured.is_captured("returnvic")),
        tostring(e1.state)))
    police_def.on_step(e1, 0.2)  -- return_step: Rueckweg zum Wegpunkt
    local vel = o1.vel or {x=0, y=0, z=0}
    local mag = math.sqrt(vel.x ^ 2 + vel.z ^ 2)
    check("Return: return_step laeuft mit Patrouillen-Tempo zum Wegpunkt",
      e1.state == "RETURN" and math.abs(mag - patrol_speed) < 0.01
        and vel.x > 0 and vel.z > 0,
      string.format("state=%s vel=%.2f,%.2f mag=%.2f speed=%.2f",
        tostring(e1.state), vel.x, vel.z, mag, patrol_speed))
    o1:remove()
  else
    check("Return: Verhaftung im Chase schaltet auf RETURN", false, "kein Entity")
    check("Return: return_step laeuft mit Patrouillen-Tempo zum Wegpunkt",
      false, "kein Entity")
  end
  TagAgitator.captured.release(vic, "time")
  TagAgitator.config.spawn_pos = old_spawn
  players_list = {}
  players_by_name["returnvic"] = nil

  -- G2: Wegpunkt erreicht (Distanz < 1.0) -> zurueck zu PATROL.
  local o2 = minetest.add_entity({x=5, y=1, z=8.6}, "tag_agitator:police")
  local e2 = o2 and o2:get_luaentity()
  if e2 then
    e2.waypoints = {vector.new(5, 1, 9)}
    e2.waypoint_index = 1
    e2.state = "RETURN"
    police_def.on_step(e2, 0.2)
    check("Return: Wegpunkt erreicht -> zurueck zu PATROL",
      e2.state == "PATROL", tostring(e2.state))
    o2:remove()
  else
    check("Return: Wegpunkt erreicht -> zurueck zu PATROL", false, "kein Entity")
  end
  players_list = saved_players
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Dead-Code-Bereinigung: remove_near (ohne Produktions-Aufrufer) und
  -- get_staticdata (engine-tot bei static_save=false) sind entfernt.
  -- Uebrig bleibt der AKTIVE Staticdata-Pfad: der Spawn uebergibt
  -- "x,y,z" als drittes add_entity-Argument (agitator_npcs/init.lua),
  -- on_activate parst daraus home_origin. Der Test fuettert genau
  -- dieses Format literal (statt frueher per Roundtrip ueber das
  -- entfernte get_staticdata). Entity-Callbacks haengt der Stub nicht
  -- an das Entity, sondern ruft sie ueber die registrierte Def auf.
  local saved_objects_n = #objects_list
  local p4 = minetest.add_entity({x=9, y=1, z=9}, "agitator_npcs:passant",
    "10,1,10")
  local e4 = p4 and p4:get_luaentity()
  check("NPC: on_activate stellt home_origin aus Staticdata wieder her",
    e4 ~= nil and e4.home_origin ~= nil and e4.home_origin.x == 10
      and e4.home_origin.y == 1 and e4.home_origin.z == 10,
    tostring(e4 and e4.home_origin
      and (e4.home_origin.x .. "," .. e4.home_origin.y .. ","
        .. e4.home_origin.z) or "keiner"))
  -- Ohne Staticdata (frischer Spawn ohne Heimat-Angabe) faellt
  -- home_origin auf die Spawn-Position zurueck.
  local p5 = minetest.add_entity({x=4, y=1, z=4}, "agitator_npcs:passant")
  local e5 = p5 and p5:get_luaentity()
  check("NPC: on_activate ohne Staticdata nutzt Spawn-Position als Heimat",
    e5 ~= nil and e5.home_origin ~= nil and e5.home_origin.x == 4
      and e5.home_origin.z == 4,
    tostring(e5 and e5.home_origin
      and (e5.home_origin.x .. "," .. e5.home_origin.z) or "keiner"))
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Coverage Batch 3a: Polizei-Bewegung — check_path-Zweige (police.lua:
  -- Step-up "free" Z353, Wasser auf Fuss-Zelle Z356, Wasser unter dem Loch
  -- Z361, Wand auf Kopfhoehe Z365), move_towards-Fruehausstieg Z403,
  -- avoid_side-Wechsel Z418, Suche an der letzten Position (search_step)
  -- sowie RETURN ohne Wegpunkte Z688 und CHASE ohne Ziel Z624.
  -- Eigene Testwelt mit registriertem Wasser-Node; vm_last wird ersetzt
  -- (der nachfolgende Batch-1e-Block liest keine Nodes).
  local police_def = registered_entities["tag_agitator:police"]
  local saved_players = players_list
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  players_list = {}  -- keine Spieler: keine Sichtung, reine Bewegung
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  minetest.register_node("test:water",
    { walkable = false, liquidtype = "source" })
  local water = minetest.get_content_id("test:water")
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=0, y=0, z=0}, {x=30, y=5, z=12})
  local emin, emax = vm:get_emerged_area()
  local data = vm:get_data()
  local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
  local function set_cid(x, y, z, cid)
    data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
  end
  -- Szenario-Zellen: Cop steht bei (x,1,5), Ziel +Z, Frontzelle (x,1,6)
  set_cid(5, 1, 6, cobble)    -- 1: Stufe nur auf Fusshoehe (Kopf frei)
  set_cid(10, 1, 6, water)    -- 2: Wasser auf der Fuss-Zelle
  set_cid(15, 0, 6, water)    -- 3: Wasser unter dem Loch vor dem Cop
  set_cid(20, 2, 6, cobble)   -- 4: Wand nur auf Kopfhoehe
  set_cid(25, 1, 6, cobble)   -- 5: volle Wand front (Fuss + Kopf)
  set_cid(25, 2, 6, cobble)
  vm:set_data(data)
  vm:write_to_map()

  local function spawn_cop(x, z)
    local o = minetest.add_entity({x=x, y=1, z=z}, "tag_agitator:police")
    local e = o and o:get_luaentity()
    if e then
      e.waypoints = {vector.new(x, 1, z + 4)}
      e.waypoint_index = 1
      e.state = "PATROL"
      e.female = false
    end
    return o, e
  end
  local function trim_objects()
    for i = #objects_list, saved_objects_n + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
  end

  -- 1: Step-up — Fuss-Zelle begehbar, Kopf frei -> "free", geradeaus
  local o1, e1 = spawn_cop(5, 5)
  if e1 then
    police_def.on_step(e1, 0.2)
    local vel = o1.vel or {x=0, y=0, z=0}
    check("Police check_path: 1-Node-Stufe gilt als frei (Step-up)",
      math.abs(vel.z - patrol_speed) < 0.01 and math.abs(vel.x) < 0.01,
      string.format("vel=%.2f,%.2f speed=%.2f", vel.x, vel.z, patrol_speed))
  else
    check("Police check_path: 1-Node-Stufe gilt als frei (Step-up)",
      false, "kein Entity")
  end
  trim_objects()

  -- 2: Wasser auf der Fuss-Zelle -> blockiert, Ausweichen nach rechts (+X)
  local o2, e2 = spawn_cop(10, 5)
  if e2 then
    police_def.on_step(e2, 0.2)
    local vel = o2.vel or {x=0, y=0, z=0}
    check("Police check_path: Wasser auf Fuss-Zelle blockiert (Ausweichen)",
      math.abs(vel.x - patrol_speed) < 0.01 and math.abs(vel.z) < 0.01
        and e2.detour ~= nil,
      string.format("vel=%.2f,%.2f detour=%s", vel.x, vel.z,
        tostring(e2.detour)))
  else
    check("Police check_path: Wasser auf Fuss-Zelle blockiert (Ausweichen)",
      false, "kein Entity")
  end
  trim_objects()

  -- 3: Wasser unter dem Loch vor dem Cop -> blockiert, Ausweichen
  local o3, e3 = spawn_cop(15, 5)
  if e3 then
    police_def.on_step(e3, 0.2)
    local vel = o3.vel or {x=0, y=0, z=0}
    check("Police check_path: Wasser unter dem Loch blockiert (Ausweichen)",
      math.abs(vel.x - patrol_speed) < 0.01 and math.abs(vel.z) < 0.01,
      string.format("vel=%.2f,%.2f", vel.x, vel.z))
  else
    check("Police check_path: Wasser unter dem Loch blockiert (Ausweichen)",
      false, "kein Entity")
  end
  trim_objects()

  -- 4: Wand nur auf Kopfhoehe -> blockiert, Ausweichen
  local o4, e4 = spawn_cop(20, 5)
  if e4 then
    police_def.on_step(e4, 0.2)
    local vel = o4.vel or {x=0, y=0, z=0}
    check("Police check_path: Wand auf Kopfhoehe blockiert (Ausweichen)",
      math.abs(vel.x - patrol_speed) < 0.01 and math.abs(vel.z) < 0.01,
      string.format("vel=%.2f,%.2f", vel.x, vel.z))
  else
    check("Police check_path: Wand auf Kopfhoehe blockiert (Ausweichen)",
      false, "kein Entity")
  end
  trim_objects()

  -- 5: avoid_side-Wechsel bei erneutem Blockieren (blocked_cool laeuft)
  local o5, e5 = spawn_cop(25, 5)
  if e5 then
    e5.blocked_cool = 1.0
    e5.avoid_side = "left"
    police_def.on_step(e5, 0.2)
    local vel = o5.vel or {x=0, y=0, z=0}
    check("Police move_towards: blockierte Seite wechselt bei Cooldown",
      e5.avoid_side == "right" and math.abs(vel.x - patrol_speed) < 0.01,
      string.format("side=%s vel=%.2f,%.2f", tostring(e5.avoid_side),
        vel.x, vel.z))
  else
    check("Police move_towards: blockierte Seite wechselt bei Cooldown",
      false, "kein Entity")
  end
  trim_objects()

  -- 6: Suche an der letzten bekannten Position (search_step) mit
  -- Patrouillen-Tempo; danach Fruehausstieg bei erreichtem Suchziel.
  local o6, e6 = spawn_cop(8, 9)
  if e6 then
    e6.waypoints = nil
    e6.state = "CHASE"
    e6.target = nil
    e6.last_known = vector.new(8, 1, 10)  -- Distanz 1.0 <= SEARCH_STAND_DIST
    e6.lost_timer = 0
    e6.call_cd = 10
    police_def.on_step(e6, 0.2)
    local vel = o6.vel or {x=0, y=0, z=0}
    local mag = math.sqrt(vel.x ^ 2 + vel.z ^ 2)
    check("Police Suche: CHASE ohne Sicht sucht mit Patrouillen-Tempo",
      e6.searching == true and e6.search_target ~= nil
        and math.abs(mag - patrol_speed) < 0.01,
      string.format("searching=%s mag=%.2f patrol=%.2f",
        tostring(e6.searching), mag, patrol_speed))
    -- Suchziel auf die eigene Position legen -> Fruehausstieg (Dist < 0.1)
    -- nullt die Geschwindigkeit, ZielReach-<0.5 raeumt das Suchziel ab.
    e6.search_target = vector.new(8, 1, 9)
    e6.search_repick = 3.0
    o6.vel = {x=1, y=-5, z=1}
    police_def.on_step(e6, 0.2)
    local vel2 = o6.vel or {x=0, y=0, z=0}
    check("Police move_towards: Ziel erreicht (<0.1) nullt die Geschwindigkeit",
      math.abs(vel2.x) < 0.01 and math.abs(vel2.y + 1) < 0.01
        and math.abs(vel2.z) < 0.01,
      string.format("vel=%.2f,%.2f,%.2f", vel2.x, vel2.y, vel2.z))
    check("Police Suche: Suchziel erreicht -> neues Ziel wird gewaehlt",
      e6.search_target == nil and e6.search_repick == 0,
      string.format("target=%s repick=%s", tostring(e6.search_target),
        tostring(e6.search_repick)))
  else
    check("Police Suche: CHASE ohne Sicht sucht mit Patrouillen-Tempo",
      false, "kein Entity")
    check("Police move_towards: Ziel erreicht (<0.1) nullt die Geschwindigkeit",
      false, "kein Entity")
    check("Police Suche: Suchziel erreicht -> neues Ziel wird gewaehlt",
      false, "kein Entity")
  end
  trim_objects()

  -- 7: RETURN ohne Wegpunkte -> zurueck zu PATROL
  local o7, e7 = spawn_cop(8, 2)
  if e7 then
    e7.waypoints = nil
    e7.state = "RETURN"
    police_def.on_step(e7, 0.2)
    check("Police RETURN: ohne Wegpunkte zurueck zu PATROL",
      e7.state == "PATROL", tostring(e7.state))
  else
    check("Police RETURN: ohne Wegpunkte zurueck zu PATROL", false, "kein Entity")
  end
  trim_objects()

  -- 8: CHASE ohne Ziel und ohne letzte Position -> zurueck zu PATROL
  local o8, e8 = spawn_cop(8, 3)
  if e8 then
    e8.waypoints = nil
    e8.state = "CHASE"
    e8.target = nil
    e8.last_known = nil
    e8.lost_timer = 0
    police_def.on_step(e8, 0.2)
    check("Police CHASE: ohne Ziel und Last-known zurueck zu PATROL",
      e8.state == "PATROL", tostring(e8.state))
  else
    check("Police CHASE: ohne Ziel und Last-known zurueck zu PATROL",
      false, "kein Entity")
  end
  trim_objects()

  players_list = saved_players
  vm_last = saved_vm
end
