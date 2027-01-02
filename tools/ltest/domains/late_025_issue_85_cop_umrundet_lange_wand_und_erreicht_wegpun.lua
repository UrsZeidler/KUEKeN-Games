-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Issue #85: Polizei-Lauflogik — Cop pendelte vor Hindernissen, statt
  -- eine neue Richtung einzuschlagen. Drei Fixes in police_move.lua /
  -- police.lua (Details im Commit):
  --   F1: Ausweich-Suche waehlt die freie Richtung mit dem kleinsten
  --       Ausschlag (90° vor 180°); avoid_side nur noch Tie-Break.
  --   F2: Wandfolgen — endet ein Detour bei weiter blockierter
  --       Direktlinie, laeuft der Cop in bisheriger Richtung weiter.
  --   F3: Bei Festhaengen aktive Richtungswahl (reorient) statt nur
  --       Wegpunkt-Skip; STUCK_SKIP_TIME 1.5 s -> 1.0 s.
  -- Eigene Testwelt (Air wie Batch 2a: liquidtype-Stub-Luecke), lange
  -- Wand bei x=5 (z=-10..10, Fuss+Kopf). Check A emuliert die Engine-
  -- Integration (pos += vel*dtime, Kollision stoppt) — der Stub
  -- integriert nicht von selbst. Kein math.random-Verbrauch in diesem
  -- Block (PATROL-Bewegung ist deterministisch).
  local police_def = registered_entities["agitator_tag:police"]
  local pm = TagAgitator.police_move
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=-20, y=0, z=-20}, {x=20, y=5, z=20})
  local emin, emax = vm:get_emerged_area()
  local data = vm:get_data()
  local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
  local function set_cid(x, y, z, cid)
    data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
  end
  local function wall(x, z)
    set_cid(x, 1, z, cobble)
    set_cid(x, 2, z, cobble)
  end
  for z = -10, 10 do
    wall(5, z)   -- lange Wand (Check A/D)
  end
  wall(5, 16)    -- Check C: blockt +Z
  wall(6, 15)    -- Check C: blockt +X (bevorzugte Seite)
  for x = 13, 17 do
    for z = 13, 17 do
      if not (x == 15 and z == 15) then
        wall(x, z)  -- Check F: Ring um (15,15)
      end
    end
  end
  vm:set_data(data)
  vm:write_to_map()

  local saved_players = players_list
  players_list = {}
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  local function cell_walkable(x, y, z)
    local d = minetest.registered_nodes[minetest.get_node({x=x, y=y, z=z}).name]
    return d and d.walkable
  end
  local cops_85 = {}
  local function make_cop(x, z)
    local o = minetest.add_entity({x=x, y=1, z=z}, "agitator_tag:police")
    local e = o and o:get_luaentity()
    if e then
      e.state = "PATROL"
      cops_85[#cops_85 + 1] = o
    end
    return o, e
  end

  -- Check A (F1+F2, Regression): Cop umrundet die Wand und erreicht den
  -- Wegpunkt innerhalb 60 s. Alt-Code: 60 s Pendeln (70 Richtungswechsel,
  -- z-Radius ~10 Nodes), Wegpunkt nie erreicht (Gegenprobe im PR).
  local oA, eA = make_cop(2, 0)
  local reachedA, posA = false, "kein Entity"
  if eA then
    eA.waypoints = {vector.new(9, 1, 0)}
    eA.waypoint_index = 1
    for i = 1, 300 do
      police_def.on_step(eA, 0.2)
      local p = oA:get_pos()
      local v = oA:get_velocity()
      local np = {x = p.x + v.x * 0.2, y = p.y + v.y * 0.2, z = p.z + v.z * 0.2}
      if not cell_walkable(math.floor(np.x), 1, math.floor(np.z)) then
        oA:set_pos(np)
      end
      local q = oA:get_pos()
      if vector.distance(q, vector.new(9, 1, 0)) < 1.0 then
        reachedA = true
        break
      end
    end
    local q = oA:get_pos()
    posA = string.format("%.1f,%.1f", q.x, q.z)
  end
  check("Issue #85: Cop umrundet lange Wand und erreicht Wegpunkt (F1+F2)",
    reachedA, "endpos=" .. posA)

  -- Check C (F1): Cop (5,1,15) ziel +Z; +Z und +X (bevorzugte Seite
  -- right) blockiert, -X frei. Neu: -X (90°). Alt: -Z (180° auf der
  -- bevorzugten Seite, bevor die andere Seite dran war).
  local oC, eC = make_cop(5, 15)
  local okC, msgC = false, "kein Entity"
  if eC then
    eC.waypoints = {vector.new(5, 1, 19)}
    eC.waypoint_index = 1
    eC.avoid_side = "right"
    police_def.on_step(eC, 0.2)
    local v = oC:get_velocity()
    okC = math.abs(v.x + patrol_speed) < 0.01 and math.abs(v.z) < 0.01
      and eC.detour ~= nil and eC.detour.x < 5
    msgC = string.format("vel=%.2f,%.2f detour=%s", v.x, v.z,
      tostring(eC.detour and (eC.detour.x .. "," .. eC.detour.z) or "keiner"))
  end
  check("Issue #85: 90-Grad-Ausweichen schlaegt 180-Grad-Umkehren (F1)",
    okC, msgC)

  -- Check D (F2): Detour endet (ddist < 0.8), Direktlinie zum Wegpunkt
  -- weiter blockiert (Wand), detour_dir frei -> Fortsetzung in
  -- detour_dir statt Loeschen. Diskriminierend gegen den Alt-Code:
  -- avoid_side "left" wuerde die F1-Suche nach dem Loeschen in +Z
  -- detouren lassen; die Fortsetzung muss dagegen in der gespeicherten
  -- detour_dir (-Z) weiterlaufen. Alt-Code: detour.z = +4 statt -4.
  local oD, eD = make_cop(4, 0)
  local okD, msgD = false, "kein Entity"
  if eD then
    eD.waypoints = {vector.new(9, 1, 0)}
    eD.waypoint_index = 1
    eD.avoid_side = "left"
    eD.detour = vector.new(4, 1, -0.5)
    eD.detour_dir = vector.new(0, 0, -1)
    eD.detour_time = 0
    police_def.on_step(eD, 0.2)
    okD = eD.detour ~= nil and eD.detour.z < -2
    msgD = tostring(eD.detour and (eD.detour.x .. "," .. eD.detour.z) or "nil")
  end
  check("Issue #85: Wandfolgen setzt Detour fort statt zu loeschen (F2)",
    okD, "detour=" .. msgD)

  -- Check B/E (F3): Festhaengender Cop (Stub integriert nicht, direkte
  -- Linie frei) -> nach 7 Schritten genau ein Skip: der erste Schritt
  -- setzt nur move_anchor, der Stuck-Timer laeuft ab Schritt 2, also
  -- 6 x 0.2 s = 1.2 s > 1.0 s. reorient setzt einen Detour (B) und der
  -- Wegpunkt wird uebersprungen (E). Alt-Code: kein Detour, Skip erst
  -- ab 1.5 s.
  local oB, eB = make_cop(0, 15)
  local okB, okE, msgB = false, false, "kein Entity"
  if eB then
    eB.waypoints = {vector.new(8, 1, 15), vector.new(0, 1, 19)}
    eB.waypoint_index = 1
    for i = 1, 7 do
      police_def.on_step(eB, 0.2)
    end
    okB = eB.detour ~= nil
    okE = eB.waypoint_index == 2
    msgB = string.format("detour=%s index=%d stuck=%.2f",
      tostring(eB.detour ~= nil), eB.waypoint_index, eB.stuck_timer or -1)
  end
  check("Issue #85: Festhaengen loest aktive Richtungswahl aus (F3)",
    okB, msgB)
  check("Issue #85: Wegpunkt-Skip schon nach 1.0 s (F3)", okE, msgB)

  -- Check F (F3, Defensivpfad): allseitig versperrt -> reorient liefert
  -- false und setzt keinen Detour (kein Umherirren im Ring).
  local oF, eF = make_cop(15, 15)
  local okF, msgF = false, "kein Entity"
  if eF then
    local ret = pm.reorient(eF)
    okF = ret == false and eF.detour == nil
    msgF = string.format("ret=%s detour=%s", tostring(ret),
      tostring(eF.detour))
  end
  check("Issue #85: Richtungswahl allseitig versperrt -> false (F3)",
    okF, msgF)

  -- Check G (F3, RETURN-Pfad): Gleiches Festhaengen im RETURN-Zustand ->
  -- reorient setzt einen Detour und enter_patrol stellt PATROL wieder her
  -- (deckt police.lua Z468 ab, den reorient-Aufruf in return_step).
  local oG, eG = make_cop(0, 15)
  local okG, msgG = false, "kein Entity"
  if eG then
    eG.state = "RETURN"
    eG.waypoints = {vector.new(8, 1, 15), vector.new(0, 1, 19)}
    eG.waypoint_index = 1
    for i = 1, 7 do
      police_def.on_step(eG, 0.2)
    end
    okG = eG.detour ~= nil and eG.state == "PATROL"
    msgG = string.format("detour=%s state=%s",
      tostring(eG.detour ~= nil), tostring(eG.state))
  end
  check("Issue #85: RETURN-Festhaengen -> Richtungswahl + Patrol (F3)",
    okG, msgG)

  for _, o in ipairs(cops_85) do
    o:remove()
  end
  players_list = saved_players
end

do
  -- Review PR #94 P2: Anflug-Matrix als Regressionstest. Beide
  -- Ausweichseiten x Startreihen z=-10..10 (42 Laeufe), Cop (2,1,z),
  -- Wegpunkt (9,1,z) hinter der langen Wand x=5, Engine-Integration
  -- emuliert. Auf dem Stand vor dem P2-Fix scheiterten 4 Laeufe
  -- (right/z1, right/z5, left/z-5, left/z-1 — diagonaler Anflug:
  -- die wandparallele Richtung liegt zwischen den 90°-Kandidaten,
  -- der Cop pendelte zwischen Wand und offenem Feld). Der Fix
  -- nimmt die vier Himmelsrichtungen als zusaetzliche Kandidaten
  -- auf (max-dot-Scoring, Details in police_move.lua).
  local police_def = registered_entities["agitator_tag:police"]
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=-20, y=0, z=-20}, {x=20, y=5, z=20})
  local emin, emax = vm:get_emerged_area()
  local data = vm:get_data()
  local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
  local function set_cid(x, y, z, cid)
    data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
  end
  for z = -10, 10 do
    set_cid(5, 1, z, cobble)
    set_cid(5, 2, z, cobble)
  end
  vm:set_data(data)
  vm:write_to_map()
  local saved_players = players_list
  players_list = {}
  TagAgitator.graffiti.clear_all()
  local function cell_walkable(x, y, z)
    local d = minetest.registered_nodes[minetest.get_node({x=x, y=y, z=z}).name]
    return d and d.walkable
  end
  local runs, failures, fail_msg = 0, 0, ""
  for _, side in ipairs({"right", "left"}) do
    for z = -10, 10 do
      runs = runs + 1
      local o = minetest.add_entity({x=2, y=1, z=z}, "agitator_tag:police")
      local e = o and o:get_luaentity()
      if e then
        e.state = "PATROL"
        e.avoid_side = side
        e.waypoints = {vector.new(9, 1, z)}
        e.waypoint_index = 1
        local reached = false
        for i = 1, 300 do
          police_def.on_step(e, 0.2)
          local p = o:get_pos()
          local v = o:get_velocity()
          local np = {x = p.x + v.x * 0.2, y = p.y + v.y * 0.2, z = p.z + v.z * 0.2}
          if not cell_walkable(math.floor(np.x), 1, math.floor(np.z)) then
            o:set_pos(np)
          end
          if vector.distance(o:get_pos(), vector.new(9, 1, z)) < 1.0 then
            reached = true
            break
          end
        end
        if not reached then
          failures = failures + 1
          local q = o:get_pos()
          fail_msg = fail_msg .. string.format(" %s/z%d=(%.1f,%.1f)",
            side, z, q.x, q.z)
        end
        o:remove()
      else
        failures = failures + 1
        fail_msg = fail_msg .. string.format(" %s/z%d=keinEntity", side, z)
      end
    end
  end
  check("Issue #85 Review P2: Anflug-Matrix erreicht Ziel (42 Laeufe)",
    runs == 42 and failures == 0,
    string.format("runs=%d failures=%d%s", runs, failures, fail_msg))
  players_list = saved_players
end
