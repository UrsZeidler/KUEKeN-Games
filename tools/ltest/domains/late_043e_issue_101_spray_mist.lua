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

  local function cloud_removed(job, cloud)
    return job.spray_effect_active == false and job.spray_cloud == nil
      and cloud ~= nil and cloud.removed == true
  end

  local player, job, stack, pointed, name = start_spray("issue101start")
  local cloud = job and job.spray_cloud
  local static_ok = job ~= nil and job.wobble_active == false
    and job.viewmodel_active == false
    and stack:get_meta():get_string("wield_image") == ""
    and #player.inventory_log == 2
    and (player.bone_overrides == nil or player.bone_overrides["Arm_Right"] == nil)
  check("Issue #101: Spruehphase haelt die Dose ruhig und startet genau einen Nebel",
    static_ok and job.spray_effect_active == true and cloud ~= nil
      and cloud:get_luaentity().name == "tag_agitator:spray_cloud"
      and #objects_list == 1 and #particles_list == 0
      and #particlespawners_list == 0,
    string.format("job=%s wobble=%s viewmodel=%s cloud=%s objects=%d",
      tostring(job ~= nil), tostring(job and job.wobble_active),
      tostring(job and job.viewmodel_active), tostring(cloud ~= nil),
      #objects_list))

  local center = vector.add(pointed.under, vector.new(0, 0, 0.51))
  local initial_size = cloud:get_properties().visual_size.x
  local initial_pos = cloud:get_pos()
  local rotation = cloud:get_rotation()
  local entity_def = minetest.registered_entities["tag_agitator:spray_cloud"]
  local props = entity_def and entity_def.initial_properties
  run_short_timers(1)
  local middle_size = cloud:get_properties().visual_size.x
  run_short_timers(39)
  local final_size = cloud:get_properties().visual_size.x
  local definition_ok = near(initial_size, 0.18)
    and middle_size > initial_size and middle_size < 0.75
    and near(final_size, 0.75) and job.spray_effect_active == false
    and job.spray_effect_tick == 40 and near(initial_pos.z, center.z)
    and near(rotation.y, 0) and #objects_list == 1 and #particles_list == 0
    and props ~= nil and props.visual == "upright_sprite"
    and props.textures ~= nil and props.textures[1] == "spray_mist.png^[opacity:90"
    and props.use_texture_alpha == true and props.glow == 2
    and props.shaded == false and props.static_save == false
    and props.physical == false and near(props.visual_size.x, 0.18)
  check("Issue #101: Nebel ist dezent, wandnah und auf die Spruehdauer begrenzt",
    definition_ok,
    string.format("initial=%s middle=%s final=%s tick=%s active=%s",
      tostring(initial_size), tostring(middle_size), tostring(final_size),
      tostring(job.spray_effect_tick), tostring(job.spray_effect_active)))
  cleanup(player)

  player, job, stack, pointed, name = start_spray("issue101success")
  cloud = job.spray_cloud
  complete_spray()
  drain_pending()
  local key = minetest.pos_to_string(pointed.under)
  check("Issue #101: Symbolende loescht den Nebel und setzt das Symbol",
    g.active[name] == nil and cloud_removed(job, cloud)
      and g.storage[key] ~= nil and #particles_list == 0
      and stack:get_meta():get_string("wield_image") == "",
    string.format("active=%s removed=%s symbol=%s",
      tostring(g.active[name] ~= nil), tostring(cloud.removed),
      tostring(g.storage[key] ~= nil)))
  cleanup(player)

  player, job, stack, pointed, name = start_spray("issue101release")
  cloud = job.spray_cloud
  player:set_controls({LMB = false})
  run_globalsteps()
  drain_pending()
  key = minetest.pos_to_string(pointed.under)
  check("Issue #101: Loslassen entfernt den Nebel ohne Nachstart oder Symbol",
    g.active[name] == nil and cloud_removed(job, cloud)
      and g.storage[key] == nil and #particles_list == 0,
    string.format("active=%s removed=%s symbol=%s",
      tostring(g.active[name] ~= nil), tostring(cloud.removed),
      tostring(g.storage[key] ~= nil)))
  cleanup(player)

  local movement_ok = true
  local movement_details = {}
  for _, mode in ipairs({"slot", "turn"}) do
    player, job, stack, pointed, name = start_spray("issue101" .. mode)
    cloud = job.spray_cloud
    if mode == "slot" then
      player:set_wielded_item(make_item_stack("default:dirt"))
    else
      player.look_yaw = 1.0
    end
    run_globalsteps()
    drain_pending()
    local ok = g.active[name] == nil and cloud_removed(job, cloud)
      and #particles_list == 0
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
    cloud = job.spray_cloud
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
    local ok = g.active[name] == nil and cloud_removed(job, cloud)
      and #particles_list == 0
    exit_ok = exit_ok and ok
    exit_details[#exit_details + 1] = mode .. "=" .. tostring(ok)
    cleanup(player)
  end
  check("Issue #101: Schaden und Logout loeschen den Nebel zuverlaessig",
    exit_ok, table.concat(exit_details, " "))

  player, job, stack, pointed, name = start_spray("issue101debug", 2, true)
  cloud = job.spray_cloud
  local control_id = job.spray_debug_spawner_id
  local control = particlespawners_list[1]
  local single = particles_list[1]
  local message = chat_lines[#chat_lines]
  local debug_ok = job.spray_effect_active == true and cloud ~= nil
    and control_id ~= nil and #particles_list == 1
    and #particlespawners_list == 1 and #objects_list == 1
    and control ~= nil and control.id == control_id and single ~= nil
    and single.texture == "debug_particle.png" and single.size == 0.35
    and single.expirationtime == 1 and near(single.pos.z, center.z + 1.0)
    and control.def.texture == "debug_particle.png" and control.def.amount == 20
    and control.def.time == 1 and control.def.minsize == 0.18
    and control.def.maxsize == 0.18 and near(control.def.minpos.z, center.z + 1.5)
    and near(control.def.maxpos.z, center.z + 1.5)
    and (not near(control.def.minpos.x, control.def.maxpos.x)
      or not near(control.def.minpos.y, control.def.maxpos.y))
    and message ~= nil and message:find("main=cloud", 1, true) ~= nil
    and message:find("control=" .. tostring(control_id), 1, true) ~= nil
  g.cancel_spray(player)
  drain_pending()
  debug_ok = debug_ok and cloud_removed(job, cloud)
    and job.spray_debug_spawner_id == nil and #deleted_particlespawners == 1
    and deleted_particlespawners[1].id == control_id and #particles_list == 1
  check("Issue #101: Debug meldet Status und erzeugt Kontrollpartikel",
    debug_ok,
    string.format("active=%s control=%s single=%s removed=%s deleted=%d",
      tostring(job.spray_effect_active), tostring(control_id),
      tostring(single ~= nil), tostring(cloud.removed),
      #deleted_particlespawners))
  cleanup(player)

  player, job, stack, pointed, name = start_spray("issue101zero", 0)
  local zero_ok = not job.spray_effect_active and job.spray_cloud == nil
    and #objects_list == 0 and #particles_list == 0
    and #particlespawners_list == 0
  complete_spray()
  drain_pending()
  key = minetest.pos_to_string(pointed.under)
  check("Issue #101: Zero-Duration startet keinen Wolken-Sprite",
    zero_ok and job.spray_cloud == nil and #particles_list == 0
      and #deleted_particlespawners == 0 and g.active[name] == nil
      and g.storage[key] ~= nil,
    string.format("zero=%s cloud=%s deleted=%d symbol=%s",
      tostring(zero_ok), tostring(job.spray_cloud ~= nil),
      #deleted_particlespawners, tostring(g.storage[key] ~= nil)))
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
