-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 7: verbleibende gut abdeckbare Restluecken, je Check
  -- mit Mutationsprobe (Details im PR). Nicht abdeckbare Restzeilen
  -- (Load-Zeit-Fallbacks, #15-Soundpfad, defensive Guards) sind im PR
  -- mit Beweis dokumentiert.
  local function trim_objects(n)
    for i = #objects_list, n + 1, -1 do
      objects_list[i] = nil
    end
  end

  -- 1) config: get_int/get_float mit gueltigem Setting-Wert (Z13/Z26).
  --    Muster wie die Batch-3c-Reload-Tests: settings.get white-boxen,
  --    config.reload(), danach mit Original-Get erneut laden.
  local old_get = minetest.settings.get
  minetest.settings.get = function(_, key)
    if key == "agitator_tag.police_sight_range" then return "17.9" end
    if key == "agitator_tag.police_patrol_speed" then return "2.75" end
    return nil
  end
  TagAgitator.config.reload()
  local sight7 = TagAgitator.config.police_sight_range
  local speed7 = TagAgitator.config.police_patrol_speed
  minetest.settings.get = old_get
  TagAgitator.config.reload()
  check("Config: get_int floor(17.9)=17, get_float 2.75 direkt (Z13/Z26)",
    sight7 == 17 and speed7 == 2.75
      and TagAgitator.config.police_sight_range == 15
      and TagAgitator.config.police_patrol_speed == 2.0,
    string.format("sight=%s speed=%s", tostring(sight7), tostring(speed7)))

  -- 2) detection: has_line_of_sight bei Distanz 0 (Z17)
  local p7 = vector.new(5000, 1, 5000)
  local los7 = TagAgitator.detection.has_line_of_sight(p7, p7)
  check("Detection: has_line_of_sight(p, p) -> false (Z17)",
    los7 == false, tostring(los7))

  -- 3) detection: in_fov mit Ziel == Beobachter (Z29)
  local fov7 = TagAgitator.detection.in_fov(p7, 0, p7, 140)
  check("Detection: in_fov(p, 0, p, 140) -> true (Z29)",
    fov7 == true, tostring(fov7))

  -- 4) police_move: face_towards mit Ziel == Position (Z38-39)
  local n4 = #objects_list
  local cop4 = minetest.add_entity({x=5100, y=1, z=5100}, "agitator_tag:police")
  local ent4 = cop4:get_luaentity()
  ent4.state = "PATROL"
  cop4:set_yaw(1.234)
  local ok4 = pcall(TagAgitator.police_move.face_towards, ent4,
    vector.new(5100, 1, 5100), 0.1)
  check("Police_move: face_towards(Ziel==Pos) laesst Yaw unveraendert (Z39)",
    ok4 and cop4:get_yaw() == 1.234,
    string.format("ok=%s yaw=%s", tostring(ok4), tostring(cop4:get_yaw())))
  cop4:remove()
  TagAgitator.police.active[cop4] = nil
  trim_objects(n4)

  -- 5) police_perception: Cache-Invalidierung bei Spieler ohne Position
  --    (Z73-74). dtime 0 -> perceive_acc 0 < PERCEPTION_INTERVAL (0.2),
  --    der Neu-Scan wird uebersprungen, nur der Cache-Pfad laeuft.
  local n5 = #objects_list
  local cop5 = minetest.add_entity({x=5200, y=1, z=5200}, "agitator_tag:police")
  local ent5 = cop5:get_luaentity()
  local dead7 = { get_pos = function() return nil end }
  ent5.perceived_player = dead7
  ent5.perceive_checked = true
  ent5.perceive_acc = 0
  local seen5 = TagAgitator.police_perception.visible_player(ent5, 0)
  check("Police_perception: Cache-Invalidierung bei pos-nil (Z73-74)",
    seen5 == nil and ent5.perceived_player == nil,
    string.format("seen=%s", tostring(seen5)))
  cop5:remove()
  TagAgitator.police.active[cop5] = nil
  trim_objects(n5)

  -- 6) police on_step ohne Position (Z491)
  local n6 = #objects_list
  local cop6 = minetest.add_entity({x=5300, y=1, z=5300}, "agitator_tag:police")
  local ent6 = cop6:get_luaentity()
  ent6.state = "PATROL"
  ent6.waypoints = { vector.new(5300, 1, 5400) }
  ent6.waypoint_index = 1
  cop6.pos = nil
  local ok6 = pcall(registered_entities["agitator_tag:police"].on_step, ent6, 0.1)
  check("Police: on_step ohne Position crash-frei (Z491)", ok6 == true, tostring(ok6))
  cop6:remove()
  TagAgitator.police.active[cop6] = nil
  trim_objects(n6)

  -- 7) npcs on_punch ohne Position -> kein Alarm (Z160)
  local n7 = #objects_list
  local pass7 = minetest.add_entity({x=5400, y=1, z=5400}, "agitator_npcs:passant")
  local ent7 = pass7:get_luaentity()
  pass7.pos = nil
  local old_alarm = TagAgitator.police.alarm_at
  local alarm7 = 0
  TagAgitator.police.alarm_at = function(pos)
    alarm7 = alarm7 + 1
    return old_alarm(pos)
  end
  local puncher7 = { is_player = function() return true end,
    get_player_name = function() return "b7puncher" end }
  local ok7 = pcall(registered_entities["agitator_npcs:passant"].on_punch,
    ent7, puncher7)
  TagAgitator.police.alarm_at = old_alarm
  check("Npcs: on_punch ohne Position loest keinen Alarm aus (Z160)",
    ok7 and alarm7 == 0, string.format("ok=%s alarm=%d", tostring(ok7), alarm7))
  pass7:remove()
  trim_objects(n7)

  -- 8) npcs on_step ohne Position (Z179)
  local n8 = #objects_list
  local pass8 = minetest.add_entity({x=5500, y=1, z=5500}, "agitator_npcs:passant")
  local ent8 = pass8:get_luaentity()
  pass8.pos = nil
  local ok8 = pcall(registered_entities["agitator_npcs:passant"].on_step, ent8, 0.1)
  check("Npcs: on_step ohne Position crash-frei (Z179)", ok8 == true, tostring(ok8))
  pass8:remove()
  trim_objects(n8)

  -- 9) painter on_step ohne Position (Z170)
  local n9 = #objects_list
  local paint9 = minetest.add_entity({x=5600, y=1, z=5600}, "agitator_tag:painter")
  local ent9 = paint9:get_luaentity()
  paint9.pos = nil
  local ok9 = pcall(registered_entities["agitator_tag:painter"].on_step, ent9, 0.1)
  check("Painter: on_step ohne Position crash-frei (Z170)", ok9 == true, tostring(ok9))
  paint9:remove()
  trim_objects(n9)

  -- 10) core: spawn_cops-Fallback-Quadrat (Z239-245). Ein isolierter
  --     Cop-Marker "C" besitzt keine routbare Nachbarzelle. patrol_route
  --     muss die degenerierte Route mit zwei identischen Punkten als nil
  --     verwerfen, damit der vorhandene Quadrat-Fallback greift.
  --     State-Isolierung (Review PR #78 P2 + Re-Review P3): start_level
  --     hat viele Seiteneffekte. Waehrend des Aufrufs: current_level =
  --     nil (dann frueh-return in remove_old_level_entities),
  --     get_connected_players leer (keine Teleport-/HUD-Schleife, kein
  --     hud_state-Eintrag) und reset_chases/clear_all/release_all
  --     gestubbt. Danach werden agitator.level (komplette Tabelle),
  --     current_level, config.spawn_pos und vm_last restauriert.
  local saved_cl10 = agitator.current_level
  local saved_vm10 = vm_last
  local saved_csp10 = TagAgitator.config.spawn_pos
  local saved_level10 = {}
  for k, v in pairs(agitator.level) do saved_level10[k] = v end
  local old_players10 = minetest.get_connected_players
  local old_chases10 = TagAgitator.police.reset_chases
  local old_clear10 = TagAgitator.graffiti.clear_all
  local old_release10 = TagAgitator.captured
    and TagAgitator.captured.release_all
  agitator.current_level = nil
  -- Leerer Spieler-List (Review PR #78 Re-Review P3): dann laufen weder
  -- die Teleport-/HUD-Schleife noch update_hud, und es bleibt kein
  -- hud_state-Eintrag fuer einen Wegwerf-Spieler zurueck.
  minetest.get_connected_players = function() return {} end
  TagAgitator.police.reset_chases = function() end
  TagAgitator.graffiti.clear_all = function() return 0 end
  if TagAgitator.captured then
    TagAgitator.captured.release_all = function() end
  end
  agitator_mapgen.LEVELS[98] = {
    time_limit = 60, required_symbols = 1, cops = 1, civilians = 0,
    symbol_abstand = 0, players_min = 0, players_max = 0,
    map = {w=5, h=5, rows={".....", ".###.", ".#C#.", ".###.", "....."}, meta={}},
  }
  local n10 = #objects_list
  local ok10, err10 = pcall(agitator.start_level, 98)
  local cop10 = nil
  for i = n10 + 1, #objects_list do
    local o = objects_list[i]
    local e = o and o:get_luaentity()
    if e and e.name == "agitator_tag:police" and not o.removed then cop10 = o end
  end
  local wps10 = cop10 and cop10:get_luaentity().waypoints
  local origin98 = agitator_mapgen.level_origin(98)
  local spawn10 = vector.new(origin98.x + 2, 1, origin98.z + 2)
  local fb10 = wps10 and #wps10 == 4
    and vector.distance(wps10[1], vector.offset(spawn10, 12, 0, 0)) < 1e-9
    and vector.distance(wps10[2], vector.offset(spawn10, 12, 0, 12)) < 1e-9
    and vector.distance(wps10[3], vector.offset(spawn10, 0, 0, 12)) < 1e-9
    and vector.distance(wps10[4], spawn10) < 1e-9
  check("Core: spawn_cops-Fallback-Quadrat bei unberechenbarer Route (Z239-245)",
    ok10 and fb10 == true,
    string.format("ok=%s err=%s wps=%s", tostring(ok10), tostring(err10),
      tostring(wps10 and #wps10)))
  if cop10 then
    cop10:remove()
    TagAgitator.police.active[cop10] = nil
  end
  trim_objects(n10)
  minetest.get_connected_players = old_players10
  TagAgitator.police.reset_chases = old_chases10
  TagAgitator.graffiti.clear_all = old_clear10
  if TagAgitator.captured and old_release10 then
    TagAgitator.captured.release_all = old_release10
  end
  for k in pairs(agitator.level) do agitator.level[k] = nil end
  for k, v in pairs(saved_level10) do agitator.level[k] = v end
  agitator.current_level = saved_cl10
  TagAgitator.config.spawn_pos = saved_csp10
  vm_last = saved_vm10
  agitator_mapgen.LEVELS[98] = nil

  -- 11) commands: Spawn-Fehlermeldung (Z35). Der Stub-add_entity liefert
  --     nie nil, daher white-box auf schlagende Entity-Erzeugung.
  local cmd7 = registered_chatcommands["agitator_tag"]
  local old_add7 = minetest.add_entity
  minetest.add_entity = function(...) return nil end
  local ok11, msg11 = cmd7.func("urs", "spawn 100 1 200")
  minetest.add_entity = old_add7
  check("Cmd: spawn meldet Fehler bei fehlgeschlagener Entity-Erzeugung (Z35)",
    ok11 == false and type(msg11) == "string"
      and msg11:find("konnte nicht gespawnt", 1, true) ~= nil,
    string.format("ok=%s msg=%s", tostring(ok11), tostring(msg11)))

  -- 12) minimap: ohne current_level (Z27)
  local saved_cl12 = agitator.current_level
  agitator.current_level = nil
  local ok12, r12 = pcall(agitator.minimap_texture,
    { get_pos = function() return vector.new(0, 1, 0) end })
  agitator.current_level = saved_cl12
  check("Minimap: ohne current_level -> nil (Z27)", ok12 and r12 == nil,
    string.format("ok=%s r=%s", tostring(ok12), tostring(r12)))

  -- 13) minimap: ohne Spielerposition (Z31)
  agitator.current_level = 1
  local ok13, r13 = pcall(agitator.minimap_texture,
    { get_pos = function() return nil end })
  check("Minimap: ohne Spielerposition -> nil (Z31)", ok13 and r13 == nil,
    string.format("ok=%s r=%s", tostring(ok13), tostring(r13)))

  -- 14) minimap: Basis-Textur fehlt (Z47). Level 97 hat eine gueltige
  --     Map, aber kein minimap_level97.png -> mapgen.minimap_texture nil.
  agitator_mapgen.LEVELS[97] = {
    time_limit = 60, required_symbols = 1, cops = 0, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    map = {w=5, h=5, rows={".....", ".....", ".....", ".....", "....."}, meta={}},
  }
  agitator.current_level = 97
  local o97 = agitator_mapgen.level_origin(97)
  local ok14, r14 = pcall(agitator.minimap_texture,
    { get_pos = function() return vector.new(o97.x + 2, 1, o97.z + 2) end })
  agitator.current_level = saved_cl12
  agitator_mapgen.LEVELS[97] = nil
  check("Minimap: ohne Basis-Textur -> nil (Z47)", ok14 and r14 == nil,
    string.format("ok=%s r=%s", tostring(ok14), tostring(r14)))

  -- 15) minimap: Selbstheilung der Polizei-Registry (Z96)
  agitator.current_level = 1
  local o1 = agitator_mapgen.level_origin(1)
  local ghost7 = { get_pos = function() return nil end }
  TagAgitator.police.active[ghost7] = true
  local ok15, r15 = pcall(agitator.minimap_texture,
    { get_pos = function() return vector.new(o1.x + 2, 1, o1.z + 2) end })
  local healed7 = TagAgitator.police.active[ghost7] == nil
  TagAgitator.police.active[ghost7] = nil
  agitator.current_level = saved_cl12
  check("Minimap: Geist-Patrouille wird aus active entfernt (Z96)",
    ok15 and healed7 and r15 ~= nil,
    string.format("ok=%s healed=%s r=%s", tostring(ok15), tostring(healed7),
      tostring(r15)))
end
