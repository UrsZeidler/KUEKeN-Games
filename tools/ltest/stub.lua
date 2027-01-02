-- luacheck: ignore
-- Aus dem bisherigen Behavior-Harness ausgelagerter Engine-/Testcode.
math.atan2 = function(y, x) return math.atan(y, x) end
-- Fester Seed: der Test darf nicht von lupas prozesszufaelligem
-- Startwert abhaengen (Geschlechts-Wuerfe, Spawn-Positionen ...).
math.randomseed(12345)
TagAgitator = {config = {}}
registered_nodes = {}
tr_cache = {}
registered_abms = {}
registered_entities = {}
registered_chatcommands = {}
registered_globalsteps = {}
registered_on_new = {}
mods_loaded_hooks = {}
timeofday_log = {}
registered_on_join = {}
registered_on_leave = {}
registered_on_receive = {}
registered_craftitems = {}
registered_hpchange = {}
registered_on_punchplayer = {}
registered_shutdown = {}
protection_violations = {}
force_protected = false
shown_formspecs = {}
server_privs = { urs = true }
played_sounds = {}
clock = 0
storage_data = {}
vm_written = 0
vm_last = nil
vm_all = {}
log_lines = {}
chat_lines = {}
closed_formspecs = {}
particles_list = {}
particlespawners_list = {}
deleted_particlespawners = {}
next_particlespawner_id = 1
pending = {}
objects_list = {}
players_list = {}
players_by_name = {}
player_lang = {}
translated_strings = {}

