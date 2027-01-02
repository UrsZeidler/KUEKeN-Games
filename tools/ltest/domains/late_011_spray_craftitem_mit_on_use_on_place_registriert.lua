-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 1b: Spray-Einstiegskanten. Die bisherigen Sprueh-Tests
  -- rufen on_use_spray direkt auf — die Craftitem-Verdrahtung, Cooldown-
  -- Meldung, Schutz-Abfrage und Randfaelle waren ungesichert.
  pending = {}  -- frischer Pending-Stack (Stale-Eintraege sind job.finished-abgesichert)
  local sp = make_player("spraycov", {x=100, y=1, z=100})
  players_list = {sp}
  players_by_name["spraycov"] = sp
  local pt = {type = "node", under = {x=100, y=1, z=101}, above = {x=100, y=1, z=102}}
  local can = registered_craftitems["agitator_tag:spray_can"]
  check("Spray: Craftitem mit on_use/on_place registriert",
    can ~= nil and type(can.on_use) == "function" and type(can.on_place) == "function",
    tostring(can))
  if can then
    can.on_use(nil, sp, pt)
    local job = TagAgitator.graffiti.active["spraycov"]
    check("Spray: on_use startet Vorgang mit LMB",
      job ~= nil and job.button == "LMB", tostring(job and job.button))
    TagAgitator.graffiti.cancel_spray(sp)
    can.on_place(nil, sp, pt)
    local job2 = TagAgitator.graffiti.active["spraycov"]
    check("Spray: on_place startet Vorgang mit RMB",
      job2 ~= nil and job2.button == "RMB", tostring(job2 and job2.button))
    TagAgitator.graffiti.cancel_spray(sp)
  end
  -- Cooldown aktiv -> Meldung + kein neuer Vorgang
  TagAgitator.graffiti.cooldowns["spraycov"] = 1e12
  local nchat = #chat_lines
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  check("Spray: Cooldown meldet 'Noch nicht bereit' und blockiert",
    TagAgitator.graffiti.active["spraycov"] == nil
      and #chat_lines > nchat
      and chat_lines[#chat_lines]:find("Noch nicht bereit", 1, true) ~= nil,
    tostring(chat_lines[#chat_lines]))
  -- Defensive Aufraeumung: bei einer Regression startet evtl. ein Job,
  -- der die folgenden Checks sonst kaskadieren liesse.
  if TagAgitator.graffiti.active["spraycov"] then
    TagAgitator.graffiti.cancel_spray(sp)
  end
  TagAgitator.graffiti.cooldowns["spraycov"] = nil
  pending = {}
  -- Geschuetztes Gebiet -> Violation + Meldung + kein Vorgang
  force_protected = true
  local nviol = #protection_violations
  nchat = #chat_lines
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  force_protected = false
  check("Spray: geschuetztes Gebiet meldet und blockiert",
    TagAgitator.graffiti.active["spraycov"] == nil
      and #protection_violations > nviol
      and #chat_lines > nchat
      and chat_lines[#chat_lines]:find("geschuetzt", 1, true) ~= nil,
    string.format("viol=%d chat=%s", #protection_violations - nviol,
      tostring(chat_lines[#chat_lines])))
  if TagAgitator.graffiti.active["spraycov"] then
    TagAgitator.graffiti.cancel_spray(sp)
  end
  TagAgitator.graffiti.cooldowns["spraycov"] = nil
  pending = {}
  -- pointed_thing ohne Node -> stiller No-op
  nchat = #chat_lines
  TagAgitator.graffiti.on_use_spray(nil, sp,
    {type = "object", under = {x=1, y=1, z=1}, above = {x=1, y=1, z=2}}, "LMB")
  check("Spray: Nicht-Node-Ziel ist stummer No-op",
    TagAgitator.graffiti.active["spraycov"] == nil and #chat_lines == nchat,
    string.format("job=%s chat+=%d",
      tostring(TagAgitator.graffiti.active["spraycov"] ~= nil), #chat_lines - nchat))
  -- under == above -> Richtungsvektor 0 -> No-op
  TagAgitator.graffiti.on_use_spray(nil, sp,
    {type = "node", under = {x=1, y=1, z=1}, above = {x=1, y=1, z=1}}, "LMB")
  check("Spray: Richtungsvektor 0 ist No-op",
    TagAgitator.graffiti.active["spraycov"] == nil and #chat_lines == nchat,
    tostring(TagAgitator.graffiti.active["spraycov"] ~= nil))
  -- Kein Spieler als Benutzer -> crash-frei, Rueckgabe unveraendert
  local fake = {is_player = function() return false end}
  local ret = TagAgitator.graffiti.on_use_spray("ITEM", fake, pt, "LMB")
  check("Spray: Nicht-Spieler-Benutzer crash-frei",
    ret == "ITEM" and TagAgitator.graffiti.active["spraycov"] == nil,
    tostring(ret))
  -- Wobble: Start, Tick, Clear — ueber das Bone-Log des Stubs nachgewiesen
  -- (Tick und Phase-2 landen im selben Pending-Batch, deshalb Log statt
  -- Zwischenzustand). Vorher Pending leeren, damit der erste Eintrag
  -- sicher der Wobble-Tick ist.
  pending = {}
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  local jobw = TagAgitator.graffiti.active["spraycov"]
  check("Spray: Wobble startet mit Vorgang",
    jobw ~= nil and jobw.wobble_active == true, tostring(jobw and jobw.wobble_active))
  local tick_entry = table.remove(pending, 1)  -- der Wobble-Tick (vor Phase 2)
  if tick_entry then tick_entry.f() end
  check("Spray: Wobble-Tick setzt Bone-Override",
    sp.bone_log ~= nil and #sp.bone_log > 0
      and sp.bone_log[#sp.bone_log].bone == "Arm_Right"
      and sp.bone_log[#sp.bone_log].def ~= nil,
    tostring(sp.bone_log and #sp.bone_log))
  TagAgitator.graffiti.cancel_spray(sp)
  check("Spray: Abbruch raeumt Wobble-Override auf",
    jobw ~= nil and jobw.wobble_active == false
      and (sp.bone_overrides == nil or sp.bone_overrides["Arm_Right"] == nil)
      and sp.bone_log ~= nil and sp.bone_log[#sp.bone_log].def == nil,
    tostring(jobw and jobw.wobble_active))
  pending = {}  -- Reste (Phase 2 etc.) sind job.finished-abgesichert
  TagAgitator.graffiti.cooldowns["spraycov"] = nil
  players_list = {}
  players_by_name["spraycov"] = nil
end

do
  -- Coverage Batch 1c: HPChange-Abbruch (Handler war nie registriert im
  -- Stub), kompletter Sprueh-Ablauf mit Speed-Restore, Cooldown nach
  -- Erfolg und die Interaktion mit der Gefangennahme.
  pending = {}
  local sp = make_player("spraycov2", {x=100, y=1, z=100})
  players_list = {sp}
  players_by_name["spraycov2"] = sp
  local pt = {type = "node", under = {x=100, y=1, z=101}, above = {x=100, y=1, z=102}}
  local function drain_pending()
    local guard = 0
    while #pending > 0 and guard < 20 do
      guard = guard + 1
      local list = pending
      pending = {}
      for _, p in ipairs(list) do p.f() end
    end
  end
  check("Spray: HPChange-Handler registriert", #registered_hpchange > 0,
    tostring(#registered_hpchange))
  -- Schaden bricht ab
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  local nchat = #chat_lines
  for _, f in ipairs(registered_hpchange) do f(sp, -1) end
  check("Spray: Schaden bricht Vorgang ab",
    TagAgitator.graffiti.active["spraycov2"] == nil
      and #chat_lines > nchat
      and chat_lines[#chat_lines]:find("abgebrochen", 1, true) ~= nil,
    tostring(chat_lines[#chat_lines]))
  TagAgitator.graffiti.cooldowns["spraycov2"] = nil
  -- Heilung bricht NICHT ab
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  for _, f in ipairs(registered_hpchange) do f(sp, 5) end
  check("Spray: Heilung bricht Vorgang nicht ab",
    TagAgitator.graffiti.active["spraycov2"] ~= nil,
    tostring(TagAgitator.graffiti.active["spraycov2"] ~= nil))
  TagAgitator.graffiti.cancel_spray(sp)
  drain_pending()
  TagAgitator.graffiti.cooldowns["spraycov2"] = nil
  -- Kompletter Ablauf: nach Shake+Spray ist das Symbol da, Speed restauriert,
  -- Cooldown aktiv (sofortiger Neuversuch wird abgelehnt)
  TagAgitator.graffiti.clear_all()
  pending = {}
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  drain_pending()
  local key = minetest.pos_to_string(pt.under)
  check("Spray: kompletter Ablauf setzt Symbol und Speed restauriert",
    TagAgitator.graffiti.storage[key] ~= nil
      and (sp.physics or {}).speed == 1,
    string.format("symbol=%s speed=%s",
      tostring(TagAgitator.graffiti.storage[key] ~= nil),
      tostring((sp.physics or {}).speed)))
  nchat = #chat_lines
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  check("Spray: Cooldown nach Erfolg blockiert Sofort-Wiederholung",
    TagAgitator.graffiti.active["spraycov2"] == nil
      and #chat_lines > nchat
      and chat_lines[#chat_lines]:find("Noch nicht bereit", 1, true) ~= nil,
    tostring(chat_lines[#chat_lines]))
  TagAgitator.graffiti.cooldowns["spraycov2"] = nil
  -- System-Interaktion: Gefangennahme waehrend des Spruehens bricht den
  -- Vorgang ab (captured.start canceln die Spray-Job) und immobilisiert.
  TagAgitator.graffiti.clear_all()
  pending = {}
  TagAgitator.graffiti.on_use_spray(nil, sp, pt, "LMB")
  local job_vorher = TagAgitator.graffiti.active["spraycov2"] ~= nil
  TagAgitator.captured.start(sp, 60)
  drain_pending()
  check("Spray: Gefangennahme waehrend Spruehen bricht ab und immobilisiert",
    job_vorher and TagAgitator.graffiti.active["spraycov2"] == nil
      and TagAgitator.captured.is_captured("spraycov2")
      and (sp.physics or {}).speed == 0,
    string.format("job_vorher=%s job=%s speed=%s", tostring(job_vorher),
      tostring(TagAgitator.graffiti.active["spraycov2"] ~= nil),
      tostring((sp.physics or {}).speed)))
  TagAgitator.captured.release(sp, "time")
  pending = {}
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.cooldowns["spraycov2"] = nil
  players_list = {}
  players_by_name["spraycov2"] = nil
end

do
  -- Coverage Batch 1d: Persistenz-Roundtrip. graffiti.load lief nie,
  -- die Serialisierungs-Stubs waren Attrappen (jetzt echt).
  TagAgitator.graffiti.clear_all()
  storage_data["graffiti"] = nil
  local pos = {x=500, y=1, z=500}
  TagAgitator.graffiti.place_graffiti(pos, {x=0, y=0, z=1}, "urs")
  local key = minetest.pos_to_string(pos)
  check("Persist: place schreibt sofort in den Mod-Storage",
    storage_data["graffiti"] ~= nil and storage_data["graffiti"] ~= "",
    tostring(storage_data["graffiti"]))
  for k in pairs(TagAgitator.graffiti.storage) do
    TagAgitator.graffiti.storage[k] = nil
  end
  TagAgitator.graffiti.load()
  local entry = TagAgitator.graffiti.storage[key]
  check("Persist: load stellt Eintrag mit Werten wieder her",
    entry ~= nil and entry.pos ~= nil and entry.pos.x == 500
      and entry.dir ~= nil and entry.dir.z == 1 and entry.owner == "urs",
    tostring(entry))
  storage_data["graffiti"] = "kaputt{{{"
  for k in pairs(TagAgitator.graffiti.storage) do
    TagAgitator.graffiti.storage[k] = nil
  end
  local nlog = #log_lines
  TagAgitator.graffiti.load()
  local warned = false
  for i = nlog + 1, #log_lines do
    if log_lines[i]:find("nicht gelesen", 1, true) then warned = true end
  end
  local empty = true
  for _ in pairs(TagAgitator.graffiti.storage) do empty = false end
  check("Persist: korrupte Daten warnen und starten leer",
    warned and empty,
    string.format("warned=%s empty=%s", tostring(warned), tostring(empty)))
  storage_data["graffiti"] = nil
  local ok_load = pcall(TagAgitator.graffiti.load)
  check("Persist: load ohne Storage ist No-op", ok_load == true, tostring(ok_load))
  TagAgitator.graffiti.clear_all()
  storage_data["graffiti"] = nil
end

do
  -- Coverage Batch 2a: Polizei-Ausweichen (rotate_left, police.lua:376,
  -- wurde nie aufgerufen). Der Detour-Mechanismus lenkt nach dem ersten
  -- Ausweichen um, deshalb Feuern Folgeschritte nicht mehr — hier mit
  -- explizitem avoid_side und mit Allseitig-blockiert-Szenario.
  -- Eigene kleine Testwelt OHNE Boden: der Stub hat keinen liquidtype-
  -- Default ("none" wie in echt Luanti), ueber Boden waere jede Zelle
  -- "blocked" (below_def.liquidtype == nil ~= "none"). Wände auf Fuss-
  -- und Kopfhoehe blockieren korrekt. vm_last wird ersetzt; der
  -- nachfolgende Init-Block liest keine Nodes.
  local police_def = registered_entities["agitator_tag:police"]
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=0, y=0, z=0}, {x=12, y=5, z=12})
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
  vm:set_data(data)
  vm:write_to_map()

  local saved_players = players_list
  players_list = {}  -- keine Spieler: keine Sichtung, reine Bewegung
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  -- F1: avoid_side "left" -> Ausweichen nach links (rotate_left feuert).
  wall(5, 6)  -- Wand vor dem Cop (Ziel +Z); links (4,5) bleibt frei
  local o1 = minetest.add_entity({x=5, y=1, z=5}, "agitator_tag:police")
  local e1 = o1 and o1:get_luaentity()
  if e1 then
    e1.waypoints = {vector.new(5, 1, 9)}
    e1.waypoint_index = 1
    e1.state = "PATROL"
    e1.avoid_side = "left"
    police_def.on_step(e1, 0.2)
    local vel = o1.vel or {x=0, y=0, z=0}
    check("Avoidance: avoid_side left laeuft nach links (rotate_left)",
      math.abs(vel.x + patrol_speed) < 0.01 and math.abs(vel.z) < 0.01
        and e1.detour ~= nil and e1.detour.x < 5,
      string.format("vel=%.2f,%.2f detour=%s speed=%.2f", vel.x, vel.z,
        tostring(e1.detour and (e1.detour.x .. "," .. e1.detour.z) or "keiner"),
        patrol_speed))
    o1:remove()
  else
    check("Avoidance: avoid_side left laeuft nach links (rotate_left)",
      false, "kein Entity")
  end

  -- F2: allseitig versperrt -> stehen bleiben (rotate_left in der Suche,
  -- keine Umgehung moeglich).
  wall(6, 5)  -- +X
  wall(5, 4)  -- -Z
  wall(4, 5)  -- -X (Wand +Z aus F1 steht noch)
  local o2 = minetest.add_entity({x=5, y=1, z=5}, "agitator_tag:police")
  local e2 = o2 and o2:get_luaentity()
  if e2 then
    e2.waypoints = {vector.new(5, 1, 9)}
    e2.waypoint_index = 1
    e2.state = "PATROL"
    police_def.on_step(e2, 0.2)
    local vel2 = o2.vel or {x=0, y=0, z=0}
    check("Avoidance: allseitig versperrt steht der Cop still",
      math.abs(vel2.x) < 0.01 and math.abs(vel2.z) < 0.01
        and e2.detour == nil,
      string.format("vel=%.2f,%.2f detour=%s", vel2.x, vel2.z,
        tostring(e2.detour)))
    o2:remove()
  else
    check("Avoidance: allseitig versperrt steht der Cop still",
      false, "kein Entity")
  end
  players_list = saved_players
end
