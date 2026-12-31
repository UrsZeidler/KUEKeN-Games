-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 6c: police.lua — cfg-Default (Z102-107) und
  -- play_state_sound ohne verfuegbare Kandidaten (Z168-169).
  -- Luft-Welt (vm_last = nil): ueber Boden waere jede Zelle im Stub
  -- "blocked" (register_node hat keinen liquidtype-Default, siehe
  -- WISSEN.md), die Bewegung kaeme nicht zustande.
  local police_def = registered_entities["tag_agitator:police"]
  local saved_plist = players_list
  local saved_vm = vm_last
  local saved_patrol = TagAgitator.config.police_patrol_speed
  players_list = {}
  vm_last = nil
  TagAgitator.graffiti.clear_all()

  -- 1) cfg("police_patrol_speed", 2.0) in patrol_step: Default bei nil,
  -- Config-Wert sonst — zweistufig, damit beide Zweige belegen, dass die
  -- Config tatsaechlich gelesen wird.
  local function cop_vel_z(speed_cfg)
    TagAgitator.config.police_patrol_speed = speed_cfg
    local o = minetest.add_entity({x=5000, y=1, z=5000}, "tag_agitator:police")
    local e = o and o:get_luaentity()
    if not e then return nil end
    e.waypoints = { vector.new(5000, 1, 5010) }
    e.waypoint_index = 1
    e.state = "PATROL"
    police_def.on_step(e, 0.2)
    local v = o:get_velocity()
    o:remove()
    return v.z
  end
  local vz_default = cop_vel_z(nil)
  local vz_config = cop_vel_z(5.0)
  check("Polizei: patrol_speed-Default und Config greifen (Z105)",
    vz_default ~= nil and math.abs(vz_default - 2.0) < 0.01
      and vz_config ~= nil and math.abs(vz_config - 5.0) < 0.01,
    string.format("default=%s config=%s",
      tostring(vz_default), tostring(vz_config)))
  TagAgitator.config.police_patrol_speed = saved_patrol

  -- 2) play_state_sound ohne Kandidaten (Z168-169): Sichtkontakt loest
  -- SUSPICIOUS aus, aber mit geleerten Sound-Registries wird nichts
  -- gespielt (stiller Return statt Absturz/Fehlgriff).
  local vis = make_player("vis6c", {x=5000, y=1, z=5005})
  players_by_name["vis6c"] = vis
  players_list = { vis }
  local saved_sa = TagAgitator.police.sound_available
  local saved_saf = TagAgitator.police.sound_available_female
  TagAgitator.police.sound_available = {}
  TagAgitator.police.sound_available_female = {}
  local o2 = minetest.add_entity({x=5000, y=1, z=5000}, "tag_agitator:police")
  local e2 = o2 and o2:get_luaentity()
  local ok2, state2, silent2 = false, nil, false
  if e2 then
    e2.waypoints = {}
    e2.state = "PATROL"
    local sounds_before = #played_sounds
    ok2 = pcall(police_def.on_step, e2, 0.2)
    state2 = e2.state
    silent2 = #played_sounds == sounds_before
    o2:remove()
  end
  check("Polizei: State-Sound ohne Kandidaten bleibt stumm (Z168-169)",
    ok2 and state2 == "SUSPICIOUS" and silent2,
    string.format("ok=%s state=%s silent=%s",
      tostring(ok2), tostring(state2), tostring(silent2)))
  TagAgitator.police.sound_available = saved_sa
  TagAgitator.police.sound_available_female = saved_saf
  TagAgitator.hud.clear(vis)
  players_by_name["vis6c"] = nil
  players_list = saved_plist
  vm_last = saved_vm
end

