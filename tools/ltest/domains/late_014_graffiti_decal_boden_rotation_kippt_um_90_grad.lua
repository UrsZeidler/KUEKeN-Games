-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 3e: graffiti.lua — decal_rotation Boden/Decke
  -- (Z136/Z139) und place_graffiti-Guards (Duplikat Z176-179,
  -- Schutzgebiet Z182-186).
  local saved_objects_n = #objects_list
  TagAgitator.graffiti.clear_all()

  local dfloor = TagAgitator.graffiti.spawn_decal({x=60, y=1, z=60},
    {x=0, y=1, z=0}, "symbol_100mm.png")
  local dceil = TagAgitator.graffiti.spawn_decal({x=61, y=1, z=60},
    {x=0, y=-1, z=0}, "symbol_100mm.png")
  check("Graffiti Decal: Boden-Rotation kippt um +90 Grad",
    dfloor ~= nil and dfloor.rot ~= nil
      and math.abs(dfloor.rot.x - math.pi / 2) < 0.01
      and math.abs(dfloor.rot.y) < 0.01,
    tostring(dfloor and dfloor.rot and dfloor.rot.x))
  check("Graffiti Decal: Decken-Rotation kippt um -90 Grad",
    dceil ~= nil and dceil.rot ~= nil
      and math.abs(dceil.rot.x + math.pi / 2) < 0.01,
    tostring(dceil and dceil.rot and dceil.rot.x))

  local pos_a = {x=62, y=1, z=60}
  local ok_first = TagAgitator.graffiti.place_graffiti(pos_a,
    {x=0, y=0, z=1}, "urs")
  local nchat = #chat_lines
  local ok_dup = TagAgitator.graffiti.place_graffiti(pos_a,
    {x=0, y=0, z=1}, "urs")
  local dup_chat = false
  for i = nchat + 1, #chat_lines do
    if chat_lines[i]:find("Hier ist schon ein Symbol", 1, true) then
      dup_chat = true
    end
  end
  check("Graffiti place: Duplikat warnt und wird abgelehnt",
    ok_first == true and ok_dup == false and dup_chat,
    string.format("first=%s dup=%s chat=%s", tostring(ok_first),
      tostring(ok_dup), tostring(dup_chat)))

  force_protected = true
  local nchat2 = #chat_lines
  local nviol = #protection_violations
  local ok_prot = TagAgitator.graffiti.place_graffiti({x=63, y=1, z=60},
    {x=0, y=0, z=1}, "urs")
  force_protected = false
  local prot_chat = false
  for i = nchat2 + 1, #chat_lines do
    if chat_lines[i]:find("Dieses Gebiet ist geschuetzt", 1, true) then
      prot_chat = true
    end
  end
  check("Graffiti place: Schutzgebiet meldet Violation und lehnt ab",
    ok_prot == false and prot_chat and #protection_violations == nviol + 1,
    string.format("ok=%s chat=%s viol=+%d", tostring(ok_prot),
      tostring(prot_chat), #protection_violations - nviol))

  TagAgitator.graffiti.clear_all()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Coverage Batch 3f: captured.lua — Cop-KI Patrouillenroute bei
  -- laufendem Level (Z445-450) und wander_step-Abbruch bei blockiertem
  -- Schritt (Z232-234). Der Captured-Globalstep wird per Probe
  -- identifiziert (der einzige Step, der den Gefangenen per set_pos
  -- bewegt bzw. die KI anlegt), damit die Core-Steps nicht mit
  -- forciertem running=true kollidieren.
  local saved_players = players_list
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=78, y=0, z=58}, {x=84, y=4, z=64})
  local emin, emax = vm:get_emerged_area()
  local data = vm:get_data()
  local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
  local function set_cid(x, y, z, cid)
    data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
  end
  for x = 78, 84 do
    for z = 58, 64 do
      set_cid(x, 0, z, cobble)  -- Boden
    end
  end
  set_cid(80, 1, 61, cobble)    -- Wandsaeule (Fuss + Kopf)
  set_cid(80, 2, 61, cobble)
  vm:set_data(data)
  vm:write_to_map()

  -- 1: Cop-KI-Route bei laufendem Level
  agitator.level.running = true
  agitator.current_level = 1
  local pcop = make_player("coproute", {x=60, y=1, z=60})
  pcop:set_hp(20)
  players_list = {pcop}
  players_by_name["coproute"] = pcop
  TagAgitator.captured.start(pcop, 0, "cop")
  local st_cop = TagAgitator.captured.debug_state("coproute")
  local cop_step = nil
  for _, gs in ipairs(registered_globalsteps) do
    pcall(gs, 0.1)
    if st_cop.ai ~= nil then cop_step = gs break end
  end
  check("Captured Cop-KI: laufendes Level liefert Patrouillenroute",
    cop_step ~= nil and st_cop.ai.waypoints ~= nil
      and #st_cop.ai.waypoints > 0,
    string.format("step=%s wps=%s", tostring(cop_step ~= nil),
      tostring(st_cop.ai and st_cop.ai.waypoints
        and #st_cop.ai.waypoints or "keine")))
  TagAgitator.captured.release(pcop, "time")
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  players_by_name["coproute"] = nil

  -- 2: wander_step bricht bei blockiertem Schritt ab (target = nil)
  local pw = make_player("wanderblock", {x=80, y=0.5, z=60})
  pw:set_hp(20)
  players_list = {pw}
  players_by_name["wanderblock"] = pw
  TagAgitator.captured.start(pw, 0)  -- Passant
  local st_w = TagAgitator.captured.debug_state("wanderblock")
  st_w.target = vector.new(80, 0.5, 63)  -- Ziel hinter der Wandsaeule
  st_w.target_age = 0
  local wander_step_fn = nil
  for _, gs in ipairs(registered_globalsteps) do
    pcall(gs, 0.1)
    if pw:get_pos().z > 60.01 or st_w.target == nil then
      wander_step_fn = gs break
    end
  end
  local blocked_at = nil
  if wander_step_fn then
    for i = 1, 10 do
      pcall(wander_step_fn, 0.1)
      if st_w.target == nil then blocked_at = i break end
    end
  end
  local pwpos = pw:get_pos()
  check("Captured Passant: blockierter Schritt verwirft das Wanderziel",
    blocked_at ~= nil and pwpos.z < 60.6 and pwpos.z > 60.3,
    string.format("step=%s z=%.2f", tostring(blocked_at), pwpos.z))
  TagAgitator.captured.release(pw, "time")

  players_list = saved_players
  players_by_name["wanderblock"] = nil
  vm_last = saved_vm
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Coverage Batch 3g: agitator_core — start_level-Validierung (Z262),
  -- player_gender ohne Spieler (Z519), Gender-Dialog (Meta + Chat +
  -- close_formspec Z635-649) und Nacht-Label im Level-Menue (Z779,
  -- Level 4 hat tageszeit 0.95).
  local ok99, err99 = agitator.start_level(99)
  check("Core start_level: unbekanntes Level wird abgelehnt",
    ok99 == false and err99 == "Unbekanntes Level: 99", tostring(err99))
  check("Core player_gender: ohne Spieler Default m",
    agitator.player_gender(nil) == "m",
    tostring(agitator.player_gender(nil)))

  local pg = make_player("genderp", {x=70, y=1, z=70})
  pg:set_hp(20)
  players_by_name["genderp"] = pg
  local nchat = #chat_lines
  local nclosed = #closed_formspecs
  for _, f in ipairs(registered_on_receive) do
    f(pg, "agitator:gender", { male = true })
  end
  local meta_m = pg:get_meta():get_string("agitator_gender")
  local chat_m = false
  for i = nchat + 1, #chat_lines do
    if chat_lines[i]:find("maennlich", 1, true) then chat_m = true end
  end
  local closed_m = false
  for i = nclosed + 1, #closed_formspecs do
    if closed_formspecs[i].name == "genderp"
        and closed_formspecs[i].form == "agitator:gender" then
      closed_m = true
    end
  end
  check("Core Gender-Dialog: male setzt Meta, chatet und schliesst Formspec",
    meta_m == "m" and chat_m and closed_m,
    string.format("meta=%s chat=%s closed=%s", meta_m, tostring(chat_m),
      tostring(closed_m)))

  local nchat2 = #chat_lines
  for _, f in ipairs(registered_on_receive) do
    f(pg, "agitator:gender", { female = true })
  end
  local meta_f = pg:get_meta():get_string("agitator_gender")
  local chat_f = false
  for i = nchat2 + 1, #chat_lines do
    if chat_lines[i]:find("weiblich", 1, true) then chat_f = true end
  end
  check("Core Gender-Dialog: female setzt Meta f und chatet",
    meta_f == "f" and chat_f,
    string.format("meta=%s chat=%s", meta_f, tostring(chat_f)))

  local handled_other = false
  for _, f in ipairs(registered_on_receive) do
    if f(pg, "other:form", {}) then handled_other = true end
  end
  check("Core Formulare: fremder Formname wird nicht behandelt",
    handled_other == false, tostring(handled_other))

  local pm = make_player("menun", {x=71, y=1, z=71})
  pm:set_hp(20)
  players_by_name["menun"] = pm
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(pm, "agitator:levels", { level_sel = "Level 4" })
  end
  local last = shown_formspecs[#shown_formspecs]
  check("Core Level-Menue: Level 4 zeigt Nacht-Label (tageszeit 0.95)",
    last ~= nil and last.spec:find("Tageszeit: Nacht", 1, true) ~= nil,
    tostring(last and last.spec:sub(1, 120)))
  players_by_name["genderp"] = nil
  players_by_name["menun"] = nil
end
