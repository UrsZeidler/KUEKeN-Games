-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 3b: Polizei-Hören/Blick (hear_sound, Look-Vorrang in
  -- on_step Z741, face_towards-Guard Z310, Winkel-Wrap Z301), cfg-Default
  -- Z98 und Hör-Radius 0 Z237, Verstaerkungsruf (Radius 0 Z895, Escalation
  -- Z901), Verhaftungs-Guards Z946/949/953, spawn-Warnungen Z994/Z999,
  -- Debug-Schicht Z703/Z769 und Sound-Warnung Z133.
  local police_def = registered_entities["agitator_tag:police"]
  local saved_players = players_list
  local saved_objects_n = #objects_list
  players_list = {}
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  local function trim_objects()
    for i = #objects_list, saved_objects_n + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
  end
  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end

  -- Hören: Geraeusch hinter dem Cop -> Blick dreht hin, Lauf weiter zum
  -- Wegpunkt (Look hat Vorrang vor der Laufrichtung, Guard in face_towards).
  local oh = minetest.add_entity({x=40, y=1, z=40}, "agitator_tag:police")
  local eh = oh and oh:get_luaentity()
  if eh then
    eh.waypoints = {vector.new(40, 1, 43)}
    eh.waypoint_index = 1
    eh.state = "PATROL"
    eh.female = false
    oh:set_yaw(0)
    -- Geraeusch hinten-rechts (nicht exakt hinter dem Cop: atan2(-0.0,-1)
    -- waere -π statt +π, die Drehrichtung waere dann vorzeichenbehaftet).
    local turned = TagAgitator.police.hear_sound({x=45, y=1, z=35})
    check("Police gehoert: Geraeusch im Radius setzt Look-Ziel und Timer",
      turned == 1 and eh.look_timer == 3.0
        and eh.look_target ~= nil and eh.look_target.z == 35
        and eh.look_target.x == 45,
      string.format("turned=%d timer=%s", turned, tostring(eh.look_timer)))
    police_def.on_step(eh, 0.1)
    local vel = oh.vel or {x=0, y=0, z=0}
    check("Police Look-Vorrang: Blick dreht zum Geraeusch, Lauf geht weiter",
      math.abs(oh.yaw + 0.6) < 0.01
        and math.abs(vel.z - patrol_speed) < 0.01 and math.abs(vel.x) < 0.01,
      string.format("yaw=%.3f vel=%.2f,%.2f", oh.yaw, vel.x, vel.z))
    -- Winkel-Wrap: Ziel-Yaw -3.0 bei aktuellem Yaw 3.0 -> kurzer Weg
    -- ueber die ±π-Grenze (diff -6.0 wird auf +0.283 normalisiert).
    oh:set_yaw(3.0)
    TagAgitator.police.hear_sound({x=40.7056, y=1, z=35.0500})
    police_def.on_step(eh, 0.1)
    check("Police face_towards: Winkel-Wrap nimmt den kurzen Weg ueber ±π",
      oh.yaw > 3.0 and math.abs(oh.yaw - 3.2831) < 0.01,
      string.format("yaw=%.4f", oh.yaw))
  else
    check("Police gehoert: Geraeusch im Radius setzt Look-Ziel und Timer",
      false, "kein Entity")
    check("Police Look-Vorrang: Blick dreht zum Geraeusch, Lauf geht weiter",
      false, "kein Entity")
    check("Police face_towards: Winkel-Wrap nimmt den kurzen Weg ueber ±π",
      false, "kein Entity")
  end
  trim_objects()

  -- cfg-Default: Hör-Radius nil -> Default 12 greift (Distanz 10 hoert noch)
  local old_radius = TagAgitator.config.police_hearing_radius
  local oc = minetest.add_entity({x=40, y=1, z=40}, "agitator_tag:police")
  local ec = oc and oc:get_luaentity()
  if ec then
    ec.state = "PATROL"
    ec.female = false
    TagAgitator.config.police_hearing_radius = nil
    local turned_nil = TagAgitator.police.hear_sound({x=40, y=1, z=50})
    TagAgitator.config.police_hearing_radius = 0
    local turned_zero = TagAgitator.police.hear_sound({x=40, y=1, z=50})
    TagAgitator.config.police_hearing_radius = old_radius
    check("Police cfg: fehlender Hör-Radius nutzt Default 12",
      turned_nil == 1, string.format("turned=%d", turned_nil))
    check("Police hear_sound: Radius 0 hoert niemanden",
      turned_zero == 0, string.format("turned=%d", turned_zero))
  else
    check("Police cfg: fehlender Hör-Radius nutzt Default 12", false, "kein Entity")
    check("Police hear_sound: Radius 0 hoert niemanden", false, "kein Entity")
  end
  trim_objects()

  -- Verstaerkungsruf: Radius 0 -> niemanden; Escalation auf Alarm-Radius,
  -- wenn im Ruf-Radius keine Patrouille steht.
  local called0, female0 = TagAgitator.police.call_reinforcements(
    {x=-5000, y=1, z=-5000}, 0)
  check("Police Ruf: Radius 0 ruft niemanden", called0 == 0 and female0 == false,
    string.format("called=%s female=%s", tostring(called0), tostring(female0)))
  local or_ = minetest.add_entity({x=-4960, y=1, z=-5000}, "agitator_tag:police")
  local er = or_ and or_:get_luaentity()
  if er then
    er.state = "PATROL"
    er.female = false
    er.waypoints = nil
    local nlog = #log_lines
    local called, any_female = TagAgitator.police.call_reinforcements(
      {x=-5000, y=1, z=-5000}, 30)
    check("Police Ruf: Escalation auf Alarm-Radius erreicht entfernte Patrouille",
      called == 1 and any_female == false and er.state == "CHASE"
        and er.last_known ~= nil and er.last_known.x == -5000
        and er.last_known.z == -5000 and er.lost_timer == -10
        and log_contains("erweitert auf 60", nlog + 1),
      string.format("called=%s state=%s lost=%.1f log=%s", tostring(called),
        tostring(er.state), er.lost_timer or 0,
        tostring(log_contains("erweitert auf 60", nlog + 1))))
  else
    check("Police Ruf: Escalation auf Alarm-Radius erreicht entfernte Patrouille",
      false, "kein Entity")
  end
  trim_objects()

  -- Verhaftungs-Guards: kein Spieler, fremdes Objekt, HP 0, schon gefangen
  local arr_nil = TagAgitator.police.arrest_player(nil)
  local oa = minetest.add_entity({x=40, y=1, z=44}, "agitator_tag:police")
  local arr_obj = TagAgitator.police.arrest_player(oa)
  check("Police Verhaftung: Guards fuer nil und Nicht-Spieler",
    arr_nil == false and arr_obj == false,
    string.format("nil=%s obj=%s", tostring(arr_nil), tostring(arr_obj)))
  trim_objects()
  local php = make_player("arresthp0", {x=40, y=1, z=44})
  php:set_hp(0)
  local arr_hp = TagAgitator.police.arrest_player(php)
  check("Police Verhaftung: Guard bei HP 0", arr_hp == false,
    tostring(arr_hp))
  local pcap = make_player("arrestcap", {x=40, y=1, z=46})
  pcap:set_hp(20)
  TagAgitator.captured.start(pcap, 0)
  local arr_cap = TagAgitator.police.arrest_player(pcap)
  TagAgitator.captured.release(pcap, "time")
  check("Police Verhaftung: Guard bei bereits Gefangenem", arr_cap == false,
    tostring(arr_cap))

  -- spawn: Warnung ohne Wegpunkte; Fehler-Log wenn add_entity versagt
  local nlog = #log_lines
  local ospawn = TagAgitator.police.spawn({x=100, y=1, z=140})
  check("Police spawn: warnt ohne Wegpunkte",
    ospawn ~= nil and log_contains("keine Wegpunkte", nlog + 1),
    string.format("obj=%s log=%s", tostring(ospawn ~= nil),
      tostring(log_contains("keine Wegpunkte", nlog + 1))))
  trim_objects()
  local old_add = minetest.add_entity
  minetest.add_entity = function() return nil end
  local nlog2 = #log_lines
  local sfail = TagAgitator.police.spawn({x=100, y=1, z=150},
    {vector.new(101, 1, 150)})
  minetest.add_entity = old_add
  check("Police spawn: loggt Fehler wenn Entity-Erzeugung versagt",
    sfail == nil and log_contains("konnte nicht erzeugt", nlog2 + 1),
    string.format("res=%s log=%s", tostring(sfail),
      tostring(log_contains("konnte nicht erzeugt", nlog2 + 1))))

  -- Debug-Schicht: Sichtkegel-Particles + Status-Log (config.debug)
  local old_debug = TagAgitator.config.debug
  TagAgitator.config.debug = true
  local od = minetest.add_entity({x=100, y=1, z=200}, "agitator_tag:police")
  local ed = od and od:get_luaentity()
  if ed then
    ed.state = "PATROL"
    ed.female = false
    ed.waypoints = nil
    local npart = #particles_list
    local nlog3 = #log_lines
    police_def.on_step(ed, 0.6)   -- debug_timer >= 0.5 -> 2 Particles
    police_def.on_step(ed, 5.0)   -- status_timer >= 5.0 -> Status-Log
    check("Police Debug: Sichtkegel-Particles und Status-Log erscheinen",
      #particles_list == npart + 4
        and log_contains("Status: state=PATROL", nlog3 + 1),
      string.format("particles=+%d log=%s", #particles_list - npart,
        tostring(log_contains("Status: state=PATROL", nlog3 + 1))))
  else
    check("Police Debug: Sichtkegel-Particles und Status-Log erscheinen",
      false, "kein Entity")
  end
  TagAgitator.config.debug = old_debug
  trim_objects()

  -- Sound-Warnung: konfigurierter Sound ohne Datei wird deaktiviert
  local old_chase = TagAgitator.config.police_chase_sound
  TagAgitator.config.police_chase_sound = "gibts_nicht_123"
  local nlog4 = #log_lines
  TagAgitator.police.reload_sounds()
  local warned = log_contains("gibts_nicht_123", nlog4 + 1)
    and log_contains("nicht gefunden", nlog4 + 1)
  local avail = TagAgitator.police.sound_available["gibts_nicht_123"]
  TagAgitator.config.police_chase_sound = old_chase
  TagAgitator.police.reload_sounds()
  check("Police Sounds: fehlender Sound warnt und wird deaktiviert",
    warned and avail == nil,
    string.format("warned=%s avail=%s", tostring(warned), tostring(avail)))

  players_list = saved_players