do
  -- Review PR #76 (nicht-blockierende Befunde 1-4): vier Verdrahtungs-
  -- Luecken, die die Suite bisher vakuum-gruen liess. Je Check eine
  -- Mutationsprobe (Produktionscode gebrochen -> erwarteter FAIL ->
  -- restauriert), Details im PR.
  local passant_def = registered_entities["agitator_npcs:passant"]
  local wander = agitator_npcs.wander
  local saved_vm = vm_last

  local function trim_objects(n)
    for i = #objects_list, n + 1, -1 do
      objects_list[i] = nil
    end
  end

  -- 1) on_activate-Animations-Verdrahtung (wander.ANIM_STAND): der
  -- Entity-Stub protokolliert set_animation jetzt (anim_calls), damit
  -- die exportierte Frame-Tabelle assertierbar ist.
  vm_last = nil
  local n_obj = #objects_list
  local oA = minetest.add_entity({x=7100, y=1, z=7100},
    "agitator_npcs:passant", "7100,1,7100")
  local callsA = oA and oA.anim_calls
  local firstA = callsA and callsA[1]
  check("Passant on_activate: Start-Animation ueber wander.ANIM_STAND verdrahtet",
    firstA ~= nil and firstA.frames ~= nil
      and firstA.frames.x == 0 and firstA.frames.y == 24
      and firstA.speed == 15,
    string.format("calls=%s frames=%s speed=%s",
      tostring(callsA and #callsA),
      tostring(firstA and firstA.frames
        and (firstA.frames.x .. "," .. firstA.frames.y)),
      tostring(firstA and firstA.speed)))
  oA:remove()
  trim_objects(n_obj)

  -- 2) Spawn-Fallback: Kandidaten UND Basis blockiert -> kein Spawn.
  -- Bisher nur "Kandidaten blockiert, Basis frei" getestet; die
  -- Basis-Pruefung (wander.is_free_spot(base)) war nicht unterscheidbar.
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  agitator_mapgen.LEVELS[97] = { map = { w = 5, h = 5, meta = {}, rows = {
    ".....", ".....", "..N..", ".....", "....." } } }
  local pts = agitator_mapgen.civilian_spawns(97)
  local base = pts[1]
  local vmB = minetest.get_voxel_manip(
    {x=base.x-7, y=0, z=base.z-7}, {x=base.x+7, y=3, z=base.z+7})
  local eminB, emaxB = vmB:get_emerged_area()
  local dataB = vmB:get_data()
  local WB, HB = emaxB.x-eminB.x+1, emaxB.y-eminB.y+1
  for x = base.x - 7, base.x + 7 do
    for z = base.z - 7, base.z + 7 do
      for y = 1, 2 do
        dataB[(z-eminB.z)*WB*HB + (y-eminB.y)*WB + (x-eminB.x) + 1] = cobble
      end
    end
  end
  vmB:set_data(dataB)
  vmB:write_to_map()
  local n_objB = #objects_list
  local spawnedB = agitator_npcs.spawn_civilians(97, 3)
  check("Passant Spawn: Kandidaten und Basis blockiert -> kein Spawn",
    #pts == 1 and spawnedB == 0 and #objects_list == n_objB,
    string.format("pts=%d spawned=%s objs=%d/%d",
      #pts, tostring(spawnedB), #objects_list, n_objB))
  agitator_mapgen.LEVELS[97] = nil
  trim_objects(n_objB)
  vm_last = saved_vm

  -- 3) Periodisches Retargeting (check_timer, 25-%-Zufall): deterministisch
  -- ueber gestubbten math.random (0.1 < 0.25) feuern lassen und.assertieren,
  -- dass das Ziel wirklich neu aus wander_target kommt (Sentinel vorher).
  vm_last = nil
  local n_objC = #objects_list
  local oC = minetest.add_entity({x=7200, y=1, z=7200},
    "agitator_npcs:passant", "7200,1,7200")
  local eC = oC:get_luaentity()
  eC.happy = false                       -- Happy-Wechsel im Block ueberspringen
  eC.check_timer = 0                     -- Block feuert im naechsten on_step
  eC.target = vector.new(7201, 1, 7201)  -- Sentinel
  local orig_random = math.random
  math.random = function(...) return 0.1 end
  local okC = pcall(passant_def.on_step, eC, 0.1)
  math.random = orig_random
  local retargetedC = okC and eC.target ~= nil
    and (eC.target.x ~= 7201 or eC.target.z ~= 7201)
  check("Passant check_timer: 25-%-Retargeting ueber wander.wander_target verdrahtet",
    retargetedC,
    string.format("ok=%s target=%s", tostring(okC),
      tostring(eC.target and (eC.target.x .. "," .. eC.target.z))))
  oC:remove()
  trim_objects(n_objC)

  -- 4) Log-Throttle-Decay: wander_target-Fallback loggt nur, wenn der
  -- Modul-Timer abgelaufen ist; on_step muss ihn ueber wander.decay
  -- herunterladen. Heimat ummauert (alle Kandidaten blockiert), Passant
  -- steht weit draussen in freier Luft (move_step ohne wander_target).
  local vmD = minetest.get_voxel_manip({x=-25, y=0, z=-25}, {x=25, y=3, z=25})
  local eminD, emaxD = vmD:get_emerged_area()
  local dataD = vmD:get_data()
  local WD, HD = emaxD.x-eminD.x+1, emaxD.y-eminD.y+1
  for x = -25, 25 do
    for z = -25, 25 do
      for y = 1, 2 do
        dataD[(z-eminD.z)*WD*HD + (y-eminD.y)*WD + (x-eminD.x) + 1] = cobble
      end
    end
  end
  vmD:set_data(dataD)
  vmD:write_to_map()
  local n_objD = #objects_list
  local oD = minetest.add_entity({x=100, y=1, z=100},
    "agitator_npcs:passant", "0,1,0")
  local eD = oD:get_luaentity()
  eD.target = vector.new(100, 1, 105)  -- freies Ziel: move_step ohne Fallback
  eD.check_timer = 1000                -- check_timer-Block feuert nicht
  local function fallback_logs()
    local n = 0
    for _, l in ipairs(log_lines) do
      if l:find("kein freies Wanderziel", 1, true) then n = n + 1 end
    end
    return n
  end
  wander.decay(100)                     -- Timer deterministisch drainen
  local n0 = fallback_logs()
  wander.wander_target(eD)              -- Fallback #1: loggt, Timer -> 30
  local n1 = fallback_logs()
  passant_def.on_step(eD, 31)           -- Verdrahtung: wander.decay(31) -> 0
  local n2 = fallback_logs()
  wander.wander_target(eD)              -- Fallback #2: loggt nur bei Decay
  local n3 = fallback_logs()
  check("Passant Wander-Fallback: Log-Throttle-Decay ueber on_step verdrahtet",
    n1 == n0 + 1 and n2 == n1 and n3 == n2 + 1,
    string.format("n0=%d n1=%d n2=%d n3=%d", n0, n1, n2, n3))
  oD:remove()
  trim_objects(n_objD)
  wander.decay(100)                     -- aufgeraeumten Zustand hinterlassen
  vm_last = saved_vm
end
