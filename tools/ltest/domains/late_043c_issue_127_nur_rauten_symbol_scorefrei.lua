-- luacheck: ignore
do
  local g = TagAgitator.graffiti
  local cfg = agitator_mapgen.LEVELS[2]
  local saved_storage = g.storage
  local saved_objects = g.objects
  local saved_counted = agitator.counted_symbols
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_symbols = agitator.level.symbols
  local saved_time_left = agitator.level.time_left
  local saved_required = cfg.required_symbols
  local saved_players = players_list
  local saved_win_level = agitator.win_level
  local saved_get_node = minetest.get_node
  local saved_protected = force_protected
  local saved_storage_data = storage_data["graffiti"]
  local saved_objects_n = #objects_list

  g.storage = {}
  g.objects = {}
  agitator.counted_symbols = {}
  agitator.current_level = 2
  agitator.level.running = true
  agitator.level.symbols = 0
  agitator.level.time_left = cfg.time_limit
  players_list = {}
  force_protected = false

  local hash_pos = vector.new(300, 1, 0)
  local h_base = vector.new(303, 1, 3)
  local h_near = vector.new(304, 1, 3)
  local h_far = vector.new(324, 1, 3)
  local legacy_pos = vector.new(344, 1, 3)
  local positions = {hash_pos, h_base, h_near, h_far, legacy_pos}
  local targets = {}
  for _, pos in ipairs(positions) do
    targets[minetest.pos_to_string(pos)] = true
  end
  minetest.get_node = function(pos)
    if targets[minetest.pos_to_string(pos)] then
      return {name = "agitator_nodes:wall_cream"}
    end
    return saved_get_node(pos)
  end

  local dir = {x = 0, y = 0, z = 1}
  local hash_key = minetest.pos_to_string(hash_pos)
  local base_key = minetest.pos_to_string(h_base)
  local near_key = minetest.pos_to_string(h_near)
  local far_key = minetest.pos_to_string(h_far)
  local legacy_key = minetest.pos_to_string(legacy_pos)
  local same_node = minetest.get_node(hash_pos).name
    == minetest.get_node(h_base).name
  check("Issue #127: Kartenhelper unterscheidet # und H bei gleichem Node-Namen",
    same_node
      and agitator_mapgen.is_exterior_wall(2, hash_pos) == true
      and agitator_mapgen.is_exterior_wall(2, h_base) == false
      and agitator_mapgen.is_exterior_wall(1, vector.new(0, 1, 0)) == true
      and agitator_mapgen.is_exterior_wall(99, hash_pos) == false,
    string.format("same=%s hash=%s H=%s",
      tostring(same_node),
      tostring(agitator_mapgen.is_exterior_wall(2, hash_pos)),
      tostring(agitator_mapgen.is_exterior_wall(2, h_base))))

  local hash_ok = g.place_graffiti(hash_pos, dir, nil)
  check("Issue #127: #-Decal bleibt mit counted=false ohne Score",
    hash_ok == true and g.storage[hash_key] ~= nil
      and g.storage[hash_key].counted == false
      and g.objects[hash_key] ~= nil
      and agitator.level.symbols == 0
      and agitator.counted_symbols[hash_key] == nil,
    string.format("ok=%s entry=%s counted=%s score=%d",
      tostring(hash_ok), tostring(g.storage[hash_key] ~= nil),
      tostring(g.storage[hash_key] and g.storage[hash_key].counted),
      agitator.level.symbols))

  local hud_player = make_player("issue127hud", h_base)
  agitator.core_hud.update_hud(hud_player)
  local function hud_text(name)
    for i = 1, hud_player.hud_n or 0 do
      local def = hud_player["hud" .. i]
      if def and def.name == name then
        return def.text
      end
    end
    return nil
  end
  local hash_hud = hud_text("agitator_hud_symbols")

  local base_ok = g.place_graffiti(h_base, dir, nil)
  check("Issue #127: H zaehlt trotz benachbartem # mit counted=true",
    base_ok == true and agitator.level.symbols == 1
      and agitator.counted_symbols[base_key] ~= nil
      and g.storage[base_key] ~= nil
      and g.storage[base_key].counted == true,
    string.format("ok=%s score=%d counted=%s",
      tostring(base_ok), agitator.level.symbols,
      tostring(g.storage[base_key] and g.storage[base_key].counted)))
  agitator.core_hud.update_hud(hud_player)
  local base_hud = hud_text("agitator_hud_symbols")
  check("Issue #127: HUD zeigt nach # 0/4 und nach H 1/4",
    hash_hud == "0/4" and base_hud == "1/4",
    string.format("hash=%s H=%s", tostring(hash_hud), tostring(base_hud)))

  local near_ok = g.place_graffiti(h_near, dir, nil)
  check("Issue #127: H-Mindestabstand bleibt mit counted=false ohne Score",
    near_ok == true and agitator.level.symbols == 1
      and agitator.counted_symbols[near_key] == nil
      and g.storage[near_key] ~= nil
      and g.storage[near_key].counted == false,
    string.format("ok=%s score=%d counted=%s",
      tostring(near_ok), agitator.level.symbols,
      tostring(g.storage[near_key] and g.storage[near_key].counted)))

  local far_ok = g.place_graffiti(h_far, dir, nil)
  check("Issue #127: Entferntes H zaehlt; nahes nicht gezaehltes H sperrt nicht",
    far_ok == true and vector.distance(h_base, h_far) == 21
      and agitator.level.symbols == 2
      and agitator.counted_symbols[far_key] ~= nil
      and g.storage[far_key] ~= nil
      and g.storage[far_key].counted == true,
    string.format("ok=%s distance=%s score=%d",
      tostring(far_ok), tostring(vector.distance(h_base, h_far)),
      agitator.level.symbols))

  local raw = minetest.get_mod_storage():get_string("graffiti")
  local back = minetest.deserialize(raw)
  check("Issue #127: Persistenz erhaelt counted=true und counted=false",
    back ~= nil and back[hash_key] ~= nil and back[hash_key].counted == false
      and back[base_key] ~= nil and back[base_key].counted == true
      and back[near_key] ~= nil and back[near_key].counted == false
      and back[far_key] ~= nil and back[far_key].counted == true,
    tostring(raw))

  g.storage[legacy_key] = {
    pos = {x = legacy_pos.x, y = legacy_pos.y, z = legacy_pos.z},
    dir = {x = dir.x, y = dir.y, z = dir.z},
    time = 0,
  }
  g.persist()
  g.load()
  check("Issue #127: Legacy ohne counted wird beim Laden nicht nachtraeglich gecountet",
    agitator.level.symbols == 2
      and agitator.counted_symbols[legacy_key] == nil
      and g.storage[legacy_key] ~= nil
      and g.storage[legacy_key].counted == nil
      and g.storage[hash_key].counted == false
      and g.storage[base_key].counted == true,
    string.format("score=%d legacy=%s flag=%s",
      agitator.level.symbols, tostring(g.storage[legacy_key] ~= nil),
      tostring(g.storage[legacy_key] and g.storage[legacy_key].counted)))

  g.remove_entry(hash_key)
  agitator.remove_symbol(hash_pos)
  check("Issue #127: Maler-Entfernung auf # veraendert den Score nicht",
    agitator.level.symbols == 2 and g.storage[hash_key] == nil
      and agitator.counted_symbols[hash_key] == nil,
    string.format("score=%d storage=%s",
      agitator.level.symbols, tostring(g.storage[hash_key] ~= nil)))

  g.remove_entry(near_key)
  agitator.remove_symbol(h_near)
  local after_near_remove = agitator.level.symbols
  g.remove_entry(base_key)
  agitator.remove_symbol(h_base)
  check("Issue #127: Maler entfernt nur tatsaechlich gezaehltes H vom Score",
    after_near_remove == 2 and agitator.level.symbols == 1
      and agitator.counted_symbols[near_key] == nil
      and agitator.counted_symbols[base_key] == nil
      and agitator.counted_symbols[far_key] ~= nil,
    string.format("near=%d base=%d",
      after_near_remove, agitator.level.symbols))

  local win_calls = 0
  agitator.win_level = function()
    win_calls = win_calls + 1
    agitator.level.running = false
  end
  local score_step = nil
  for _, step in ipairs(registered_globalsteps) do
    local info = debug.getinfo(step, "S")
    if info and info.short_src
        and info.short_src:find("agitator_core/init.lua", 1, true) then
      score_step = step
      break
    end
  end

  g.clear_all()
  cfg.required_symbols = 1
  agitator.level.running = true
  g.place_graffiti(hash_pos, dir, nil)
  if score_step then
    score_step(0.1)
  end
  check("Issue #127: Nur #-Symbole loesen keinen Sieg aus",
    score_step ~= nil and win_calls == 0
      and agitator.level.running == true and agitator.level.symbols == 0,
    string.format("step=%s wins=%d running=%s score=%d",
      tostring(score_step ~= nil), win_calls,
      tostring(agitator.level.running), agitator.level.symbols))

  g.place_graffiti(h_base, dir, nil)
  if score_step then
    score_step(0.1)
  end
  check("Issue #127: Anschliessendes H erreicht das Ziel und loest Sieg aus",
    win_calls == 1 and agitator.level.running == false
      and agitator.level.symbols == 1
      and g.storage[base_key] ~= nil
      and g.storage[base_key].counted == true,
    string.format("wins=%d running=%s score=%d",
      win_calls, tostring(agitator.level.running), agitator.level.symbols))

  agitator.core_hud.clear_hud(hud_player)
  g.clear_all()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  g.storage = saved_storage
  g.objects = saved_objects
  agitator.counted_symbols = saved_counted
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
  agitator.level.time_left = saved_time_left
  cfg.required_symbols = saved_required
  players_list = saved_players
  agitator.win_level = saved_win_level
  minetest.get_node = saved_get_node
  force_protected = saved_protected
  storage_data["graffiti"] = saved_storage_data
end
