-- luacheck: ignore
do
  local g = TagAgitator.graffiti
  local saved_active = g.active
  local saved_cooldowns = g.cooldowns
  local saved_pending = pending
  local saved_players = players_list
  local saved_protected = force_protected
  local saved_shake = TagAgitator.config.spray_shake_duration
  local saved_duration = TagAgitator.config.spray_duration
  local saved_cooldown = TagAgitator.config.spray_cooldown
  local saved_shake_sound = TagAgitator.config.spray_shake_sound
  local saved_spray_sound = TagAgitator.config.spray_sound

  g.active = {}
  g.cooldowns = {}
  pending = {}
  players_list = {}
  force_protected = false
  TagAgitator.config.spray_shake_duration = 10
  TagAgitator.config.spray_duration = 0.1
  TagAgitator.config.spray_cooldown = 0
  TagAgitator.config.spray_shake_sound = ""
  TagAgitator.config.spray_sound = ""

  local serial = 0
  local function start(prefix, original_image)
    serial = serial + 1
    local name = prefix .. serial
    local player = make_player(name, {x = 100, y = 1, z = 100})
    players_list = {player}
    players_by_name[name] = player
    player:set_controls({LMB = true})
    local stack = player:get_wielded_item()
    stack:get_meta():set_string("wield_image", original_image or "")
    local pointed = {
      type = "node",
      under = {x = 100, y = 1, z = 101},
      above = {x = 100, y = 1, z = 102},
    }
    pending = {}
    g.on_use_spray(nil, player, pointed, "LMB")
    return player, g.active[name], stack, pointed, name
  end

  local function cleanup(player)
    local name = player:get_player_name()
    if g.active[name] then
      g.cancel_spray(player)
    end
    players_by_name[name] = nil
    players_list = {}
    pending = {}
  end

  local function hud_viewmodel_count(player)
    local count = 0
    for index = 1, player.hud_n or 0 do
      local def = player["hud" .. index]
      if def and def.name == "tag_agitator_spray_viewmodel" then
        count = count + 1
      end
    end
    return count
  end

  local function wield_image(stack)
    return stack:get_meta():get_string("wield_image")
  end

  local function run_short_timers(rounds)
    for _ = 1, rounds do
      local current = pending
      pending = {}
      for _, entry in ipairs(current) do
        if entry.at < 1 then
          entry.f()
        else
          pending[#pending + 1] = entry
        end
      end
    end
  end

  local function run_globalsteps()
    for _, step in ipairs(registered_globalsteps) do
      step(0.1)
    end
  end

  local player, job, stack, pointed, name = start("issue99start", "original_can.png")
  local first_ok = job ~= nil and job.viewmodel_active == true
    and job.wobble_active == true
    and job.viewmodel_previous_image == "original_can.png"
    and wield_image(stack) == "spray_can_shake.png"
    and wield_image(player:get_inventory():get_stack("main", 1))
      == "spray_can_shake.png"
    and #player.inventory_log == 1 and hud_viewmodel_count(player) == 0
  g.on_use_spray(nil, player, pointed, "LMB")
  check("Issue #99: Schuettelstart animiert das echte Wield-Item ohne HUD",
    first_ok and g.active[name] == job and #player.inventory_log == 1
      and hud_viewmodel_count(player) == 0,
    string.format("job=%s active=%s writes=%d hud=%d meta=%s",
      tostring(job ~= nil), tostring(job and job.viewmodel_active),
      #player.inventory_log, hud_viewmodel_count(player), wield_image(stack)))

  run_short_timers(8)
  local can = registered_craftitems["tag_agitator:spray_can"]
  local image = can and can.wield_image
  local animation = image and image.animation
  local animation_ok = image ~= nil and image.name == "spray_can.png"
    and animation ~= nil and animation.type == "vertical_frames"
    and animation.aspect_w == 128 and animation.aspect_h == 128
    and animation.length == 0.4
  check("Issue #99: Client-Animation ohne HUD oder frameweise Stack-Updates",
    animation_ok and job.viewmodel_tick == nil and #player.inventory_log == 1
      and hud_viewmodel_count(player) == 0,
    string.format("animation=%s tick=%s writes=%d hud=%d",
      tostring(animation_ok), tostring(job.viewmodel_tick),
      #player.inventory_log, hud_viewmodel_count(player)))
  cleanup(player)

  TagAgitator.config.spray_shake_duration = 0
  player, job, stack, pointed, name = start("issue99phase", "")
  local phase = table.remove(pending, #pending)
  if phase then
    phase.f()
  end
  check("Issue #99: Phasenwechsel entfernt die Animation und stellt leere Wield-Metadaten her",
    phase ~= nil and job.viewmodel_active == false and wield_image(stack) == ""
      and wield_image(player:get_inventory():get_stack("main", 1)) == ""
      and #player.inventory_log == 2 and hud_viewmodel_count(player) == 0
      and g.active[name] == job,
    string.format("phase=%s active=%s writes=%d meta=%s",
      tostring(phase ~= nil), tostring(job.viewmodel_active),
      #player.inventory_log, wield_image(stack)))
  cleanup(player)
  TagAgitator.config.spray_shake_duration = 10

  player, job, stack, pointed, name = start("issue99release", "original_can.png")
  player:set_controls({LMB = false})
  run_globalsteps()
  check("Issue #99: Loslassen bricht ab und restauriert das Originalbild",
    g.active[name] == nil and wield_image(stack) == "original_can.png"
      and wield_image(player:get_inventory():get_stack("main", 1))
        == "original_can.png"
      and #player.inventory_log == 2 and hud_viewmodel_count(player) == 0,
    string.format("active=%s writes=%d meta=%s",
      tostring(g.active[name] ~= nil), #player.inventory_log, wield_image(stack)))
  cleanup(player)

  player, job, stack, pointed, name = start("issue99slot", "original_can.png")
  local other = make_item_stack("default:dirt")
  player:set_wielded_item(other)
  run_globalsteps()
  check("Issue #99: Slot-Wechsel restauriert alte Dose ohne neues Item zu ueberschreiben",
    g.active[name] == nil and player:get_wielded_item() == other
      and player:get_inventory():get_stack("main", 1) == stack
      and wield_image(stack) == "original_can.png"
      and #player.inventory_log == 2 and hud_viewmodel_count(player) == 0,
    string.format("active=%s current=%s slot=%s writes=%d meta=%s",
      tostring(g.active[name] ~= nil),
      tostring(player:get_wielded_item():get_name()),
      tostring(player:get_inventory():get_stack("main", 1) == stack),
      #player.inventory_log, wield_image(stack)))
  cleanup(player)

  player, job, stack, pointed, name = start("issue99turn", "original_can.png")
  player.look_yaw = 1.0
  run_globalsteps()
  check("Issue #99: Drehen bricht ab und restauriert das Originalbild",
    g.active[name] == nil and wield_image(stack) == "original_can.png"
      and wield_image(player:get_inventory():get_stack("main", 1))
        == "original_can.png"
      and #player.inventory_log == 2 and hud_viewmodel_count(player) == 0,
    string.format("active=%s writes=%d meta=%s",
      tostring(g.active[name] ~= nil), #player.inventory_log, wield_image(stack)))
  cleanup(player)

  player, job, stack, pointed, name = start("issue99leave", "original_can.png")
  players_by_name[name] = nil
  players_list = {}
  for _, callback in ipairs(registered_on_leave) do
    local info = debug.getinfo(callback, "S")
    if info and info.short_src
        and info.short_src:find("tag_agitator/src/graffiti.lua", 1, true) then
      callback(player)
    end
  end
  check("Issue #99: Logout restauriert Wield und Slot auch ohne Spieler-Lookup",
    g.active[name] == nil and wield_image(stack) == "original_can.png"
      and wield_image(player:get_inventory():get_stack("main", 1))
        == "original_can.png"
      and #player.inventory_log == 2 and hud_viewmodel_count(player) == 0,
    string.format("active=%s writes=%d meta=%s",
      tostring(g.active[name] ~= nil), #player.inventory_log, wield_image(stack)))
  cleanup(player)

  g.active = saved_active
  g.cooldowns = saved_cooldowns
  pending = saved_pending
  players_list = saved_players
  force_protected = saved_protected
  TagAgitator.config.spray_shake_duration = saved_shake
  TagAgitator.config.spray_duration = saved_duration
  TagAgitator.config.spray_cooldown = saved_cooldown
  TagAgitator.config.spray_shake_sound = saved_shake_sound
  TagAgitator.config.spray_sound = saved_spray_sound
end