end

do
  -- Coverage Batch 3c: config.lua — ungueltige Settings-Werte (get_int/
  -- get_float: Warning + Default; get_bool: Parsing) und parse_pos-
  -- Grenzfaelle (Nicht-String-Eingabe Z55, doppelt ungueltig -> harter
  -- Fallback (0,10,0) Z70).
  local saved_config = {}
  for k, v in pairs(TagAgitator.config) do saved_config[k] = v end
  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end
  local old_get = minetest.settings.get

  minetest.settings.get = function(_, key)
    if key == "agitator_tag.patrol_rect_size" then return "abc" end
    return nil
  end
  local nlog = #log_lines
  TagAgitator.config.reload()
  check("Config get_int: ungueltiger Wert warnt und nutzt Default",
    TagAgitator.config.patrol_rect_size == 10
      and log_contains("Ungueltiger Wert", nlog + 1)
      and log_contains("patrol_rect_size", nlog + 1),
    string.format("value=%s", tostring(TagAgitator.config.patrol_rect_size)))

  minetest.settings.get = function(_, key)
    if key == "agitator_tag.police_patrol_speed" then return "abc" end
    return nil
  end
  local nlog2 = #log_lines
  TagAgitator.config.reload()
  check("Config get_float: ungueltiger Wert warnt und nutzt Default",
    TagAgitator.config.police_patrol_speed == 2.0
      and log_contains("Ungueltiger Wert", nlog2 + 1),
    string.format("value=%s", tostring(TagAgitator.config.police_patrol_speed)))

  minetest.settings.get = function(_, key)
    if key == "agitator_tag.enable_hud" then return "true" end
    return nil
  end
  TagAgitator.config.reload()
  local bool_true = TagAgitator.config.enable_hud
  minetest.settings.get = function(_, key)
    if key == "agitator_tag.enable_hud" then return "0" end
    return nil
  end
  TagAgitator.config.reload()
  local bool_false = TagAgitator.config.enable_hud
  check("Config get_bool: true/1 ist wahr, alles andere falsch",
    bool_true == true and bool_false == false,
    string.format("true=%s false=%s", tostring(bool_true), tostring(bool_false)))

  minetest.settings.get = old_get
  TagAgitator.config.reload()

  local nlog3 = #log_lines
  local pv = TagAgitator.config.parse_pos(42, "1,2,3")
  check("Config parse_pos: Nicht-String-Eingabe warnt und nutzt Fallback",
    pv ~= nil and pv.x == 1 and pv.y == 2 and pv.z == 3
      and log_contains("Ungueltige Position", nlog3 + 1),
    string.format("pos=%s", tostring(pv and (pv.x .. "," .. pv.y .. "," .. pv.z))))
  local ph = TagAgitator.config.parse_pos("kaputt", "auch kaputt")
  check("Config parse_pos: doppelt ungueltig faellt auf (0,10,0) zurueck",
    ph ~= nil and ph.x == 0 and ph.y == 10 and ph.z == 0,
    string.format("pos=%s", tostring(ph and (ph.x .. "," .. ph.y .. "," .. ph.z))))

  for k, v in pairs(saved_config) do TagAgitator.config[k] = v end
