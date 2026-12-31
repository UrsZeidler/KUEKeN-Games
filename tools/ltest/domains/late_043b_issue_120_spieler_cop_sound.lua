-- luacheck: ignore
do
  local config = TagAgitator.config
  local saved_suspicion = config.police_suspicion_sound
  local saved_chase = config.police_chase_sound
  local saved_call = config.police_call_sound
  local saved_gain = config.police_sound_gain
  local saved_available = TagAgitator.police.sound_available
  local saved_female = TagAgitator.police.sound_available_female
  local saved_reinforcements = TagAgitator.police.call_reinforcements
  local saved_players = players_list
  config.police_suspicion_sound = "was_ist_da"
  config.police_chase_sound = "wir_kriegen_dich"
  config.police_call_sound = "ich_rufe_meine_kollegen"
  config.police_sound_gain = 0.35
  TagAgitator.police.reload_sounds()
  TagAgitator.police.call_reinforcements = function() return 0, false end

  local function setup(name, gender)
    local cop = make_player(name .. "_cop", {x=-288, y=1, z=12})
    local victim = make_player(name .. "_victim", {x=-288, y=1, z=16})
    cop.look_yaw = 0
    cop:get_meta():set_string("agitator_gender", gender)
    players_list = {cop, victim}
    players_by_name[cop:get_player_name()] = cop
    players_by_name[victim:get_player_name()] = victim
    return cop, victim
  end

  local function ai(state)
    return {
      state = state, yaw = 0, wp_index = 1, lost_timer = 0,
      suspicion_timer = 0, target_name = nil, last_known = nil,
      target = nil, target_age = 0, waypoints = {},
    }
  end

  local function cleanup(cop, victim, state)
    if state and state.ai then
      TagAgitator.cop_ai.end_chase(state.ai)
    end
    TagAgitator.hud.clear(cop)
    TagAgitator.hud.clear(victim)
    players_by_name[cop:get_player_name()] = nil
    players_by_name[victim:get_player_name()] = nil
  end

  local function valid_sound(sound, before, expected, cop)
    return #played_sounds == before + 1 and sound ~= nil
      and sound.name == expected and sound.def ~= nil
      and sound.def.gain == 0.35 and sound.def.max_hear_distance == 25
      and sound.def.pos ~= nil
      and vector.distance(sound.def.pos, cop:get_pos()) == 0
  end

  local cop_f, victim_f = setup("issue120f", "f")
  local state_f = {ai = ai("patrol")}
  local before_f = #played_sounds
  TagAgitator.cop_ai.ai_step(cop_f, state_f, 0.1)
  local sound_f = played_sounds[#played_sounds]
  check("Issue #120: Weiblicher Spieler-Cop nutzt Setting, _w-Stimme und Gain",
    valid_sound(sound_f, before_f, "was_ist_da_w", cop_f)
      and state_f.ai.state == "suspicious",
    string.format("sound=%s gain=%s state=%s",
      tostring(sound_f and sound_f.name),
      tostring(sound_f and sound_f.def and sound_f.def.gain),
      tostring(state_f.ai.state)))
  cleanup(cop_f, victim_f, state_f)

  local cop_m, victim_m = setup("issue120m", "m")
  local state_m = {ai = ai("patrol")}
  local before_m = #played_sounds
  TagAgitator.cop_ai.ai_step(cop_m, state_m, 0.1)
  local sound_m = played_sounds[#played_sounds]
  check("Issue #120: Männlicher Spieler-Cop nutzt die Basis-Stimme",
    valid_sound(sound_m, before_m, "was_ist_da", cop_m)
      and state_m.ai.state == "suspicious",
    string.format("sound=%s gain=%s state=%s",
      tostring(sound_m and sound_m.name),
      tostring(sound_m and sound_m.def and sound_m.def.gain),
      tostring(state_m.ai.state)))
  cleanup(cop_m, victim_m, state_m)

  local cop_chase, victim_chase = setup("issue120chase", "f")
  local state_chase = {ai = ai("suspicious")}
  state_chase.ai.target_name = victim_chase:get_player_name()
  state_chase.ai.suspicion_timer = 1.5
  local before_chase = #played_sounds
  TagAgitator.cop_ai.ai_step(cop_chase, state_chase, 0.1)
  local sound_chase = played_sounds[#played_sounds]
  check("Issue #120: Spieler-Cop-Verfolgung nutzt Chase-Setting und _w-Stimme",
    valid_sound(sound_chase, before_chase, "wir_kriegen_dich_w", cop_chase)
      and state_chase.ai.state == "chase",
    string.format("sound=%s gain=%s state=%s",
      tostring(sound_chase and sound_chase.name),
      tostring(sound_chase and sound_chase.def and sound_chase.def.gain),
      tostring(state_chase.ai.state)))
  cleanup(cop_chase, victim_chase, state_chase)

  local cop_call, victim_call = setup("issue120call", "f")
  players_list = {cop_call}
  local state_call = {ai = ai("chase")}
  state_call.ai.target_name = victim_call:get_player_name()
  state_call.ai.last_known = cop_call:get_pos()
  state_call.ai.lost_timer = 5
  local before_call = #played_sounds
  TagAgitator.cop_ai.ai_step(cop_call, state_call, 0.1)
  local sound_call = played_sounds[#played_sounds]
  check("Issue #120: Spieler-Cop-Ruf nutzt Call-Setting und _w-Stimme",
    valid_sound(sound_call, before_call, "ich_rufe_meine_kollegen_w", cop_call)
      and state_call.ai.state == "patrol",
    string.format("sound=%s gain=%s state=%s",
      tostring(sound_call and sound_call.name),
      tostring(sound_call and sound_call.def and sound_call.def.gain),
      tostring(state_call.ai.state)))
  cleanup(cop_call, victim_call, state_call)

  config.police_suspicion_sound = saved_suspicion
  config.police_chase_sound = saved_chase
  config.police_call_sound = saved_call
  config.police_sound_gain = saved_gain
  TagAgitator.police.sound_available = saved_available
  TagAgitator.police.sound_available_female = saved_female
  TagAgitator.police.call_reinforcements = saved_reinforcements
  players_list = saved_players
end