function string.split(s, sep)
  sep = sep or ","
  local parts = {}
  for p in s:gmatch("([^" .. sep .. "]+)") do parts[#parts+1] = p end
  if s:sub(-1) == sep then parts[#parts+1] = "" end
  if #parts == 0 then parts[1] = s end
  return parts
end

minetest = {
  get_us_time = function() return math.floor(os.clock() * 1000000) end,
  settings = {get = function() return nil end,
    get_bool = function(_, key, default) return default end},
  log = function(level, msg) log_lines[#log_lines+1] = msg end,
  get_current_modname = function() return current_modname end,
  get_modpath = function(mod) return "mods/" .. mod end,
  get_translator = function(textdomain)
    -- Test-Client simuliert Deutsch: englische Quelltexte via .de.tr der Domain.
    local mod = textdomain or current_modname
    return function(s, ...)
      local args, map = {...}, tr_cache[mod]
      if not map then
        map = {}
        for l in io.lines("mods/" .. mod .. "/locale/" .. mod .. ".de.tr") do
          local e = l:find("=", 1, true)
          if e and l:sub(1, 1) ~= "#" then map[l:sub(1, e - 1)] = l:sub(e + 1) end
        end
        tr_cache[mod] = map
      end
      return (map[s] or s):gsub("@([1-9])", function(n) return tostring(args[tonumber(n)] or "") end)
    end
  end,
  register_entity = function(name, def) registered_entities[name] = def end,
  register_abm = function(def) registered_abms[#registered_abms + 1] = def end,
  register_alias = function() end,
  register_node = function(name, def)
    -- Luanti-Default: solide Nodes sind begehbar (walkable=true), der
    -- Spielcode prueft def.walkable direkt.
    if def.walkable == nil then def.walkable = true end
    registered_nodes[name] = def
  end,
  register_craftitem = function(name, def) registered_craftitems[name] = def end,
  register_tool = function(name, def) end,
  register_chatcommand = function(name, def) registered_chatcommands[name] = def end,
  register_globalstep = function(f) registered_globalsteps[#registered_globalsteps+1] = f end,
  register_on_punchplayer = function(f) registered_on_punchplayer[#registered_on_punchplayer+1] = f end,
  register_on_newplayer = function(f) registered_on_new[#registered_on_new+1] = f end,
  register_on_joinplayer = function(f) registered_on_join[#registered_on_join+1] = f end,
  register_on_leaveplayer = function(f) registered_on_leave[#registered_on_leave+1] = f end,
  show_formspec = function(name, form, spec)
    shown_formspecs[#shown_formspecs+1] = {name = name, form = form, spec = spec} end,
  close_formspec = function(name, form)
    closed_formspecs[#closed_formspecs+1] = {name = name, form = form} end,
  check_player_privs = function(n, privs) return server_privs[n] == true end,
  register_on_player_receive_fields = function(f) registered_on_receive[#registered_on_receive+1] = f end,
  register_on_player_hpchange = function(f) registered_hpchange[#registered_hpchange+1] = f end,
  register_on_shutdown = function(f) registered_shutdown[#registered_shutdown+1] = f end,
  register_on_dignode = function() end,
  register_on_priv_grant = function() end,
  register_on_mods_loaded = function(f) mods_loaded_hooks[#mods_loaded_hooks+1] = f end,
  get_mod_storage = function() return {
    set_string = function(_, k, v) storage_data[k] = v end,
    get_string = function(_, k) return storage_data[k] or "" end,
  } end,
  pos_to_string = function(p) return ("%g,%g,%g"):format(p.x, p.y, p.z) end,
  get_player_information = function(name) return { name = name, lang_code = player_lang[name] or "de" } end,
  get_translated_string = function(lang, s)
    translated_strings[#translated_strings + 1] = { lang = lang, s = s }
    return s end,
  get_connected_players = function() return players_list end,
  get_player_by_name = function(n) return players_by_name[n] end,
  sound_play = function(name, def)
    played_sounds[#played_sounds+1] = {name = name, def = def}
    return -1 end, sound_stop = function() end,
  sound_fade = function() end,
  set_timeofday = function(t) timeofday_log[#timeofday_log+1] = t end,
  get_timeofday = function() return 0.5 end,
  -- echte Signatur: get_node_light(pos [, daylight_factor]) -
  -- kuenstliches Licht = mit Tageslicht 0 (Nacht-Simulation)
  get_node_light = function(_, daylight)
    if daylight == 0 then return 11 end
    return 15
  end,
  after = function(t, f) pending[#pending+1] = {at = clock + t, f = f} end,
  chat_send_player = function(name, msg) chat_lines[#chat_lines+1] = msg end,
  chat_send_all = function(msg) chat_lines[#chat_lines+1] = msg end,
  colorize = function(_, s) return s end,
  is_protected = function() return force_protected end,
  record_protection_violation = function(pos, name)
    protection_violations[#protection_violations+1] = {pos = pos, name = name}
  end,
  get_objects_inside_radius = function(pos, r)
    -- echte Radius-Filterung (wie im Spiel); Objekte ohne Position
    -- (z. B. entfernte) fallen heraus.
    local res = {}
    for _, o in ipairs(objects_list) do
      local ok, p = pcall(function() return o:get_pos() end)
      if ok and p and vector.distance(p, pos) <= r then
        res[#res + 1] = o
      end
    end
    return res
  end,
  add_entity = function(pos, name, staticdata)
    local def = registered_entities[name]
    local ent = {name = name}
    local o = make_object(pos, ent)
    ent.object = o
    if def and def.on_activate then def.on_activate(ent, staticdata) end
    objects_list[#objects_list+1] = o
    return o
  end,
  add_particle = function(p) particles_list[#particles_list + 1] = p end,
  add_particlespawner = function(def)
    local id = next_particlespawner_id
    next_particlespawner_id = next_particlespawner_id + 1
    particlespawners_list[#particlespawners_list + 1] = {id = id, def = def}
    return id
  end,
  delete_particlespawner = function(id, player)
    deleted_particlespawners[#deleted_particlespawners + 1] = {id = id, player = player}
  end,
  remove_node = function() end,
  get_node = function(p)
    local cid = node_at(math.floor(p.x), math.floor(p.y), math.floor(p.z))
    return {name = cid_name[cid] or "air"}
  end,
  registered_nodes = registered_nodes,
  registered_entities = registered_entities,
  is_creative_enabled = function() return false end,
  serialize = function(t)
    local function ser(v)
      if type(v) == "table" then
        local parts = {}
        for k, val in pairs(v) do
          parts[#parts+1] = "[" .. ser(k) .. "]=" .. ser(val)
        end
        return "{" .. table.concat(parts, ",") .. "}"
      elseif type(v) == "string" then
        return string.format("%q", v)
      else
        return tostring(v)
      end
    end
    return ser(t)
  end,
  deserialize = function(s)
    local f = load("return " .. s)
    if not f then return nil end
    local ok, result = pcall(f)
    if ok then return result end
    return nil
  end,
  line_of_sight = function() return true end,
  get_node_or_nil = function(p) return {name = "air"} end,
  get_gametime = function() return clock end,
  get_dir_list = function(_, file)
    local l = {}
    for _, n in ipairs({"agitator_person_sad_1.png", "agitator_person_sad_2.png",
        "agitator_person_sad_3.png", "agitator_person_sad_4.png",
        "agitator_person_sad_5.png", "agitator_person_happy_1.png",
        "agitator_person_happy_2.png", "agitator_person_happy_3.png",
        "agitator_person_happy_4.png", "agitator_person_happy_5.png",
        "agitator_person_sad_f_1.png", "agitator_person_sad_f_2.png",
        "agitator_person_sad_f_3.png", "agitator_person_sad_f_4.png",
        "agitator_person_sad_f_5.png", "agitator_person_happy_f_1.png",
        "agitator_person_happy_f_2.png", "agitator_person_happy_f_3.png",
        "agitator_person_happy_f_4.png", "agitator_person_happy_f_5.png"}) do
      l[#l+1] = n
    end
    return l
  end,
  emerge_area = function(p1, p2, cb)
    for i = 1, 42 do cb(nil, nil, 42 - i) end
  end,
}

node_at = function() return 0 end
cid_name = {}
local cid_by_name = {}
function minetest.get_voxel_manip(p1, p2)
  local emin, emax = p1, p2
  local W, H, D = emax.x-emin.x+1, emax.y-emin.y+1, emax.z-emin.z+1
  local data = {}
  for i = 1, W*H*D do data[i] = 0 end
  local vm = {}
  function vm:get_emerged_area() return emin, emax end
  function vm:get_data() return data end
  function vm:set_data(d) data = d end
  function vm:write_to_map()
    vm_written = vm_written + 1
    local rec = {emin = emin, emax = emax, data = data, W = W, H = H, D = D}
    vm_last = rec
    vm_all[#vm_all + 1] = rec
  end
  function vm:update_map() end
  function vm:set_lighting() end
  function vm:calc_lighting() end
  return vm
end
function minetest.get_content_id(name)
  if cid_by_name[name] then
    return cid_by_name[name]
  end
  cid_name[#cid_name + 1] = name
  cid_by_name[name] = #cid_name
  return #cid_name
end

core = minetest
local function vnew(...)
  -- Explizit uebergebene nil-Komponenten sind ein Fehler (z. B. aus
  -- gescheitertem tonumber) und duerfen nicht still zu 0 werden —
  -- sonst maskiert der Stub ungueltige Eingaben (Review PR #65 P2).
  -- vnew() ohne Argumente (Nullvektor) bleibt erlaubt.
  local n = select("#", ...)
  local a = {...}
  for i = 1, n do
    if a[i] == nil then
      error("vector.new: Komponente " .. i .. " ist nil")
    end
  end
  return {x = a[1] or 0, y = a[2] or 0, z = a[3] or 0}
end
vector = { new=vnew, zero=function() return vnew() end,
  offset=function(p,x,y,z) return vnew(p.x+x,p.y+y,p.z+z) end,
  add=function(a,b) return vnew(a.x+b.x,a.y+b.y,a.z+b.z) end,
  subtract=function(a,b) return vnew(a.x-b.x,a.y-b.y,a.z-b.z) end,
  multiply=function(a,s) return vnew(a.x*s,a.y*s,a.z*s) end,
  length=function(a) return math.sqrt(a.x^2+a.y^2+a.z^2) end,
  normalize=function(a) local l=vector.length(a); if l<1e-9 then return vnew() end return vector.multiply(a,1/l) end,
  distance=function(a,b) return vector.length(vector.subtract(b,a)) end,
  direction=function(a,b) return vector.subtract(b,a) end,
  dot=function(a,b) return a.x*b.x+a.y*b.y+a.z*b.z end,
  round=function(v) return vnew(math.floor(v.x+0.5),math.floor(v.y+0.5),math.floor(v.z+0.5)) end }

function make_object(pos, ent)
  local o = {pos = vnew(pos.x, pos.y, pos.z), removed = false}
  function o:get_pos() return self.pos end
  function o:set_pos(p) self.pos = vnew(p.x, p.y, p.z) end
  function o:move_to(p) self.pos = vnew(p.x, p.y, p.z) end
  function o:get_yaw() return self.yaw or 0 end
  function o:set_yaw(y) self.yaw = y end
  function o:get_velocity() return self.vel or vnew() end
  function o:set_velocity(v) self.vel = vnew(v.x, v.y, v.z) end
  function o:set_acceleration(v) self.acc = v end
  function o:get_acceleration() return vnew() end
  function o:set_animation(frames, speed, blend, loop)
    self.anim_calls = self.anim_calls or {}
    self.anim_calls[#self.anim_calls + 1] = {frames = frames, speed = speed}
  end
  function o:set_properties(p) self.props = p end
  function o:get_properties() return self.props or {} end
  function o:remove() self.removed = true end
  function o:get_luaentity() return ent end
  function o:is_player() return false end
  function o:get_armor_groups() return {} end
  function o:punch() end
  function o:set_rotation(r) self.rot = r end
  function o:get_rotation() return self.rot or {x=0,y=0,z=0} end
  return o
end

function make_item_stack(name)
  local stack = {name = name, meta = {}}
  function stack:get_name() return self.name or "" end
  function stack:is_empty() return self.name == nil or self.name == "" end
  function stack:get_meta() return self.meta end
  function stack.meta:set_string(key, value)
    if value == "" then self[key] = nil else self[key] = tostring(value) end
  end
  function stack.meta:get_string(key) return self[key] or "" end
  return stack
end

function make_player(name, pos)
  local p = {name = name, pos = vnew(pos.x, pos.y, pos.z), hp = 20}
  p.inventory_log = {}
  local meta = {}
  function meta:set_string(k, v) self[k] = tostring(v or "") end
  function meta:get_string(k) return self[k] or "" end
  local inv_main = {}
  local inv_slots = {}
  local inv = {
    contains_item = function(_, list, item) return inv_main[item] == true end,
    add_item = function(_, list, item) inv_main[item] = true; return item end,
    remove_item = function(_, list, item) inv_main[item] = nil end,
    set_stack = function(_, list, index, stack)
      p.inventory_log[#p.inventory_log + 1] = {list = list, index = index, stack = stack}
      inv_slots[index] = stack
      if stack and stack.get_name then inv_main[stack:get_name()] = true end
      if index == (p.wield_index or 1) and p.wielded == nil then
        p.default_wielded = stack
      end
    end,
    get_stack = function(_, list, index) return inv_slots[index] end,
  }
  function p:get_inventory() return inv end
  function p:get_player_name() return self.name end
  function p:get_pos() return self.pos end
  function p:set_pos(np) self.pos = vnew(np.x, np.y, np.z) end
  function p:set_hp(hp) self.hp = hp end
  function p:get_hp() return self.hp end
  function p:hud_add(def) self.hud_n = (self.hud_n or 0) + 1; self["hud"..self.hud_n] = def; return self.hud_n end
  function p:hud_change(id, key, val) if self["hud"..id] then self["hud"..id][key] = val end end
  function p:hud_remove(id) self["hud"..id] = nil end
  function p:hud_set_flags(t) self.hud_flags = t end
  function p:set_sky(t) self.sky = t end
  function p:set_clouds(t) self.clouds = t end
  function p:set_moon(t) self.moon = t end
  function p:set_sun(t) self.sun = t end
  function p:set_stars(t) self.stars = t end
  function p:set_physics_override(t) self.physics = t end
  function p:get_physics_override() return self.physics or {} end
  function p:set_properties(props) self.props = props end
  function p:get_properties() return self.props or {} end
  function p:set_local_animation(idle, walk, dig, walk_dig, fs)
    self.local_anim = { idle = idle, walk = walk, dig = dig, fs = fs }
  end
  function p:get_velocity() return self.vel or vnew() end
  function p:set_animation(frames, speed, blend, loop)
    self.anim = { frames = frames, speed = speed }
  end
  function p:get_player_control() return self.controls or {} end
  function p:set_controls(t) self.controls = t end
  function p:get_meta() return meta end
  function p:set_yaw(y) self.yaw = y end
  function p:set_bone_override(bone, def)
    self.bone_overrides = self.bone_overrides or {}
    self.bone_overrides[bone] = def
    self.bone_log = self.bone_log or {}
    self.bone_log[#self.bone_log + 1] = {bone = bone, def = def}
  end
  function p:get_yaw() return self.yaw or 0 end
  function p:get_look_horizontal() return self.look_yaw or 0 end
  function p:get_look_vertical() return self.look_pitch or 0 end
  function p:get_wielded_item()
    if self.wielded ~= nil then return self.wielded end
    if not self.default_wielded then
      self.default_wielded = make_item_stack("agitator_tag:spray_can")
    end
    return self.default_wielded
  end
  function p:set_wielded_item(s) self.wielded = s end
  function p:get_wield_list() return self.wield_list or "main" end
  function p:get_wield_index() return self.wield_index or 1 end
  function p:get_look_yaw() return 0 end
  function p:get_look_dir() return {x=0,y=0,z=1} end
  function p:is_player() return true end
  return p
end