end

do
  -- Coverage Batch 3d: sprint.lua — Default-Fallbacks bei ungueltiger
  -- Konfiguration (sprint_speed < 1.0 -> 1.6 Z20, sprint_stamina <= 0 ->
  -- 50 Z28, sprint_recover_time <= 0 -> 15 s Z36).
  local saved_players = players_list
  local old_speed = TagAgitator.config.sprint_speed
  local old_stamina = TagAgitator.config.sprint_stamina
  local old_recover = TagAgitator.config.sprint_recover_time
  local sp = make_player("sprintcfg", {x=3000, y=1, z=0})
  sp:set_hp(20)
  players_list = {sp}
  players_by_name["sprintcfg"] = sp
  TagAgitator.config.sprint_speed = 0.5      -- < 1.0 -> Default 1.6
  TagAgitator.config.sprint_stamina = 0      -- <= 0 -> Default 50
  TagAgitator.config.sprint_recover_time = 0 -- <= 0 -> Default 15

  sp:set_controls({ aux1 = true })
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Sprint Config: ungueltiger Speed-Wert nutzt Default 1.6",
    sp.physics ~= nil and math.abs(sp.physics.speed - 1.6) < 0.01,
    tostring(sp.physics and sp.physics.speed))
  check("Sprint Config: ungueltiger Ausdauer-Wert nutzt Default 50",
    math.abs(TagAgitator.sprint.stamina_of("sprintcfg") - 50) < 0.01,
    tostring(TagAgitator.sprint.stamina_of("sprintcfg")))

  -- 9 Bloecke rennen (der erste Schritt setzt nur last_pos), dann
  -- Erholung mit ungueltiger recover_time: Default 15 s -> 50/15 pro s.
  for i = 1, 9 do
    sp:set_pos({x=3000 + i, y=1, z=0})
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local after_run = TagAgitator.sprint.stamina_of("sprintcfg")
  sp:set_controls({})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  local after_rec = TagAgitator.sprint.stamina_of("sprintcfg")
  check("Sprint Config: ungueltige Erholungszeit nutzt Default 15 s",
    math.abs(after_run - 41) < 0.01
      and math.abs(after_rec - (41 + 50 / 15 * 0.1)) < 0.01,
    string.format("run=%.3f rec=%.3f", after_run, after_rec))

  TagAgitator.config.sprint_speed = old_speed
  TagAgitator.config.sprint_stamina = old_stamina
  TagAgitator.config.sprint_recover_time = old_recover
  players_list = saved_players
  players_by_name["sprintcfg"] = nil
end
