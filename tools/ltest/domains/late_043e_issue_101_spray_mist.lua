-- luacheck: ignore
do
  local g = TagAgitator.graffiti
  local saved_active = g.active
  local saved_cooldowns = g.cooldowns
  local saved_storage = g.storage
  local saved_objects = g.objects
  local saved_pending = pending
  local saved_players = players_list
  local saved_objects_list = objects_list
  local saved_storage_data = storage_data["graffiti"]
  local saved_protected = force_protected
  local saved_shake = TagAgitator.config.spray_shake_duration
  local saved_duration = TagAgitator.config.spray_duration
  local saved_cooldown = TagAgitator.config.spray_cooldown
  local saved_shake_sound = TagAgitator.config.spray_shake_sound
  local saved_spray_sound = TagAgitator.config.spray_sound
  local saved_debug = TagAgitator.config.debug
  local saved_particles = particles_list
  local saved_spawners = particlespawners_list
  local saved_deleted = deleted_particlespawners
  local saved_next_id = next_particlespawner_id

  local serial = 0
  local function start_spray(prefix, duration, debug)
    serial = serial + 1
    local name = prefix .. serial
    local player = make_player(name, {x = 100, y = 1, z = 100})
    local stack = player:get_wielded_item()
    local pointed = {
      type = "node",
      under = {x = 100, y = 1, z = 101},
      above = {x = 100, y = 1, z = 102},
    }
    g.active = {}
    g.cooldowns = {}
    g.storage = {}
    g.objects = {}
    objects_list = {}
    storage_data["graffiti"] = nil
    particles_list = {}
    particlespawners_list = {}
    deleted_particlespawners = {}
    next_particlespawner_id = 1
    pending = {}
    players_list = {player}
    players_by_name[name] = player
    force_protected = false
    player:set_controls({LMB = true})
    TagAgitator.config.spray_shake_duration = 0
    TagAgitator.config.spray_duration = duration or 2
    TagAgitator.config.spray_cooldown = 0
    TagAgitator.config.spray_shake_sound = ""
    TagAgitator.config.spray_sound = ""
    TagAgitator.config.debug = debug or false
    g.on_use_spray(nil, player, pointed, "LMB")
    local job = g.active[name]
    local phase = table.remove(pending, #pending)
    if phase then
      phase.f()
    end
    return player, job, stack, pointed, name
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

  local function run_globalsteps()
    for _, step in ipairs(registered_globalsteps) do
      step(0.1)
    end
  end

  local function drain_pending()
    local guard = 0
    while #pending > 0 and guard < 20 do
      guard = guard + 1
      local current = pending
      pending = {}
      for _, entry in ipairs(current) do
        entry.f()
      end
    end
  end

  local function complete_spray()
    local completion = table.remove(pending, #pending)
    if completion then
      completion.f()
    end
  end

  local function near(a, b)
    return math.abs(a - b) < 0.000001
  end

  local player, job, stack, pointed, name = start_spray("issue101start")
  local entry = particlespawners_list[1]
  local static_ok = job ~= nil and job.wobble_active == false
    and job.viewmodel_active == false
    and stack:get_meta():get_string("wield_image") == ""
    and #player.inventory_log == 2
    and (player.bone_overrides == nil or player.bone_overrides["Arm_Right"] == nil)
  check("Issue #101: Spruehphase haelt die Dose ruhig und startet genau einen Nebel",
    static_ok and entry ~= nil and #particlespawners_list == 1
      and job.spray_effect_id == entry.id,
    string.format("job=%s wobble=%s viewmodel=%s spawner=%d meta=%s",
      tostring(job ~= nil), tostring(job and job.wobble_active),
      tostring(job and job.viewmodel_active), #particlespawners_list,
      stack:get_meta():get_string("wield_image")))

  local def = entry and entry.def
  local texture = def and def.texture
  local center = vector.add(pointed.under, vector.new(0, 0, 0.51))
  local definition_ok = def ~= nil and def.time == 2 and def.amount == 160
    and def.pos ~= nil and near(def.pos.min.x, center.x - 0.18)
    and near(def.pos.max.x, center.x + 0.18)
    and near(def.pos.min.y, center.y - 0.18)
    and near(def.pos.max.y, center.y + 0.18)
    and near(def.pos.min.z, center.z) and near(def.pos.max.z, center.z)
    and near(def.vel.x, 0) and near(def.vel.y, 0.05) and near(def.vel.z, 0.25)
    and def.exptime ~= nil and near(def.exptime.min, 0.08)
    and near(def.exptime.max, 0.2)
    and def.size ~= nil and near(def.size.min, 0.16) and near(def.size.max, 0.3)
    and def.collisiondetection == false and def.vertical == true and def.glow == 2
    and texture ~= nil and texture.name == "spray_mist.png"
    and texture.alpha_tween ~= nil and texture.alpha_tween[1] == 0.75
    and texture.alpha_tween[2] == 0 and texture.blend == "alpha"
  check("Issue #101: Nebel ist dezent, wandnah und auf die Spruehdauer begrenzt",
    definition_ok,
    string.format("def=%s texture=%s", tostring(def), tostring(texture)))
  cleanup(player)

  player, job, stack, pointed, name = start_spray("issue101success")
  local success_id = job.spray_effect_id
  complete_spray()
  local key = minetest.pos_to_string(pointed.under)
  check("Issue #101: Symbolende loescht den Nebel und setzt das Symbol",
    g.active[name] == nil and job.spray_effect_id == nil
      and #deleted_particlespawners == 1
      and deleted_particlespawners[1].id == success_id
      and g.storage[key] ~= nil and #particlespawners_list == 1
      and stack:get_meta():get_string("wield_image") == "",
    string.format("active=%s deleted=%d symbol=%s meta=%s",
      tostring(g.active[name] ~= nil), #deleted_particlespawners,
      tostring(g.storage[key] ~= nil), stack:get_meta():get_string("wield_image")))
  cleanup(player)

  player, job, stack, pointed, name = start_spray("issue101release")
  local release_id = job.spray_effect_id
  player:set_controls({LMB = false})
  run_globalsteps()
  drain_pending()
  key = minetest.pos_to_string(pointed.under)
  check("Issue #101: Loslassen stoppt die Emission ohne Nachstart oder Symbol",
    g.active[name] == nil and job.spray_effect_id == nil
      and #deleted_particlespawners == 1
      and deleted_particlespawners[1].id == release_id
      and #particlespawners_list == 1 and g.storage[key] == nil,
    string.format("active=%s deleted=%d spawner=%d symbol=%s",
      tostring(g.active[name] ~= nil), #deleted_particlespawners,
      #particlespawners_list, tostring(g.storage[key] ~= nil)))
  cleanup(player)

  local movement_ok = true
  local movement_details = {}
  for _, mode in ipairs({"slot", "turn"}) do
    player, job, stack, pointed, name = start_spray("issue101" .. mode)
    local effect_id = job.spray_effect_id
    if mode == "slot" then
      player:set_wielded_item(make_item_stack("default:dirt"))
    else
      player.look_yaw = 1.0
    end
    run_globalsteps()
    drain_pending()
    local ok = g.active[name] == nil and job.spray_effect_id == nil
      and #deleted_particlespawners == 1
      and deleted_particlespawners[1].id == effect_id
      and #particlespawners_list == 1
    movement_ok = movement_ok and ok
    movement_details[#movement_details + 1] = mode .. "=" .. tostring(ok)
    cleanup(player)
  end
  check("Issue #101: Slot-Wechsel und Drehen loeschen jeweils den Nebel",
    movement_ok, table.concat(movement_details, " "))

  local exit_ok = true
  local exit_details = {}
  for _, mode in ipairs({"damage", "logout"}) do
    player, job, stack, pointed, name = start_spray("issue101" .. mode)
    local effect_id = job.spray_effect_id
    if mode == "damage" then
      for _, callback in ipairs(registered_hpchange) do
        callback(player, -1)
      end
    else
      players_by_name[name] = nil
      players_list = {}
      for _, callback in ipairs(registered_on_leave) do
        local info = debug.getinfo(callback, "S")
        if info and info.short_src
            and info.short_src:find("tag_agitator/src/graffiti.lua", 1, true) then
          callback(player)
        end
      end
    end
    drain_pending()
    local ok = g.active[name] == nil and job.spray_effect_id == nil
      and #deleted_particlespawners == 1
      and deleted_particlespawners[1].id == effect_id
      and #particlespawners_list == 1
    exit_ok = exit_ok and ok
    exit_details[#exit_details + 1] = mode .. "=" .. tostring(ok)
    cleanup(player)
  end
  check("Issue #101: Schaden und Logout loeschen den Nebel zuverlaessig",
    exit_ok, table.concat(exit_details, " "))

  player, job, stack, pointed, name = start_spray("issue101debug", 2, true)
  local main_id = job.spray_effect_id
  local control_id = job.spray_debug_spawner_id
  local control = particlespawners_list[2]
  local single = particles_list[1]
  local message = chat_lines[#chat_lines]
  local debug_ok = main_id ~= nil and control_id ~= nil and main_id ~= control_id
    and #particlespawners_list == 2 and control ~= nil and control.id == control_id
    and control.def.texture == "debug_particle.png" and control.def.amount == 20
    and control.def.time == 1 and single ~= nil
    and single.texture == "debug_particle.png" and single.size == 1
    and single.expirationtime == 1 and message ~= nil
    and message:find("main=" .. tostring(main_id), 1, true) ~= nil
    and message:find("control=" .. tostring(control_id), 1, true) ~= nil
  g.cancel_spray(player)
  debug_ok = debug_ok and job.spray_effect_id == nil
    and job.spray_debug_spawner_id == nil and #deleted_particlespawners == 2
    and deleted_particlespawners[1].id == main_id
    and deleted_particlespawners[2].id == control_id
  check("Issue #101: Debug meldet IDs und erzeugt Kontrollpartikel",
    debug_ok,
    string.format("main=%s control=%s single=%s spawner=%d deleted=%d",
      tostring(main_id), tostring(control_id), tostring(single ~= nil),
      #particlespawners_list, #deleted_particlespawners))
  cleanup(player)

  player, job, stack, pointed, name = start_spray("issue101zero", 0)
  local zero_ok = job.spray_effect_id == nil and #particlespawners_list == 0
  complete_spray()
  key = minetest.pos_to_string(pointed.under)
  check("Issue #101: Zero-Duration startet keinen endlosen Partikelspawner",
    zero_ok and #particlespawners_list == 0 and #deleted_particlespawners == 0
      and g.active[name] == nil and g.storage[key] ~= nil,
    string.format("zero=%s spawner=%d deleted=%d symbol=%s",
      tostring(zero_ok), #particlespawners_list, #deleted_particlespawners,
      tostring(g.storage[key] ~= nil)))
  cleanup(player)

  g.active = saved_active
  g.cooldowns = saved_cooldowns
  g.storage = saved_storage
  g.objects = saved_objects
  pending = saved_pending
  players_list = saved_players
  objects_list = saved_objects_list
  storage_data["graffiti"] = saved_storage_data
  force_protected = saved_protected
  TagAgitator.config.spray_shake_duration = saved_shake
  TagAgitator.config.spray_duration = saved_duration
  TagAgitator.config.spray_cooldown = saved_cooldown
  TagAgitator.config.spray_shake_sound = saved_shake_sound
  TagAgitator.config.spray_sound = saved_spray_sound
  TagAgitator.config.debug = saved_debug
  particles_list = saved_particles
  particlespawners_list = saved_spawners
  deleted_particlespawners = saved_deleted
  next_particlespawner_id = saved_next_id
end
