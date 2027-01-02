-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_9_mall_produktiv_geladen.
  do
    local saved_active_alarm9 = TagAgitator.police.active
    local saved_players_alarm9 = players_list
    local saved_pending_alarm9 = pending
    local saved_objects_alarm9 = #objects_list
    local saved_shake_alarm9 = TagAgitator.config.spray_shake_sound
    local saved_spray_alarm9 = TagAgitator.config.spray_sound
    local saved_random_alarm9 = math.random
    TagAgitator.police.active = {}
    players_list, pending = {}, {}
    TagAgitator.config.spray_shake_sound = ""
    TagAgitator.config.spray_sound = ""

    local fence_under9 = vector.new(origin9.x + 90, 2, origin9.z + 1)
    local fence_above9 = vector.new(fence_under9.x, 3, fence_under9.z)
    local fence_player9 = make_player("mall_fence_spray", fence_above9)
    players_by_name["mall_fence_spray"] = fence_player9
    local fence_key9 = minetest.pos_to_string(fence_under9)
    local fence_sounds9 = #played_sounds
    local fence_chat9 = #chat_lines
    TagAgitator.graffiti.on_use_spray(nil, fence_player9, {
      type = "node", under = fence_under9, above = fence_above9 }, "LMB")
    local fence_warned9 = false
    for i = fence_chat9 + 1, #chat_lines do
      if chat_lines[i]:find("Diese Fläche kann nicht besprüht werden", 1, true) then
        fence_warned9 = true
      end
    end
    local fence_start_ok9 = nm9(90, 2, 1) == "agitator_nodes:fence"
      and TagAgitator.graffiti.active["mall_fence_spray"] == nil
      and TagAgitator.graffiti.cooldowns["mall_fence_spray"] == nil
      and #played_sounds == fence_sounds9 and fence_warned9
    check("Level 9 Mall: Zaun startet keinen Spruehvorgang", fence_start_ok9,
      string.format("active=%s cooldown=%s sounds=+%d warned=%s",
        tostring(TagAgitator.graffiti.active["mall_fence_spray"] ~= nil),
        tostring(TagAgitator.graffiti.cooldowns["mall_fence_spray"]),
        #played_sounds - fence_sounds9, tostring(fence_warned9)))
    local fence_direct9 = TagAgitator.graffiti.place_graffiti(
      fence_under9, { x = 0, y = 1, z = 0 }, "mall_fence_spray")
    check("Level 9 Mall: Zaun nimmt auch kein direktes Graffiti an",
      fence_direct9 == false and TagAgitator.graffiti.storage[fence_key9] == nil,
      string.format("direct=%s stored=%s", tostring(fence_direct9),
        tostring(TagAgitator.graffiti.storage[fence_key9] ~= nil)))
    TagAgitator.graffiti.remove_entry(fence_key9)
    TagAgitator.graffiti.cancel_spray(fence_player9)
    players_by_name["mall_fence_spray"] = nil

    local glass_under9, glass_above9
    for z = 1, 190 do
      for x = 1, 190 do
        local c = map_char9(x, z)
        if not glass_under9 and (c == "W" or c == "V") then
          for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
            local nx, nz = x + d[1], z + d[2]
            if mall_walk9(map_char9(nx, nz))
                and nm9(nx, 1, nz) == "air" and nm9(nx, 2, nz) == "air" then
              glass_under9 = vector.new(origin9.x + x, 2, origin9.z + z)
              glass_above9 = vector.new(origin9.x + nx, 2, origin9.z + nz)
              break
            end
          end
        end
      end
    end
    local glass_target9 = vector.new(glass_above9.x, 1, glass_above9.z)
    local no_cop_called9 = TagAgitator.police.shop_alarm_at(glass_target9)
    local near_obj9 = minetest.add_entity(
      vector.new(glass_target9.x + 4, 1, glass_target9.z), "agitator_tag:police")
    local far_obj9 = minetest.add_entity(
      vector.new(glass_target9.x + 20, 1, glass_target9.z), "agitator_tag:police")
    local near9 = near_obj9:get_luaentity()
    local far9 = far_obj9:get_luaentity()
    near9.state, far9.state = "PATROL", "PATROL"
    near9.waypoints, far9.waypoints = nil, nil
    near9.female, far9.female = false, false
    local shop_player9 = make_player("mall_shop_spray", glass_target9)
    players_by_name["mall_shop_spray"] = shop_player9
    local shop_sounds9 = #played_sounds
    TagAgitator.graffiti.on_use_spray(nil, shop_player9, {
      type = "node", under = glass_under9, above = glass_above9 }, "LMB")
    local shop_job9 = TagAgitator.graffiti.active["mall_shop_spray"]
    local shop_alarm_ok9 = no_cop_called9 == 0 and shop_job9 ~= nil
      and near9.state == "CHASE" and far9.state == "PATROL"
      and near9.target == nil and near9.searching == false
      and near9.last_known ~= nil
      and vector.distance(near9.last_known, glass_target9) < 0.01
      and #played_sounds == shop_sounds9
    check("Level 9 Mall: Schaufenster alarmiert beim Start nur den naechsten Cop stumm",
      shop_alarm_ok9,
      string.format("none=%d job=%s near=%s far=%s target=%s sounds=+%d",
        no_cop_called9, tostring(shop_job9 ~= nil), near9.state, far9.state,
        minetest.pos_to_string(near9.last_known or { x = 0, y = 0, z = 0 }),
        #played_sounds - shop_sounds9))

    near_obj9:set_pos(vector.new(glass_target9.x, 1, glass_target9.z + 1))
    math.random = function() return 0.5 end
    registered_entities["agitator_tag:police"].on_step(near9, 0.1)
    local shop_search_ok9 = near9.searching == true and near9.search_target ~= nil
      and vector.distance(near9.last_known, glass_target9) < 0.01
    check("Level 9 Mall: Alarmierter Cop sucht um das Schaufenster", shop_search_ok9,
      string.format("searching=%s target=%s anchor=%s",
        tostring(near9.searching), tostring(near9.search_target ~= nil),
        minetest.pos_to_string(near9.last_known or { x = 0, y = 0, z = 0 })))

    local first_alarm_pos9 = near9.last_known and vector.new(
      near9.last_known.x, near9.last_known.y, near9.last_known.z)
    local second_alarm_pos9 = vector.new(glass_target9.x + 2, 1, glass_target9.z + 2)
    local second_called9 = TagAgitator.police.shop_alarm_at(second_alarm_pos9)
    local repeated_alarm_ok9 = second_called9 == 1
      and near9.state == "CHASE" and near9.searching == true
      and far9.state == "CHASE"
      and near9.last_known ~= nil and first_alarm_pos9 ~= nil
      and vector.distance(near9.last_known, first_alarm_pos9) < 0.01
      and far9.target == nil and far9.last_known ~= nil
      and vector.distance(far9.last_known, second_alarm_pos9) < 0.01
    check("Level 9 Mall: Zweiter Schaufensteralarm nimmt den naechsten freien Cop",
      repeated_alarm_ok9,
      string.format("called=%d near=%s far=%s near_pos=%s far_pos=%s",
        second_called9, near9.state, far9.state,
        minetest.pos_to_string(near9.last_known or { x = 0, y = 0, z = 0 }),
        minetest.pos_to_string(far9.last_known or { x = 0, y = 0, z = 0 })))

    TagAgitator.graffiti.cancel_spray(shop_player9)
    players_by_name["mall_shop_spray"] = nil

    for i = #objects_list, saved_objects_alarm9 + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
    TagAgitator.police.active = saved_active_alarm9
    players_list = saved_players_alarm9
    pending = saved_pending_alarm9
    TagAgitator.config.spray_shake_sound = saved_shake_alarm9
    TagAgitator.config.spray_sound = saved_spray_alarm9
    math.random = saved_random_alarm9
  end

  do
    local saved_active_suspicion9 = TagAgitator.police.active
    local saved_players_suspicion9 = players_list
    local saved_objects_suspicion9 = #objects_list
    local saved_hud_suspicion9 = TagAgitator.config.enable_hud
    TagAgitator.police.active = {}
    players_list = {}
    TagAgitator.config.enable_hud = true
    local suspicion_base9 = vector.new(origin9.x + 500, 1, origin9.z + 500)
    local suspicion_player9 = make_player("mall_shop_suspicious",
      vector.new(suspicion_base9.x, 1, suspicion_base9.z + 8))
    players_list = { suspicion_player9 }
    players_by_name["mall_shop_suspicious"] = suspicion_player9
    local suspicion_obj9 = minetest.add_entity(
      suspicion_base9, "agitator_tag:police")
    local idle_obj9 = minetest.add_entity(
      vector.new(suspicion_base9.x, 1, suspicion_base9.z + 20), "agitator_tag:police")
    local suspicion9 = suspicion_obj9:get_luaentity()
    local idle9 = idle_obj9:get_luaentity()
    suspicion9.state, idle9.state = "PATROL", "PATROL"
    suspicion9.waypoints, idle9.waypoints = nil, nil
    suspicion9.female, idle9.female = false, false
    suspicion9.object:set_yaw(0)
    idle9.object:set_yaw(0)
    suspicion9.call_cd = math.huge
    police_def.on_step(suspicion9, 0.2)
    local suspicion_ok9 = suspicion9.state == "SUSPICIOUS"
      and suspicion9.target == suspicion_player9
      and (review_alarm_text(suspicion_player9) or ""):find("Verdacht", 1, true) ~= nil
    local suspicion_pos9 = suspicion9.last_known and vector.new(
      suspicion9.last_known.x, suspicion9.last_known.y, suspicion9.last_known.z)
    local suspicion_alarm_pos9 = vector.new(suspicion_base9.x, 1, suspicion_base9.z + 1)
    local suspicion_called9 = TagAgitator.police.shop_alarm_at(suspicion_alarm_pos9)
    local suspicion_hud_alarm9 = review_alarm_text(suspicion_player9) or ""
    local suspicion_selection_ok9 = suspicion_ok9 and suspicion_called9 == 1
      and suspicion9.state == "SUSPICIOUS" and suspicion9.target == suspicion_player9
      and suspicion9.last_known and suspicion_pos9
      and vector.distance(suspicion9.last_known, suspicion_pos9) < 0.01
      and idle9.state == "CHASE" and idle9.target == nil
      and idle9.last_known ~= nil
      and vector.distance(idle9.last_known, suspicion_alarm_pos9) < 0.01
      and suspicion_hud_alarm9:find("Verdacht", 1, true) ~= nil
    suspicion_player9:set_pos(vector.new(suspicion_base9.x, 1, suspicion_base9.z + 120))
    suspicion9.perceived_player = nil
    suspicion9.perceive_checked = false
    suspicion9.perceive_acc = 0
    police_def.on_step(suspicion9, 16)
    local suspicion_hud_final9 = review_alarm_text(suspicion_player9) or ""
    local suspicion_hud_ok9 = suspicion9.state == "PATROL" and suspicion9.target == nil
      and suspicion_hud_final9:find("Sicher", 1, true) ~= nil
    check("Level 9 Mall: Schaufensteralarm laesst Verdacht und HUD unangetastet",
      suspicion_selection_ok9 and suspicion_hud_ok9,
      string.format("pre=%s called=%d near=%s far=%s target=%s hud=%s final=%s",
        tostring(suspicion_ok9), suspicion_called9, tostring(suspicion9.state),
        tostring(idle9.state), tostring(suspicion9.target ~= nil),
        suspicion_hud_alarm9, suspicion_hud_final9))
    TagAgitator.hud.clear(suspicion_player9)
    players_by_name["mall_shop_suspicious"] = nil
    for i = #objects_list, saved_objects_suspicion9 + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
    TagAgitator.police.active = saved_active_suspicion9
    players_list = saved_players_suspicion9
    TagAgitator.config.enable_hud = saved_hud_suspicion9
  end

   saved_current9 = agitator.current_level
  agitator.current_level = 9
   edge_player9 = make_player("mall_edge",
    vector.new(origin9.x + 191, 1, origin9.z + 191))
   edge_texture9 = agitator.minimap_texture(edge_player9)
  check("Level 9 Mall: Bereich und HUD nutzen 192er-Grenzen",
    agitator.in_level_area(vector.new(origin9.x + 191, 1, origin9.z + 191))
      and not agitator.in_level_area(vector.new(origin9.x + 192, 1, origin9.z))
      and not agitator.in_level_area(vector.new(origin9.x, 1, origin9.z + 192))
      and edge_texture9 ~= nil and edge_texture9:find(
        "144x144:-432,-432=agitator_mapgen_minimap_level9.png", 1, true) ~= nil,
    tostring(edge_texture9 and edge_texture9:sub(1, 180)))
  agitator.current_level = saved_current9
  vm_last = saved_vm9

   menu9 = make_player("mall_menu", { x = 0, y = 20, z = 0 })
  players_by_name["mall_menu"] = menu9
   saved_shown9 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu9, "agitator:levels", { level_sel = "Level 9" })
  end
   last9 = shown_formspecs[#shown_formspecs]
  check("Level 9 Mall: Menue mit Meta und 576er-Minimap",
    last9 ~= nil and last9.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level9.png]", 1, true) ~= nil
      and last9.spec:find("Zeit: 8:00", 1, true) ~= nil
      and last9.spec:find("Symbole: 8", 1, true) ~= nil
      and last9.spec:find("Cops: 10", 1, true) ~= nil
      and last9.spec:find("Passanten: 60", 1, true) ~= nil
      and last9.spec:find("Karte fuer 4 bis 10 Spieler ausgelegt.", 1, true) ~= nil
      and last9.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last9 and last9.spec:sub(1, 240)))
  shown_formspecs = saved_shown9
  players_by_name["mall_menu"] = nil

   saved_level9 = agitator.current_level
   saved_running9 = agitator.level.running
   saved_symbols9 = agitator.level.symbols
   saved_counted9 = agitator.counted_symbols
  TagAgitator.graffiti.clear_all()
  agitator.current_level = 9
  agitator.level.running = true
   base_symbol9 = vector.new(origin9.x + 2, 1, origin9.z + 2)
   exact_symbol9 = vector.new(origin9.x + 27, 1, origin9.z + 2)
   beyond_symbol9 = vector.new(origin9.x + 28, 1, origin9.z + 2)
  TagAgitator.graffiti.place_graffiti(base_symbol9, { x = 0, y = 0, z = 1 }, nil)
  TagAgitator.graffiti.place_graffiti(exact_symbol9, { x = 0, y = 0, z = 1 }, nil)
   exact_count9 = agitator.level.symbols
  TagAgitator.graffiti.place_graffiti(beyond_symbol9, { x = 0, y = 0, z = 1 }, nil)
  check("Level 9 Mall: Symbolabstand 25, genau 25 nicht und 26 gezaehlt",
    exact_count9 == 1 and agitator.level.symbols == 2
      and agitator.counted_symbols[minetest.pos_to_string(exact_symbol9)] == nil
      and agitator.counted_symbols[minetest.pos_to_string(beyond_symbol9)] ~= nil,
    string.format("exact=%d beyond=%d", exact_count9, agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  agitator.current_level = saved_level9
  agitator.level.running = saved_running9
  agitator.level.symbols = saved_symbols9
  agitator.counted_symbols = saved_counted9

   saved_players9, saved_pending9 = players_list, pending
   saved_random9_final = math.random
   saved_objects_final9 = #objects_list
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(9)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
   started_civilians9 = 0
  for i = saved_objects_final9 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      started_civilians9 = started_civilians9 + 1
    end
  end
   far9 = minetest.add_entity(
    vector.new(origin9.x + 191, 1, origin9.z + 191),
    "agitator_npcs:passant", "2400,1,191")
  agitator.level.running = true
  agitator.level.symbols = cfg9.required_symbols
  agitator.win_level()
   advance9 = agitator.current_level == 9 and agitator.level.running == false
    and #pending == 1 and started_civilians9 == 60
  check("Level 9 Mall: Sieg plant Auto-Advance zu Level 10 mit 60 Passanten", advance9,
    string.format("current=%s running=%s pending=%d civilians=%d",
      tostring(agitator.current_level), tostring(agitator.level.running),
      #pending, started_civilians9))
   cleaned_civilians9 = 0
  for i = saved_objects_final9 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" and obj.removed then
      cleaned_civilians9 = cleaned_civilians9 + 1
    end
  end
  check("Level 9 Mall: Cleanup erreicht Ecke und alle 60 Passanten",
    far9 ~= nil and far9.removed == true
      and cleaned_civilians9 == started_civilians9 + 1,
    string.format("far=%s cleaned=%d started=%d",
      tostring(far9 and far9.removed), cleaned_civilians9, started_civilians9))
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random9_final
  players_list, pending = saved_players9, saved_pending9
  vm_last = saved_vm9
