#!/usr/bin/env python3
"""Lupa-Smoke- und Verhaltenstest für das K-Agitator-Spiel (KUEKeN Agitator).

Lädt alle Mods des Games in einen Minetest-Stub und prüft den Level-Ablauf
(Levelbau, Spawns, Symbol-Zählung, Timer/Sieg/Niederlage, Sneak-Sichtweite).

Ausführen (Repo-Root):  python3 tools/behavior_test.py
Benötigt:   pip install lupa
"""
import os

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.dirname(HERE)
import lupa
lua = lupa.LuaRuntime(unpack_returned_tuples=True)

# Coverage-Modus (tools/coverage.py): Call-Hook protokolliert, welche
# Mod-Funktionen waehrend des kompletten Testlaufs ausgefuehrt werden.
COVERAGE = bool(os.environ.get("KUEKEN_COVERAGE"))
if COVERAGE:
    lua.globals().__cov_mask = os.environ.get("KUEKEN_COVERAGE_MASK", "cl")
    lua.execute(r'''
_G.__cov = {}
_G.__covlines = {}
_G.__covactive = {}
_G.__covfn = {}
local function __covrec(fn)
  if not fn then return false end
  local rec = _G.__covfn[fn]
  if rec ~= nil then return rec end
  local info = debug.getinfo(3, "SLf")
  if not (info and info.source and info.source:sub(1, 6) == "@mods/") then
    _G.__covfn[fn] = false
    return false
  end
  rec = { src = info.source:sub(2), ln = info.linedefined or -1 }
  _G.__covfn[fn] = rec
  -- Nenner der Zeilen-Coverage: activelines der aufgerufenen Funktion,
  -- einmal pro Funktion. Strukturelle Zeilen sind in activelines per
  -- Konstruktion nicht enthalten (Review PR #67 P1).
  local al = info.activelines
  if al then
    local a = _G.__covactive[rec.src]
    if not a then a = {}; _G.__covactive[rec.src] = a end
    for l in pairs(al) do a[l] = true end
  end
  return rec
end
local function __covhook(ev, line)
  -- "tail call" (Lua 5.4+): bei return foo(...) feuert kein "call"-
  -- Event — ohne diesen Zweig fehlen tail-aufgerufene Funktionen.
  if ev ~= "call" and ev ~= "tail call"
    and not (ev == "line" and line and line > 0) then
    return
  end
  local fn = debug.getinfo(2, "f").func
  local rec = __covrec(fn)
  if not rec then return end
  if ev == "line" then
    local t = _G.__covlines[rec.src]
    if not t then t = {}; _G.__covlines[rec.src] = t end
    t[line] = true
  else
    local t = _G.__cov[rec.src]
    if not t then t = {}; _G.__cov[rec.src] = t end
    t[rec.ln] = true
  end
end
local mask = (_G.__cov_mask or "cl")
debug.sethook(__covhook, mask)
''')

lua.execute(r'''
math.atan2 = function(y, x) return math.atan(y, x) end
-- Fester Seed: der Test darf nicht von lupas prozesszufaelligem
-- Startwert abhaengen (Geschlechts-Wuerfe, Spawn-Positionen ...).
math.randomseed(12345)
TagAgitator = {config = {}}
registered_nodes = {}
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
  get_translator = function()
    return function(s, ...)
      local args = {...}
      return (s:gsub("@([1-9])", function(n)
        return tostring(args[tonumber(n)] or "")
      end))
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
    shown_formspecs[#shown_formspecs+1] = {name = name, form = form, spec = spec}
  end,
  close_formspec = function(name, form)
    closed_formspecs[#closed_formspecs+1] = {name = name, form = form}
  end,
  check_player_privs = function(n, privs) return server_privs[n] == true end,
  register_on_player_receive_fields = function(f)
    registered_on_receive[#registered_on_receive+1] = f
  end,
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
  get_player_information = function(name)
    return { name = name, lang_code = player_lang[name] or "de" }
  end,
  get_translated_string = function(lang, s)
    translated_strings[#translated_strings + 1] = { lang = lang, s = s }
    return s
  end,
  get_connected_players = function() return players_list end,
  get_player_by_name = function(n) return players_by_name[n] end,
  sound_play = function(name, def)
    played_sounds[#played_sounds+1] = {name = name, def = def}
    return -1
  end, sound_stop = function() end,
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

function make_player(name, pos)
  local p = {name = name, pos = vnew(pos.x, pos.y, pos.z), hp = 20}
  local meta = {}
  function meta:set_string(k, v) self[k] = tostring(v or "") end
  function meta:get_string(k) return self[k] or "" end
  local inv_main = {}
  local inv = {
    contains_item = function(_, list, item) return inv_main[item] == true end,
    add_item = function(_, list, item) inv_main[item] = true; return item end,
    remove_item = function(_, list, item) inv_main[item] = nil end,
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
    return { get_name = function() return "tag_agitator:spray_can" end }
  end
  function p:set_wielded_item(s) self.wielded = s end
  function p:get_look_yaw() return 0 end
  function p:get_look_dir() return {x=0,y=0,z=1} end
  function p:is_player() return true end
  return p
end
''')

def p(rel):
    return os.path.join(GAME_ROOT, rel)

MODS = [
    ('tag_agitator', [
        p('mods/tag_agitator/src/config.lua'),
        p('mods/tag_agitator/src/detection.lua'),
        p('mods/tag_agitator/src/police_move.lua'),
        p('mods/tag_agitator/src/police_perception.lua'),
        p('mods/tag_agitator/src/police.lua'),
        p('mods/tag_agitator/src/graffiti.lua'),
        p('mods/tag_agitator/src/painter_path.lua'),
        p('mods/tag_agitator/src/painter.lua'),
        p('mods/tag_agitator/src/hud.lua'),
        p('mods/tag_agitator/src/sprint.lua'),
        p('mods/tag_agitator/src/cop_ai.lua'),
    p('mods/tag_agitator/src/captured.lua'),
        p('mods/tag_agitator/src/commands.lua'),
    ]),
    ('agitator_nodes', [p('mods/agitator_nodes/init.lua')]),
    ('agitator_mapgen', [p('mods/agitator_mapgen/init.lua')]),
    ('agitator_npcs', [p('mods/agitator_npcs/init.lua')]),
    ('agitator_core', [p('mods/agitator_core/init.lua')]),
]
for mod, files in MODS:
    lua.execute(f'current_modname = "{mod}"')
    for f in files:
        with open(f) as fh:
            code = fh.read()
        if COVERAGE:
            # Chunk-Name = Dateipfad, damit der Hook die Aufrufe
            # dateibezogen zuordnen kann.
            rel = os.path.relpath(f, GAME_ROOT)
            lua.execute('local fh = io.open(%r) local c = fh:read("*a") fh:close() assert(load(c, "@%s"))()' % (f, rel))
        else:
            lua.execute(code)
    print(f'LOAD {mod}: OK')

# node_at: aus vm_last lesen
lua.execute(r'''
function node_at(x, y, z)
  local v = vm_last
  if not v then return 0 end
  local e, a = v.emin, v.emax
  if x < e.x or x > a.x or y < e.y or y > a.y or z < e.z or z > a.z then
    return 0
  end
  local W, H = v.W, v.H
  local idx = (z - e.z) * W * H + (y - e.y) * W + (x - e.x) + 1
  return v.data[idx] or 0
end
''')

import re
with open(p('mods/tag_agitator/src/captured.lua')) as f:
    captured_src = f.read()
captured_tex_names = sorted(set(re.findall(r'"([A-Za-z0-9_]+\.png)"', captured_src)))
tex_dirs = [p('mods/agitator_npcs/textures'), p('mods/agitator_core/textures'),
            p('mods/tag_agitator/textures')]
captured_tex_missing = [n for n in captured_tex_names
                        if not any(os.path.exists(os.path.join(d, n))
                                   for d in tex_dirs)]
lua.globals()['captured_tex_missing'] = lua.table(*captured_tex_missing)
lua.globals()['captured_tex_count'] = len(captured_tex_names)

lua.execute(r'''
results = {}
local function check(name, cond, detail)
  results[#results+1] = {name = name, ok = cond, detail = detail or ""}
end

-- Spieler anlegen
local urs = make_player("urs", {x=0, y=20, z=0})
players_list = {urs}
players_by_name = {urs = urs}

-- Level 1 starten
local ok, err = agitator.start_level(1)
check("start_level(1) ok", ok == true, tostring(err))
check("vm_written >= 1", vm_written >= 1, "vm_written=" .. vm_written)
check("running", agitator.level.running == true)
check("time_left = 480", math.abs(agitator.level.time_left - 480) < 0.001,
  tostring(agitator.level.time_left))
check("symbols = 0", agitator.level.symbols == 0)
check("Spieler teleportiert", urs.pos.y == agitator.level.spawn_pos.y,
  ("pos=%d,%d,%d"):format(urs.pos.x, urs.pos.y, urs.pos.z))
check("Dose im Inventar", urs:get_inventory():contains_item("main", "tag_agitator:spray_can"))

-- Spielerzahl-Hinweis: Karte 1 ist fuer 1-4 Spieler notiert, hier ist
-- 1 Spieler anwesend -> Info-Zeile, aber keine Warnung.
local function chat_contains(part)
  for _, l in ipairs(chat_lines) do
    if l:find(part, 1, true) then return true end
  end
  return false
end
check("Karten-Spielerinfo beim Levelstart",
  chat_contains("Karte fuer 1 bis 4 Spieler ausgelegt."))
check("Keine Spielerzahl-Warnung bei passender Zahl",
  not chat_contains("anwesend - Karte ist fuer"))
check("spawn_pos auf Platte", node_at(
  math.floor(agitator.level.spawn_pos.x),
  math.floor(agitator.level.spawn_pos.y - 1),
  math.floor(agitator.level.spawn_pos.z)) ~= 0)

-- Polizei + Passanten gespawnt?
local cops, passants = 0, 0
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "tag_agitator:police" then cops = cops + 1 end
  if e.name == "agitator_npcs:passant" then passants = passants + 1 end
end
check("Cops gespawnt", cops == agitator_mapgen.LEVELS[1].cops, "cops=" .. cops
  .. " erwartet=" .. agitator_mapgen.LEVELS[1].cops)
check("Passanten gespawnt", passants == agitator_mapgen.LEVELS[1].civilians,
  "passants=" .. passants .. " erwartet=" .. agitator_mapgen.LEVELS[1].civilians)

-- Patrouille huepft nicht: stepheight hoch genug fuer Bordsteine, damit
-- Stufen gegangen statt gesprungen werden (wie bei den Passanten).
local police_def = registered_entities["tag_agitator:police"]
local pstep = police_def and police_def.initial_properties
  and police_def.initial_properties.stepheight or 0
check("Polizist steigt Stufen (stepheight >= 1)", pstep >= 1, "stepheight=" .. tostring(pstep))

-- Laternenmast: begehbar fuer Spieler (kollidiert), aber schmale
-- Pfosten-Optik mit breiterer, expliziter Kollisionsbox (Tunneling
-- beim Sprint verhindern); Entities umgehen ihn ueber Sonden bzw.
-- Stuck-Erkennung.
local lantern_def = registered_nodes["agitator_nodes:lantern_post"]
check("Laterne: Mast begehbar (Spieler kollidieren)",
  lantern_def and lantern_def.walkable == true,
  tostring(lantern_def and lantern_def.walkable))
local lcb = lantern_def and lantern_def.collision_box
  and lantern_def.collision_box.fixed and lantern_def.collision_box.fixed[1]
check("Laterne: explizite Kollisionsbox ~0.6 breit",
  lcb and (lcb[4] - lcb[1]) >= 0.5 and (lcb[6] - lcb[3]) >= 0.5,
  lcb and string.format("%.2f x %.2f", lcb[4] - lcb[1], lcb[6] - lcb[3]) or "fehlt")
local lnb = lantern_def and lantern_def.node_box
  and lantern_def.node_box.fixed and lantern_def.node_box.fixed[1]
check("Laterne: schmale Pfosten-Optik",
  lnb and (lnb[4] - lnb[1]) < 0.4 and (lnb[6] - lnb[3]) < 0.4,
  lnb and string.format("%.2f x %.2f", lnb[4] - lnb[1], lnb[6] - lnb[3]) or "fehlt")

-- Passant bekommt Schwerkraft (sonst schwebt er auf Spawnhoehe).
local pass_o = minetest.add_entity({x=2000, y=1, z=0}, "agitator_npcs:passant",
  "2000,1,0")
local pass_acc = pass_o and pass_o.acc
check("Passant: Schwerkraft gesetzt", pass_acc and pass_acc.y < 0,
  tostring(pass_acc and pass_acc.y))

-- Festhaengen (Stub-Objekt bewegt sich nicht): nach ~1.5 s wird der
-- Wegpunkt uebersprungen, statt ewig zu zappeln.
local stuck_o = minetest.add_entity({x=1000, y=1, z=1000}, "tag_agitator:police")
local stuck_ent = stuck_o and stuck_o:get_luaentity()
local stuck_skipped = false
if stuck_ent then
  stuck_ent.waypoints = { vector.new(1060, 1, 1000), vector.new(1040, 1, 1040) }
  stuck_ent.waypoint_index = 1
  stuck_ent.state = "PATROL"
  for i = 1, 12 do police_def.on_step(stuck_ent, 0.2) end
  stuck_skipped = stuck_ent.waypoint_index == 2
end
check("Festhaengen: Wegpunkt wird uebersprungen", stuck_skipped,
  tostring(stuck_ent and stuck_ent.waypoint_index))

-- Passanten-Festhaengen: Stub-Objekt bewegt sich nicht, nach ~1.5 s
-- bekommt der Passant ein neues Ziel (wie bei der Patrouille).
local p_stuck = minetest.add_entity({x=2000, y=1, z=0}, "agitator_npcs:passant",
  "2000,1,0")
local p_ent = p_stuck and p_stuck:get_luaentity()
local passant_def = registered_entities["agitator_npcs:passant"]
local p_retargeted = false
if p_ent then
  p_ent.target = vector.new(2000, 1, 20)
  passant_def.on_step(p_ent, 0.2)
  local old_target = p_ent.target
  -- Erster Branch-Durchlauf setzt nur den Anker, das Retargeting
  -- erfolgt beim zweiten Mal (nach weiteren ~1,5 s Stillstand).
  for i = 1, 18 do passant_def.on_step(p_ent, 0.2) end
  p_retargeted = p_ent.target ~= old_target
end
check("Passant: Festhaengen fuehrt zu neuem Ziel", p_retargeted)

-- Gespawnte Passanten stehen nicht in Mauern/Gebaeuden (Spawn nur auf
-- freien Fuss- und Kopf-Nodes).
local spawn_ok = true
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "agitator_npcs:passant" then
    local sp = o.pos
    local feet = registered_nodes[minetest.get_node(
      {x=math.floor(sp.x), y=math.floor(sp.y + 0.1), z=math.floor(sp.z)}).name]
    local head = registered_nodes[minetest.get_node(
      {x=math.floor(sp.x), y=math.floor(sp.y + 1.1), z=math.floor(sp.z)}).name]
    if (feet and feet.walkable) or (head and head.walkable) then
      spawn_ok = false break
    end
  end
end
check("Passanten: Spawnpunkte frei", spawn_ok)

-- Die Fuss-Sonde darf bei Ruhehoehe y=0.5 (Entities ruhen halb in der
-- Strassenplatte, wie die Polizisten im Spiel-Log) nicht auf der
-- Strasse selbst anschlagen, sonst bleiben alle stehen.
local sp = agitator_mapgen.cop_spawns(1)[1]
local low_o = minetest.add_entity({x=sp.x, y=0.5, z=sp.z}, "agitator_npcs:passant",
  ("%d,%d,%d"):format(sp.x, sp.y, sp.z))
local low_ent = low_o and low_o:get_luaentity()
local low_moves = false
if low_ent then
  low_ent.target = vector.new(sp.x + 20, 0.5, sp.z)
  for i = 1, 5 do passant_def.on_step(low_ent, 0.2) end
  local v = low_o:get_velocity()
  low_moves = math.abs(v.x) > 0.1 or math.abs(v.z) > 0.1
end
check("Passant: Fuss-Sonde bei Ruhehoehe y=0.5", low_moves)

-- Levelgeometrie: Perimeter-Mauer vorhanden (Ecke des Levels)
local origin = agitator_mapgen.level_origin(1)
local s = agitator_mapgen.LEVEL_SIZE
local perimeter_cid = 0
for cid, name in pairs(cid_name) do
  if name == "agitator_nodes:perimeter_brick" then perimeter_cid = cid end
end
local wall_found = false
for x = 0, s do
  if node_at(origin.x + x, 3, origin.z) == perimeter_cid then wall_found = true break end
end
check("Perimeter-Mauer vorhanden", wall_found)

-- Patrouillen-Route: folgt den Strassen (nur Asphalt-Zellen, Segmente
-- achsenparallel, geschlossen genug fuer den zyklischen Ablauf)
local asphalt_cid = 0
for cid, name in pairs(cid_name) do
  if name == "agitator_nodes:asphalt" then asphalt_cid = cid end
end
local route = agitator_mapgen.patrol_route(1,
  agitator_mapgen.cop_spawns(1)[1], 7)
check("Patrouillenroute vorhanden", route ~= nil and #route >= 4,
  route and tostring(#route) or "nil")
local route_on_street, route_axis = true, true
if route then
  for _, wp in ipairs(route) do
    if node_at(math.floor(wp.x), 0, math.floor(wp.z)) ~= asphalt_cid then
      route_on_street = false
    end
  end
  for i = 1, #route do
    local a, b = route[i], route[i % #route + 1]
    if math.floor(a.x) ~= math.floor(b.x)
      and math.floor(a.z) ~= math.floor(b.z) then
      route_axis = false
    end
  end
end
check("Route nur auf Strassen", route_on_street)
check("Route ohne Diagonalen (inkl. Rueckweg zum Start)", route_axis)

-- Stadt-Details (Amenaza-Stil): neue Nodes im gebauten Level vorhanden?
local function count_nodes(vm)
  local counts = {}
  for cid, name in pairs(cid_name) do counts[name] = 0 end
  for _, c in ipairs(vm.data) do
    local n = cid_name[c]
    if n and counts[n] then counts[n] = counts[n] + 1 end
  end
  return counts
end
local function count_in(counts, name) return counts[name] or 0 end
local ind_counts = count_nodes(vm_last)
check("Industrie: Beton und Schotter vorhanden",
  count_in(ind_counts, "agitator_nodes:concrete") > 1000
    and count_in(ind_counts, "agitator_nodes:gravel") > 100,
  string.format("concrete=%d gravel=%d",
    count_in(ind_counts, "agitator_nodes:concrete"),
    count_in(ind_counts, "agitator_nodes:gravel")))
check("Industrie: Fabrikfassaden und Sheddach vorhanden",
  count_in(ind_counts, "agitator_nodes:factory_wall") > 1000
    and count_in(ind_counts, "agitator_nodes:roof_shed") > 1000,
  string.format("factory=%d roof=%d",
    count_in(ind_counts, "agitator_nodes:factory_wall"),
    count_in(ind_counts, "agitator_nodes:roof_shed")))
check("Industrie: Hallentor-Rahmen beidseitig vier Nodes hoch",
  count_in(ind_counts, "agitator_nodes:gate_metal") == 24,
  "gate=" .. count_in(ind_counts, "agitator_nodes:gate_metal"))
check("Industrie: Backstein-Perimeter vorhanden",
  count_in(ind_counts, "agitator_nodes:perimeter_brick") > 1000,
  "brick=" .. count_in(ind_counts, "agitator_nodes:perimeter_brick"))
check("Industrie: Acht Laternen vorhanden",
  count_in(ind_counts, "agitator_nodes:lantern_on") == 8,
  "lantern=" .. count_in(ind_counts, "agitator_nodes:lantern_on"))
check("Industrie: Gruenflaechen ohne Baeume",
  count_in(ind_counts, "agitator_nodes:grass") > 0
    and count_in(ind_counts, "agitator_nodes:tree_leaves") == 0,
  string.format("grass=%d leaves=%d",
    count_in(ind_counts, "agitator_nodes:grass"),
    count_in(ind_counts, "agitator_nodes:tree_leaves")))

local vm_industry = vm_last
agitator_mapgen.build_level(2, function() end)
local node_counts = count_nodes(vm_last)
local function count_of(n) return node_counts[n] or 0 end
check("Bordsteine vorhanden", count_of("agitator_nodes:curb") > 100,
  "curb=" .. count_of("agitator_nodes:curb"))
check("Pflaster vorhanden", count_of("agitator_nodes:cobble") > 100,
  "cobble=" .. count_of("agitator_nodes:cobble"))
check("Fenster vorhanden",
  count_of("agitator_nodes:window") + count_of("agitator_nodes:window_lit") > 30,
  "window=" .. count_of("agitator_nodes:window") .. " lit="
    .. count_of("agitator_nodes:window_lit"))
check("Laternen vorhanden", count_of("agitator_nodes:lantern_on") >= 12,
  "lantern=" .. count_of("agitator_nodes:lantern_on"))
check("Baeume vorhanden", count_of("agitator_nodes:tree_leaves") >= 8,
  "leaves=" .. count_of("agitator_nodes:tree_leaves"))
check("Fassaden-Palette genutzt",
  count_of("agitator_nodes:wall_cream") + count_of("agitator_nodes:wall_ochre")
    + count_of("agitator_nodes:wall_terra")
    + count_of("agitator_nodes:wall_slate") > 200,
  "palette=" .. (count_of("agitator_nodes:wall_cream")
    + count_of("agitator_nodes:wall_ochre")
    + count_of("agitator_nodes:wall_terra")
    + count_of("agitator_nodes:wall_slate")))
check("Sockel vorhanden", count_of("agitator_nodes:rusticated") > 50,
  "rusticated=" .. count_of("agitator_nodes:rusticated"))
check("Gesims vorhanden", count_of("agitator_nodes:cornice") > 50,
  "cornice=" .. count_of("agitator_nodes:cornice"))
vm_last = vm_industry

-- Graffiti-Zaehlung: innerhalb Level
local inside = vector.new(origin.x + 20, 1, origin.z + 20)
local before = agitator.level.symbols
local ok1 = TagAgitator.graffiti.place_graffiti(inside, {x=0,y=0,z=1}, "urs")
check("place_graffiti innen ok", ok1 == true)
check("Symbol gezaehlt", agitator.level.symbols == before + 1,
  "symbols=" .. agitator.level.symbols)

-- ausserhalb Level: nicht gezaehlt
local outside = vector.new(origin.x - 500, 1, origin.z)
local ok2 = TagAgitator.graffiti.place_graffiti(outside, {x=0,y=0,z=1}, "urs")
check("place_graffiti ausserhalb ok", ok2 == true)
check("ausserhalb nicht gezaehlt", agitator.level.symbols == before + 1,
  "symbols=" .. agitator.level.symbols)

-- Passant wird gluecklich in Graffiti-Naehe
local passant = nil
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "agitator_npcs:passant" then passant = e break end
end
local happy_before = passant.happy
-- Passant neben das Graffiti teleportieren
passant.object:set_pos(inside)
registered_entities["agitator_npcs:passant"].on_step(passant, 2.0)
check("Passant gluecklich nahe Graffiti", passant.happy == true)
local tex = passant.object.props and passant.object.props.textures
check("Textur gewechselt", tex and tostring(tex[1]):find("^agitator_person_happy_") ~= nil,
  tostring(tex and tex[1]))

-- Timer-Globalstep: Zeit laeuft ab
local tl = agitator.level.time_left
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("Timer zaehlt runter", agitator.level.time_left == tl - 0.5)

-- Sieg: genug Symbole
agitator.level.symbols = agitator_mapgen.LEVELS[1].required_symbols
local win_sounds_before = #played_sounds
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("win_level ausgeloest", agitator.level.running == false)
check("Auto-Next geplant", #pending > 0)

-- Sieg-Jingle: win_level spielt einen Theme-Song (win_theme*)
local jingle = nil
for i = win_sounds_before + 1, #played_sounds do
  if played_sounds[i].name:find("^win_theme") then jingle = played_sounds[i].name end
end
check("Sieg-Jingle gespielt", jingle ~= nil, tostring(jingle))

-- Auto-Next: Level 2 starten
for _, p in ipairs(pending) do p.f() end
check("Level 2 gestartet", agitator.current_level == 2)
check("Level 2 laeuft", agitator.level.running == true)

-- Auto-Next-Race: Sieg in Level 2, dann manuell Level 1 starten -
-- der pending Advance darf das nicht ueberschreiben.
agitator.level.symbols = agitator_mapgen.LEVELS[2].required_symbols
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Auto-Advance nach Sieg geplant", #pending > 0)
local ok2, err2 = agitator.start_level(1)
check("Manueller Levelstart im Sieg-Fenster ok", ok2 == true, tostring(err2))
for _, p in ipairs(pending) do p.f() end
check("Auto-Advance ueberschreibt manuellen Start nicht",
  agitator.current_level == 1, tostring(agitator.current_level))
-- Zustand fuer die Folge-Tests wiederherstellen (Level 2 aktiv)
agitator.start_level(2)
for _, p in ipairs(pending) do p.f() end
check("Level 2 wieder aktiv", agitator.current_level == 2
  and agitator.level.running == true)

-- Niederlage: Zeit ablaufen lassen
agitator.level.time_left = 0.2
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("lose_level bei Zeit 0", agitator.level.running == false)
local lost = false
for _, c in ipairs(chat_lines) do
  if c:find("verloren") then lost = true end
end
check("Verloren-Nachricht", lost)

-- Sneak-Sichtweite
local det = TagAgitator.detection
local op = {x=0, y=1, z=0}
local tp = {x=0, y=1, z=4.9}
local seen_stand = det.can_see(op, 0, tp, nil)
urs:set_pos(tp)
urs:set_controls({sneak = true})
local seen_sneak_near = det.can_see(op, 0, tp, urs)
local seen_sneak_far = det.can_see(op, 0, {x=0, y=1, z=7}, urs)
check("Sneak: nah sichtbar", seen_sneak_near == true)
check("Sneak: weit unsichtbar", seen_sneak_far == false)
check("Sneak-Faktor wirkt (weit > 4*range geprueft)", seen_stand ~= nil)

-- Sprint: E (aux1) beschleunigt, Loslassen setzt zurueck
urs:set_physics_override({ speed = 1.0 })
urs:set_controls({ aux1 = true })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Sprint: E beschleunigt", urs.physics and urs.physics.speed ==
  TagAgitator.config.sprint_speed,
  tostring(urs.physics and urs.physics.speed))
urs:set_controls({ aux1 = false })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Sprint: Loslassen setzt zurueck",
  urs.physics and urs.physics.speed == 1.0,
  tostring(urs.physics and urs.physics.speed))

-- Spieler-Figur: Join-Callback setzt Mesh-Charakter mit Hoodie-Skin
-- und lokale Animation (person.b3d-Layout: stehen 0..24, laufen 24..72).
urs.props = nil
urs.local_anim = nil
for _, f in ipairs(registered_on_join) do f(urs) end
check("Spieler-Figur: Mesh gesetzt", urs.props and urs.props.mesh
  == "agitator_player.b3d", tostring(urs.props and urs.props.mesh))
check("Spieler-Figur: Hoodie-Textur", urs.props and urs.props.textures
  and urs.props.textures[1] == "agitator_player_hoodie.png",
  tostring(urs.props and urs.props.textures
  and urs.props.textures[1]))
check("Spieler-Figur: lokale Animation", urs.local_anim ~= nil
  and urs.local_anim.walk and urs.local_anim.walk.x == 24,
  tostring(urs.local_anim and urs.local_anim.walk and urs.local_anim.walk.x))
local texf = io.open(minetest.get_modpath("agitator_core")
  .. "/textures/agitator_player_hoodie.png", "rb")
check("Hoodie-Textur vorhanden", texf ~= nil)
if texf then texf:close() end
local modelf = io.open(minetest.get_modpath("agitator_core")
  .. "/models/agitator_player.b3d", "rb")
check("Spieler-Modell vorhanden", modelf ~= nil)
if modelf then modelf:close() end

-- Hauptmenü-Musik: Luanti liest menu/theme.ogg direkt aus dem Spielordner
-- (kein Mod-Code); hier nur pruefen, dass die Datei da ist.
local themef = io.open("menu/theme.ogg", "rb")
check("Hauptmenü-Musik vorhanden (menu/theme.ogg)", themef ~= nil)
if themef then themef:close() end

-- Uebersichtskarte: HUD-Bild beim Join, Karten-Grundriss + Markierungen
-- (Polizisten, andere Spieler) im Wahrnehmungsradius, Update per Globalstep.
local map_base_ok = true
for i = 1, 10 do
  local mf = io.open(minetest.get_modpath("agitator_mapgen")
    .. "/textures/agitator_mapgen_minimap_level" .. i .. ".png", "rb")
  if not mf then map_base_ok = false else mf:close() end
end
check("Karten-Grundriss-Texturen vorhanden (Level 1-10)", map_base_ok)
local map_player = make_player("map_test", {x=12, y=1, z=12})
players_list[#players_list+1] = map_player
for _, f in ipairs(registered_on_join) do f(map_player) end
check("Standard-Minimap ausgeblendet",
  map_player.hud_flags and map_player.hud_flags.minimap == false)
local map_hud = nil
for i = 1, map_player.hud_n or 0 do
  local d = map_player["hud"..i]
  if d.type == "image" and d.name == "agitator_minimap" then map_hud = d end
end
check("Karten-HUD-Element angelegt", map_hud ~= nil)
local function fake_obj(pos)
  local o = {}
  function o:get_pos() return pos end
  return o
end
-- Die Minimap iteriert seit Issue #49 die eigene Polizei-Registry
-- (TagAgitator.police.active) statt minetest.object_refs. Der Test
-- fuellt die Registry direkt mit Attrappen, damit objects_list (und
-- damit andere Tests) unberuehrt bleibt; danach wird restauriert.
-- Backup ohne "local": das Chunk-Limit von 200 Locals ist sonst erreicht.
police_active_backup = TagAgitator.police.active
TagAgitator.police.active = {
  [fake_obj({x=20, y=1, z=12})] = true,
  [fake_obj({x=90, y=1, z=12})] = true,
}
local map_other = make_player("map_other", {x=15, y=1, z=12})
players_list[#players_list+1] = map_other
local old_level = agitator.current_level
agitator.current_level = 1
local mtex = agitator.minimap_texture(map_player)
agitator.current_level = old_level
local function count(s, needle)
  local n, from = 0, 1
  while true do
    local i = s:find(needle, from, true)
    if not i then return n end
    n = n + 1
    from = i + #needle
  end
end
check("Karte zeigt Grundriss des Levels",
  mtex ~= nil and mtex:sub(1, 9) == "[combine:"
  and mtex:find("agitator_mapgen_minimap_level1.png", 1, true) ~= nil)
check("Polizist im Radius sichtbar",
  mtex ~= nil and count(mtex, "agitator_core_minimap_dot_police.png") == 1)
check("Anderer Spieler im Radius sichtbar",
  mtex ~= nil and count(mtex, "agitator_core_minimap_dot_player.png") >= 1)
check("Eigene Position mittig",
  mtex ~= nil and count(mtex, "agitator_core_minimap_dot_self.png") == 1)
-- Gespruehte Symbole erscheinen auf der Karte (im ganzen Kartenfenster).
--current_level explizit auf 1: die Karte zeigt nur Symbole des
-- aktiven Levels (Storage ist weltweit), die Test-Symbole liegen in 1.
TagAgitator.graffiti.clear_all()
agitator.current_level = 1
TagAgitator.graffiti.place_graffiti({x=16, y=1, z=12}, {x=0, y=0, z=1}, nil)
TagAgitator.graffiti.place_graffiti({x=60, y=1, z=80}, {x=0, y=0, z=1}, nil)
local tag_tex = agitator.minimap_texture(map_player)
agitator.current_level = old_level
check("Gespruehtes Symbol auf der Karte",
  tag_tex ~= nil and count(tag_tex, "agitator_core_minimap_dot_tag.png") == 1)
TagAgitator.graffiti.clear_all()
agitator.current_level = 1
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("Karte aktualisiert per Globalstep",
  map_hud.text ~= nil and map_hud.text:sub(1, 9) == "[combine:"
  and map_hud.text:find("agitator_core_minimap_dot_police.png", 1, true) ~= nil)
agitator.current_level = old_level
TagAgitator.police.active = police_active_backup

-- Spruehen: Taste halten oder Abbruch (dann kein Symbol, Cooldown frei)
TagAgitator.graffiti.clear_all()
local spray_wall = vector.new(16, 1, 12)
local spray_pt = {type = "node", under = spray_wall,
  above = vector.new(16, 1, 13)}
local function run_new_pending(from)
  local list = {}
  for i = from, #pending do list[#list+1] = pending[i] end
  for i = from, #pending do pending[i] = nil end
  for _, p in ipairs(list) do p.f() end
end

-- Abbruch: Taste losgelassen -> kein Symbol, Cooldown freigegeben,
-- Dosen-Sound gestoppt
urs:set_controls({ LMB = true })
local sound_stops = {}
local orig_sound_stop = minetest.sound_stop
minetest.sound_stop = function(h) sound_stops[#sound_stops+1] = h end
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
local aborted = TagAgitator.graffiti.active["urs"] ~= nil
urs:set_controls({})
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
aborted = aborted and TagAgitator.graffiti.active["urs"] == nil
minetest.sound_stop = orig_sound_stop
local cooldown_free = (TagAgitator.graffiti.cooldowns["urs"] or 0) == 0
check("Spruehen: Abbruch bei losgelassener Taste", aborted)
check("Spruehen: Cooldown nach Abbruch frei", cooldown_free)
check("Spruehen: Sound beim Abbruch gestoppt", #sound_stops >= 1)

-- Abbruch ohne Spieler-Objekt (Ausloggen/Rejoin-Rest): cancel_spray(nil)
-- ist ein No-op (ohne Namen nichts abbrechbar) und der Globalstep mit
-- verschwundenem Spieler bricht per Name ab – beides ohne Absturz.
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
local job_there = TagAgitator.graffiti.active["urs"] ~= nil
TagAgitator.graffiti.cancel_spray(nil)
local still_there = TagAgitator.graffiti.active["urs"] ~= nil
-- Spieler verschwindet (Stub liefert nil) -> Globalstep bricht per Name ab
local orig_by_name = minetest.get_player_by_name
minetest.get_player_by_name = function(n) return nil end
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
minetest.get_player_by_name = orig_by_name
local nil_safe = job_there and still_there
  and TagAgitator.graffiti.active["urs"] == nil
check("Spruehen: Abbruch ohne Spieler-Objekt crash-frei", nil_safe,
  string.format("job=%s active=%s", tostring(job_there),
    tostring(TagAgitator.graffiti.active["urs"])))
TagAgitator.graffiti.active["urs"] = nil
TagAgitator.graffiti.cooldowns["urs"] = nil

-- Erfolg: Taste durchgehend gehalten -> Symbol erscheint
local n0 = #pending
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
local running = TagAgitator.graffiti.active["urs"] ~= nil
urs:set_controls({ LMB = true })
for i = 1, 6 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  run_new_pending(n0)
  n0 = #pending
end
local sprayed = TagAgitator.graffiti.storage[minetest.pos_to_string(spray_wall)] ~= nil
check("Spruehen: Vorgang gestartet", running)
check("Spruehen: Symbol bei gehaltener Taste gesprueht", sprayed)
TagAgitator.graffiti.clear_all()

-- Abbruch bei Waffenwechsel: Dose aus der Hand gelegt (Slot gewechselt)
-- -> Vorgang bricht ab, kein Symbol.
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
urs:set_controls({ LMB = true })
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
urs:set_wielded_item({ get_name = function() return "default:dirt" end })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
urs:set_wielded_item(nil)
local wield_aborted = TagAgitator.graffiti.active["urs"] == nil
  and TagAgitator.graffiti.storage[minetest.pos_to_string(spray_wall)] == nil
check("Spruehen: Abbruch bei Waffenwechsel", wield_aborted)
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil

-- Abbruch beim Drehen: deutliche Blick-Aenderung waehrend des Spruehens
-- -> Vorgang bricht ab (das Symbol waere sonst am Start-Block).
urs:set_controls({ LMB = true })
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
urs.look_yaw = 1.0
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
urs.look_yaw = 0
local turn_aborted = TagAgitator.graffiti.active["urs"] == nil
  and TagAgitator.graffiti.storage[minetest.pos_to_string(spray_wall)] == nil
check("Spruehen: Abbruch beim Drehen", turn_aborted)
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil

-- Symbol-Abstand: im Level mit Meta "! abstand" zaehlt ein zweites
-- Symbol im Umkreis eines gezaehlten nicht (Regression-Check).
do
local old_level = agitator.current_level
local old_running = agitator.level.running
local old_symbols = agitator.level.symbols
agitator.current_level = 2
agitator.level.running = true
agitator.level.symbols = 0
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
local base_x = 300 + 16
local p1 = vector.new(base_x, 1, 12)
local p2 = vector.new(base_x, 1, 20)
local p3 = vector.new(base_x, 1, 60)
chat_lines = {}
TagAgitator.graffiti.place_graffiti(p1, vector.new(0, 0, 1), "urs")
TagAgitator.graffiti.place_graffiti(p2, vector.new(0, 0, 1), "urs")
local too_close = agitator.level.symbols == 1
  and chat_contains("zu nah")
TagAgitator.graffiti.place_graffiti(p3, vector.new(0, 0, 1), "urs")
local far_counted = agitator.level.symbols == 2
check("Abstand: zu nah gespruehtes Symbol zaehlt nicht",
  too_close and far_counted,
  tostring(agitator.level.symbols) .. "/chat=" .. tostring(too_close))
agitator.current_level = old_level
agitator.level.running = old_running
agitator.level.symbols = old_symbols
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
end

-- Sprint-Ausdauer: 50 Bloecke Rennen, dann Erschoepfung (Sprint gesperrt,
-- Rennbalken sichtbar), danach Erholung und Sprint wieder frei.
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.active["urs"] = nil
urs:set_pos({x = 3000, y = 1, z = 0})
urs:set_controls({ aux1 = true })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end  -- last_pos saeern
local exhausted_now = false
for i = 1, 60 do
  urs:set_pos({x = 3000 + i, y = 1, z = 0})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  if TagAgitator.sprint.exhausted("urs") then exhausted_now = true break end
end
local sp_speed = 0
if exhausted_now then
  -- Ab dem naechsten Schritt greift die Sperre (aux1 weiter gehalten)
  urs:set_pos({x = 3000, y = 1, z = 0})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  sp_speed = (urs.physics or {}).speed
end
local stamina_hud = false
for k = 1, (urs.hud_n or 0) do
  local def = urs["hud"..k]
  if def and def.name == "tag_agitator_stamina_fg" then stamina_hud = true end
end
check("Sprint: Erschoepfung nach Rennweg", exhausted_now
  and TagAgitator.sprint.stamina_of("urs")
    < TagAgitator.sprint.stamina_max() * 0.2,
  string.format("exhausted=%s stamina=%.2f", tostring(exhausted_now),
    TagAgitator.sprint.stamina_of("urs")))
check("Sprint: gesperrt bei Erschoepfung (speed 1.0)", sp_speed == 1.0,
  tostring(sp_speed))
check("Sprint: Rennbalken sichtbar", stamina_hud)
do
local stamina_label = nil
for k = 1, (urs.hud_n or 0) do
  local def = urs["hud"..k]
  if def and def.name == "tag_agitator_stamina_label"
      and def.text and def.text:find("%%") then
    stamina_label = def.text
  end
end
check("Sprint: Prozentanzeige im Rennbalken", stamina_label ~= nil,
  tostring(stamina_label))
end

-- Erholung: Taste loslassen, Sprint ab 20 % wieder frei
urs:set_controls({})
for i = 1, 120 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  if not TagAgitator.sprint.exhausted("urs") then break end
end
local recovered = TagAgitator.sprint.stamina_of("urs")
  >= TagAgitator.sprint.stamina_max() * 0.2 - 0.01
urs:set_controls({ aux1 = true })
urs:set_pos({x = 3010, y = 1, z = 0})
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
local sp_speed2 = (urs.physics or {}).speed
check("Sprint: Erholung gibt Sprint wieder frei",
  recovered and sp_speed2 > 1.0, tostring(sp_speed2))
urs:set_controls({})
TagAgitator.hud.hide_stamina(urs)

-- Gefangenenzustand: Verhaftung macht zum Passanten (keine Steuerung,
-- Passanten-Optik), frei nach Absitzzeit oder an einem Symbol vorbei.
urs:set_pos(agitator.level.spawn_pos)
urs:set_hp(20)
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
local arrested = TagAgitator.police.arrest_player(urs)
check("Verhaftung startet Gefangenenzustand", arrested == true
  and TagAgitator.captured.is_captured("urs"))
check("Gefangen: Physik eingefroren", (urs.physics or {}).speed == 0,
  tostring((urs.physics or {}).speed))
check("Gefangen: Passanten-Optik", urs.props and urs.props.mesh == "person.b3d",
  tostring(urs.props and urs.props.mesh))
check("Gefangen: Meta gesetzt",
  urs:get_meta():get_string("tag_agitator_captured") ~= "")
check("Gefangen: keine erneute Verhaftung",
  TagAgitator.police.arrest_player(urs) == false)
-- Verhaftung snappt sofort auf die Spieler-Anker-Hoehe (Oberflaeche
-- - 0.5, Engine-Anker liegt einen halben Node unter den visuellen
-- Fuessen): Der Spawn-Teleport (Node-Decke) wuerde sonst bis zum
-- ersten Wanderschritt schweben lassen (Issue #27).
check("Gefangen: Verhaftung sofort am Spieler-Anker",
  math.abs(urs.pos.y - (agitator.level.spawn_pos.y - 0.5)) < 0.051,
  string.format("spawn=%.2f anker=%.2f jetzt=%.2f",
    agitator.level.spawn_pos.y, agitator.level.spawn_pos.y - 0.5,
    urs.pos.y))

-- Sprint-Globalstep fasst die Physik nicht an, Spruehen ist blockiert.
urs:set_controls({ aux1 = true })
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Gefangen: Sprint ignoriert Gefangene", (urs.physics or {}).speed == 0,
  tostring((urs.physics or {}).speed))
urs:set_controls({})
TagAgitator.graffiti.on_use_spray(nil, urs, spray_pt, "LMB")
check("Gefangen: Spruehen blockiert",
  TagAgitator.graffiti.active["urs"] == nil)

-- Die KI bewegt den Gefangenen wie einen Passanten (set_pos-Wandern).
-- Dabei bleibt die gemeldete Geschwindigkeit null: die Beobachter-
-- Animation muss das Positionsdelta erkennen (Issue #32, P1 Review #33).
local cap0 = {x = urs.pos.x, y = urs.pos.y, z = urs.pos.z}
cap_walk_seen = false
for i = 1, 40 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  if urs.anim and urs.anim.frames and urs.anim.frames.x == 24 then
    cap_walk_seen = true
  end
end
local cap_moved = vector.distance(
  vector.new(cap0.x, 0, cap0.z), vector.new(urs.pos.x, 0, urs.pos.z)) > 0.5
check("Gefangen: Passant wandert", cap_moved,
  string.format("%.2f", vector.distance(
    vector.new(cap0.x, 0, cap0.z), vector.new(urs.pos.x, 0, urs.pos.z))))
check("Gefangen: set_pos-Wandern als Laufen animiert (Issue #32)",
  cap_walk_seen, tostring(cap_walk_seen))

-- Issue #27: Server-Position der getarnten Figur haengt ueber dem Boden
-- (Client-Abweichung beim Verhaftungs-Teleport) - das Wandern muss sie
-- auf die begehbare Flaeche zurueckziehen, nicht bei der alten Hoehe
-- pinnen (fuer andere Spieler war die Figur sonst sichtbar am Schweben).
do
local ground_y = cap0.y
urs:set_pos({x = urs.pos.x, y = urs.pos.y + 1.2, z = urs.pos.z})
local hover_y = urs.pos.y
for i = 1, 40 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
end
check("Gefangen: schwebende Tarn-Figur wird auf den Boden gezogen",
  urs.pos.y < hover_y
    and math.abs(urs.pos.y - ground_y) < 0.051,
  string.format("ground=%.2f hover=%.2f jetzt=%.2f",
    ground_y, hover_y, urs.pos.y))
-- Grosse Abweichung (Repro aus dem Review PR #31, P2: 3,2 Nodes) -
-- auch sie muss auf die Strasse zurueckgezogen werden, nicht nur
-- Abweichungen bis 2 Nodes.
urs:set_pos({x = urs.pos.x, y = urs.pos.y + 3.2, z = urs.pos.z})
local hover2_y = urs.pos.y
for i = 1, 40 do
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
end
check("Gefangen: 3,2-Nodes-Schweben wird ebenfalls korrigiert",
  urs.pos.y < hover2_y
    and math.abs(urs.pos.y - ground_y) < 0.051,
  string.format("ground=%.2f hover=%.2f jetzt=%.2f",
    ground_y, hover2_y, urs.pos.y))
end
local captured_hud = false
for k = 1, (urs.hud_n or 0) do
  local def = urs["hud"..k]
  if def and def.name == "tag_agitator_captured_fg" then captured_hud = true end
end
check("Gefangen: Balken sichtbar", captured_hud)

-- Frei durch Symbol-Naehe
TagAgitator.graffiti.place_graffiti(
  vector.new(urs.pos.x, urs.pos.y, urs.pos.z + 1), {x=0, y=0, z=1}, nil)
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("Gefangen: Symbol befreit", not TagAgitator.captured.is_captured("urs"))
check("Gefangen: Optik restauriert",
  urs.props and urs.props.mesh == "agitator_player.b3d",
  tostring(urs.props and urs.props.mesh))
check("Gefangen: Physik wieder frei", (urs.physics or {}).speed == 1.0,
  tostring((urs.physics or {}).speed))
check("Gefangen: Meta geloescht",
  urs:get_meta():get_string("tag_agitator_captured") == "")
TagAgitator.graffiti.clear_all()

-- Frei durch Ablauf der Absitzzeit (debug_state spult vor)
urs:set_hp(20)
TagAgitator.police.arrest_player(urs)
local cap_st = TagAgitator.captured.debug_state("urs")
check("Gefangen: Zustand abfragbar", cap_st ~= nil)
if cap_st then cap_st.until_ts = os.time() - 1 end
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Gefangen: Absitzzeit befreit",
  not TagAgitator.captured.is_captured("urs"))

-- Verlaengerte Absitzzeit (+60 s Widerstand): Dauer wird gemessen,
-- damit der HUD-Balken richtig skaliert (nicht dauerhaft 100 %).
TagAgitator.police.arrest_player(urs, 60)
local cap_ext = TagAgitator.captured.debug_state("urs")
local expected_dur = math.floor(TagAgitator.config.captured_time) + 60
check("Gefangen: verlaengerte Dauer gemessen", cap_ext ~= nil
  and cap_ext.duration == expected_dur,
  string.format("duration=%s erwartet=%d",
    tostring(cap_ext and cap_ext.duration), expected_dur))
TagAgitator.captured.release(urs, "reset")

-- Rejoin: Tarnung bleibt erhalten (agitator_core-Join ruft reapply)
urs:set_hp(20)
TagAgitator.police.arrest_player(urs)
urs:set_physics_override({ speed = 1.15 })
urs.props = nil
for _, f in ipairs(registered_on_join) do f(urs) end
check("Gefangen: Rejoin stellt Tarnung wieder her",
  TagAgitator.captured.is_captured("urs")
  and urs.props and urs.props.mesh == "person.b3d"
  and (urs.physics or {}).speed == 0,
  string.format("captured=%s mesh=%s speed=%s",
    tostring(TagAgitator.captured.is_captured("urs")),
    tostring(urs.props and urs.props.mesh),
    tostring((urs.physics or {}).speed)))

-- release_all (Levelstart)
TagAgitator.captured.release_all()
check("Gefangen: release_all befreit",
  not TagAgitator.captured.is_captured("urs"))
TagAgitator.hud.hide_captured(urs)

-- Geschlecht & Skins: weibliche Varianten fuer Passanten, Spielerin,
-- Polizistin vorhanden (tools/gen_textures.py).
local function file_exists(p)
  local f = io.open(p, "rb")
  if f then f:close() return true end
  return false
end
local npcs_tx = minetest.get_modpath("agitator_npcs") .. "/textures/"
local core_tx = minetest.get_modpath("agitator_core") .. "/textures/"
local tag_tx = minetest.get_modpath("tag_agitator") .. "/textures/"
check("Weibliche Skins vorhanden",
  file_exists(npcs_tx .. "agitator_person_sad_f_1.png")
  and file_exists(npcs_tx .. "agitator_person_happy_f_1.png")
  and file_exists(core_tx .. "agitator_player_hoodie_f.png")
  and file_exists(tag_tx .. "police_skin_f.png"))

-- Passant: weibliche Skins, Stimmungswechsel bleibt im Geschlecht
local pf_o = minetest.add_entity({x=2000, y=1, z=60}, "agitator_npcs:passant",
  "2000,1,60")
local pf_ent = pf_o and pf_o:get_luaentity()
local pf_ok = false
if pf_ent then
  passant_def.on_activate(pf_ent, "2000,1,60")
  pf_ent.female = true
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.place_graffiti({x=2000, y=1, z=61}, {x=0, y=0, z=1}, nil)
  passant_def.on_step(pf_ent, 2.0)
  local t1 = pf_ent._texture or ""
  TagAgitator.graffiti.clear_all()
  passant_def.on_step(pf_ent, 2.0)
  local t2 = pf_ent._texture or ""
  pf_ok = t1:find("happy_f_", 1, true) ~= nil
    and t2:find("_f_", 1, true) ~= nil
    and t2:find("happy", 1, true) == nil
end
check("Passant: weibliche Skins (sad + happy)", pf_ok,
  pf_ent and tostring(pf_ent._texture) or "nil")

-- Polizist: Geschlecht gesetzt, Textur passend (f-Variante bei weiblich)
local cop = TagAgitator.police.spawn({x=2500, y=1, z=0}, {})
local cop_ent = cop and cop:get_luaentity()
local cop_tex = cop_ent and cop_ent.object.props
  and cop_ent.object.props.textures and cop_ent.object.props.textures[1]
check("Polizist: Geschlecht gesetzt", cop_ent and cop_ent.female ~= nil,
  tostring(cop_ent and cop_ent.female))
check("Polizist: Textur passend zum Geschlecht",
  cop_tex ~= nil
  and ((cop_ent.female and cop_tex == "police_skin_f.png")
    or (not cop_ent.female and cop_tex == "police_skin.png")),
  tostring(cop_tex) .. " female=" .. tostring(cop_ent and cop_ent.female))

-- Spielerin: Formspec beim ersten Join, Wahl legt Meta und Skin fest
local gplayer = make_player("gina", {x=0, y=1, z=0})
players_list[#players_list+1] = gplayer
players_by_name["gina"] = gplayer
local n0g = #pending
for _, f in ipairs(registered_on_join) do f(gplayer) end
for i = n0g + 1, #pending do pending[i].f() end
local fs_shown = false
for _, s in ipairs(shown_formspecs) do
  if s.name == "gina" and s.form == "agitator:gender" then fs_shown = true end
end
check("Geschlecht: Auswahl beim ersten Join", fs_shown)
gplayer.props = nil
for _, f in ipairs(registered_on_receive) do
  f(gplayer, "agitator:gender", { female = true })
end
check("Geschlecht: Wahl in Meta", agitator.player_gender(gplayer) == "f")
check("Geschlecht: weiblicher Spieler-Skin", gplayer.props
  and gplayer.props.textures
  and gplayer.props.textures[1] == "agitator_player_hoodie_f.png",
  tostring(gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1]))

-- Gefangene Spielerin bekommt weibliche Passanten-Tarnung
gplayer:set_hp(20)
TagAgitator.police.arrest_player(gplayer)
local gtex = gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1]
check("Gefangen: weibliche Tarnung", gplayer.props
  and gplayer.props.mesh == "person.b3d"
  and gtex and gtex:find("sad_f", 1, true) ~= nil, tostring(gtex))
TagAgitator.captured.release_all()
check("Gefangen: Freilassung beachtet Geschlecht",
  gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1] == "agitator_player_hoodie_f.png",
  tostring(gplayer.props and gplayer.props.textures
  and gplayer.props.textures[1]))

-- Maler: Polizist an einem Symbol vorbei -> er ruft den Maler, der
-- kommt und das Symbol (und den Score) entfernt.
TagAgitator.graffiti.clear_all()
agitator.level.running = true
agitator.level.time_left = 300
agitator.level.symbols = 0
local lvl_origin = agitator_mapgen.level_origin(agitator.current_level)
local sp2 = agitator_mapgen.street_points(agitator.current_level)[1]
local sym_pos = vector.new(sp2.x, 1, sp2.z)
local sym_key = minetest.pos_to_string(sym_pos)
TagAgitator.graffiti.place_graffiti(sym_pos, {x=0, y=0, z=1}, nil)
check("Maler: Symbol gezaehlt", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
local cop2 = TagAgitator.police.spawn(
  vector.new(sym_pos.x + 2, 1, sym_pos.z), {})
local cop2_ent = cop2 and cop2:get_luaentity()
local painter = nil
for i = 1, 20 do
  police_def.on_step(cop2_ent, 0.2)
  if not painter then
    for _, o in ipairs(objects_list) do
      local e = o:get_luaentity()
      if e.name == "tag_agitator:painter" then painter = e end
    end
  end
end
check("Maler: gerufen", painter ~= nil)

-- Wegsuche (BFS ueber begehbare Zellen): Route ueber die Strassen,
-- kein Weg ins Leere. Ohne Route blieb der Maler frueher an der ersten
-- Ecke stehen und uebermaelte unsichtbar nach 60 s aus der Entfernung.
local sp_pts = agitator_mapgen.street_points(agitator.current_level)
local wp_b = nil
for _, p in ipairs(sp_pts) do
  local d = vector.distance(p, sp_pts[1])
  if d > 20 and d < 60 then wp_b = p break end
end
local route_ab = TagAgitator.painter.find_path(sp_pts[1], wp_b)
check("Maler: Route ueber Strassen berechnet", route_ab ~= nil
  and #route_ab >= 1, tostring(route_ab and #route_ab))
local route_void = TagAgitator.painter.find_path(sp_pts[1],
  vector.new(sp_pts[1].x + 9999, 1, sp_pts[1].z))
check("Maler: kein Weg ins Leere", route_void == nil)
if painter and painter.route then
  local pdef_rt = registered_entities["tag_agitator:painter"]
  local advanced = painter.route_index > 1
  for _ = 1, 60 do
    pdef_rt.on_step(painter, 0.2)
    if (painter.route_index or 1) > 1 then advanced = true break end
  end
  check("Maler: Route wird abgelaufen", advanced,
    tostring(painter.route_index))
end
-- Spawnpunkt ~20 Bloecke vom Symbol entfernt (nicht am Symbol)
local spawn_dist_ok = false
if painter then
  local pp = painter.object:get_pos()
  local sd = vector.distance(
    vector.new(pp.x, 0, pp.z), vector.new(sym_pos.x, 0, sym_pos.z))
  spawn_dist_ok = sd >= 18 and sd <= 22
end
check("Maler: spawnt 18-22 Bloecke entfernt", spawn_dist_ok,
  painter and (function()
    local pp = painter.object:get_pos()
    return string.format("%.1f", vector.distance(
      vector.new(pp.x, 0, pp.z), vector.new(sym_pos.x, 0, sym_pos.z)))
  end)() or "kein Maler")
local painter_sound = false
for _, s in ipairs(played_sounds) do
  -- Männliche und weibliche Polizisten-Stimme (50/50-Wurf beim Spawn)
  if s.name == "ich_ruf_den_maler" or s.name == "ich_ruf_den_maler_w" then
    painter_sound = true
  end
end
check("Maler: Polizist ruft per Sound", painter_sound)
local painters_n = 0
for i = 1, 6 do police_def.on_step(cop2_ent, 0.2) end
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "tag_agitator:painter" and not o.removed then
    painters_n = painters_n + 1
  end
end
check("Maler: kein zweiter Maler", painters_n == 1, tostring(painters_n))
if painter then
  local painter_def = registered_entities["tag_agitator:painter"]
  local never_in_wall = true
  local painter_leaves = false
  local leave_steps = 0
  local alive_after_paint = nil
  -- Anfahrt + Uebermalen + Rueckweg; bei verblocktem Rueckweg greift
  -- spaetestens das LEAVE_TIMEOUT (~93 s) -> Entity entfernt.
  for i = 1, 500 do
    painter_def.on_step(painter, 0.2)
    if painter.leaving then
      painter_leaves = true
      if not painter.object.removed then leave_steps = leave_steps + 1 end
    end
    if alive_after_paint == nil
        and TagAgitator.graffiti.storage[sym_key] == nil
        and painter.painting <= 0 then
      alive_after_paint = not painter.object.removed
    end
    if painter.object.removed then break end
    -- Anfahrt ~20 Bloecke (bei 1.6 m/s ~13 s) + 20 s Uebermalen;
    -- dabei darf er nie in einer Wand stehen.
    local pp = painter.object:get_pos()
    local fx, fy, fz = math.floor(pp.x + 0.5), math.floor(pp.y + 0.5),
      math.floor(pp.z + 0.5)
    local foot = registered_nodes[minetest.get_node({x=fx, y=fy, z=fz}).name]
    local head = registered_nodes[minetest.get_node({x=fx, y=fy+1, z=fz}).name]
    if (foot and foot.walkable) or (head and head.walkable) then
      never_in_wall = false
    end
  end
  check("Maler: steht nie in der Wand", never_in_wall)
  check("Maler: Symbol entfernt",
    TagAgitator.graffiti.storage[sym_key] == nil)
  check("Maler: Score reduziert", agitator.level.symbols == 0,
    tostring(agitator.level.symbols))
  check("Maler: verschwindet nach Arbeit nicht sofort",
    alive_after_paint == true, tostring(alive_after_paint))
  check("Maler: geht den Rueckweg", painter_leaves and leave_steps > 1,
    tostring(leave_steps))
  local final_pos = painter.object:get_pos()
  local home = painter.spawn_pos
  local at_home = final_pos and home and vector.distance(
    vector.new(final_pos.x, 0, final_pos.z),
    vector.new(home.x, 0, home.z)) < 1.0
  check("Maler: verschwindet am Spawnpunkt oder nach Timeout",
    painter.object.removed == true and (at_home or painter.leave_age > 60),
    tostring(at_home) .. "/" .. tostring(painter.leave_age))
end
TagAgitator.graffiti.clear_all()
agitator.level.running = false
TagAgitator.hud.hide_captured(urs)

-- Spawn-Marker: C/N in der Karte (Level 3), Fallback auf
-- Strassenpunkte ohne Marker (Level 2)
check("Spawn-Marker: 6 Cops-Punkte in Level 3",
  #agitator_mapgen.cop_spawns(3) == 6,
  tostring(#agitator_mapgen.cop_spawns(3)))
check("Spawn-Marker: 20 Passanten-Punkte in Level 3",
  #agitator_mapgen.civilian_spawns(3) == 20,
  tostring(#agitator_mapgen.civilian_spawns(3)))
check("Spawn-Marker: Fallback Level 2",
  #agitator_mapgen.cop_spawns(2) == #agitator_mapgen.street_points(2)
  and #agitator_mapgen.civilian_spawns(2)
  == #agitator_mapgen.street_points(2))
local nset = {}
for _, p in ipairs(agitator_mapgen.civilian_spawns(3)) do
  nset[minetest.pos_to_string(p)] = true
end
local n_before = #objects_list
local saved_vm_marker = vm_last
agitator_mapgen.build_level(3)
agitator_npcs.spawn_civilians(3, 2)
vm_last = saved_vm_marker
local n_on_marker = 0
for i = n_before + 1, #objects_list do
  local e = objects_list[i]:get_luaentity()
  if e and e.name == "agitator_npcs:passant" and e.home_origin
      and nset[minetest.pos_to_string(e.home_origin)] then
    n_on_marker = n_on_marker + 1
  end
end
check("Spawn-Marker: Passanten an N-Punkten", n_on_marker == 2,
  tostring(n_on_marker))

-- Symbol-Abstand: nur Symbole ohne gezaehltes Symbol im Umkreis
-- (Meta "! abstand", Level 2 = 20 Nodes) zaehlen in den Score.
TagAgitator.graffiti.clear_all()
agitator.level.running = true
agitator.level.symbols = 0
local pts2 = agitator_mapgen.street_points(2)
local pA = pts2[1]
local pB, pC = nil, nil
for _, p in ipairs(pts2) do
  local d = vector.distance(p, pA)
  if not pB and d > 0.1 and d < 20 then pB = p end
  if not pC and d > 25 then pC = p end
end
check("Abstand: Test-Punkte gefunden", pB ~= nil and pC ~= nil)
TagAgitator.graffiti.place_graffiti(pA, {x=0, y=0, z=1}, nil)
check("Abstand: erstes Symbol gezaehlt", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
TagAgitator.graffiti.place_graffiti(pB, {x=0, y=0, z=1}, nil)
check("Abstand: zu nah gezaehlt nicht mitgezaehlt",
  agitator.level.symbols == 1, tostring(agitator.level.symbols))
TagAgitator.graffiti.place_graffiti(pC, {x=0, y=0, z=1}, nil)
check("Abstand: entferntes Symbol gezaehlt", agitator.level.symbols == 2,
  tostring(agitator.level.symbols))
-- Maler-Pfad: Decal/Storage weg + Score runter (wie paint_symbol)
TagAgitator.graffiti.remove_entry(minetest.pos_to_string(pC))
agitator.remove_symbol(pC)
check("Abstand: Maler-Entfernung senkt Score", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
TagAgitator.graffiti.remove_entry(minetest.pos_to_string(pA))
check("Abstand: Verhaftungs-Entfernung senkt Score nicht",
  agitator.level.symbols == 1, tostring(agitator.level.symbols))
TagAgitator.graffiti.place_graffiti(pC, {x=0, y=0, z=1}, nil)
check("Abstand: neu gesprueht an freier Stelle zaehlt",
  agitator.level.symbols == 2, tostring(agitator.level.symbols))
TagAgitator.graffiti.clear_all()
agitator.level.running = false
agitator.level.symbols = 0
TagAgitator.hud.hide_captured(urs)

-- Passanten kollidieren mit Passanten und Spielern (kein Durchlaufen).
local p_collide = registered_entities["agitator_npcs:passant"]
  and registered_entities["agitator_npcs:passant"].initial_properties
  and registered_entities["agitator_npcs:passant"].initial_properties.collide_with_objects
check("Passant: kollidiert mit Objekten", p_collide == true,
  tostring(p_collide))

-- Verhaftung raumt KEINE Symbole mehr weg (nur der Maler entfernt sie).
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
agitator.level.running = true
agitator.level.symbols = 0
TagAgitator.graffiti.clear_all()
local pts3 = agitator_mapgen.street_points(2)
TagAgitator.graffiti.place_graffiti(pts3[1], {x=0, y=0, z=1}, nil)
TagAgitator.police.arrest_player(urs)
local sym_left = false
for k in pairs(TagAgitator.graffiti.storage) do sym_left = true end
check("Verhaftung: Symbole bleiben bestehen", sym_left == true,
  tostring(sym_left))
check("Verhaftung: Score unveraendert", agitator.level.symbols == 1,
  tostring(agitator.level.symbols))
TagAgitator.graffiti.clear_all()
agitator.level.running = false
agitator.level.symbols = 0
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Wegfindung: Klemmt der Ausweich-Versuch (rechts), wechselt der
-- Polizist die Seite und kommt links weiter.
if vm_last then
  local wall_cid
  for id, name in pairs(cid_name) do
    if name == "agitator_nodes:cobble" then wall_cid = id end
  end
  local corner = vector.new(vm_last.emax.x - 2, 1, vm_last.emax.z - 2)
  local function vm_set(x, y, z, cid)
    local v = vm_last
    local W, H = v.W, v.H
    local idx = (z - v.emin.z) * W * H + (y - v.emin.y) * W + (x - v.emin.x) + 1
    v.data[idx] = cid
  end
  -- Wand vor dem Polizisten (Ziel weiter +Z), rechts auch zu, links offen.
  for dx = -1, 1 do
    vm_set(corner.x + dx, 1, corner.z + 1, wall_cid)
    vm_set(corner.x + dx, 2, corner.z + 1, wall_cid)
    vm_set(corner.x + dx, 1, corner.z + 2, wall_cid)
    vm_set(corner.x + dx, 2, corner.z + 2, wall_cid)
  end
  vm_set(corner.x + 2, 1, corner.z + 3, wall_cid)
  vm_set(corner.x + 1, 1, corner.z + 3, wall_cid)
  local cop_w_o = minetest.add_entity(
    vector.new(corner.x, 1, corner.z), "tag_agitator:police")
  local cop_w = cop_w_o and cop_w_o:get_luaentity()
  if cop_w then
    cop_w.waypoints = { vector.new(corner.x, 1, corner.z + 4) }
    cop_w.waypoint_index = 1
    cop_w.state = "PATROL"
    for i = 1, 30 do police_def.on_step(cop_w, 0.2) end
    local wpos = cop_w.object:get_pos()
    -- Der Stub integriert keine Velocity (Position nur via set_pos),
    -- deshalb pruefen wir die Buchhaltung: klemmt der Weg -> seitlicher
    -- Umgehungspunkt (Tangenten-Ziel, wie bei den Passanten).
    check("Wegfindung: setzt seitlichen Umgehungspunkt",
      cop_w.detour ~= nil
        and math.abs(cop_w.detour.x - corner.x) > 0.5
        and cop_w.detour.z == corner.z,
      string.format("detour=%s", tostring(cop_w.detour
        and (cop_w.detour.x .. "," .. cop_w.detour.z) or "keiner")))
    cop_w_o:remove()
  end
end

-- Weibliche Polizisten: _w-Sound-Varianten registriert und gespielt.
local fem = TagAgitator.police.sound_available_female or {}
local function has(list, name)
  for _, n in ipairs(list or {}) do
    if n == name then return true end
  end
  return false
end
check("Weiblich: Verdacht-Sounds registriert",
  has(fem.police_suspicion_sound, "was_ist_da_w")
    and has(fem.police_suspicion_sound, "sie_da_stehen_bleiben_w"),
  tostring(table.concat(fem.police_suspicion_sound or {}, ",")))
check("Weiblich: Verfolgungs-Sounds registriert",
  has(fem.police_chase_sound, "halt_stehen_bleiben_w")
    and has(fem.police_chase_sound, "wir_kriegen_dich_w")
    and has(fem.police_chase_sound, "ich_rufe_meine_kollegen_w"),
  tostring(#(fem.police_chase_sound or {})))
check("Weiblich: Maler- und Widerstands-Sound registriert",
  has(fem.police_painter_sound, "ich_ruf_den_maler_w")
    and has(fem.police_punch_sound, "wiederstand_staatsgewalt_w"),
  tostring(#(fem.police_painter_sound or {}))
    .. "/" .. tostring(#(fem.police_punch_sound or {})))
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
local cop_f_o = minetest.add_entity({x=6000, y=1, z=0}, "tag_agitator:police")
local cop_f = cop_f_o and cop_f_o:get_luaentity()
local sounds_before = #played_sounds
if cop_f then
  cop_f.female = true
  police_def.on_punch(cop_f, urs)
end
local female_punch = nil
for i = sounds_before + 1, #played_sounds do
  if played_sounds[i].name:find("_w$") then
    female_punch = played_sounds[i].name
  end
end
check("Weiblich: Widerstands-Sound als _w-Variante",
  female_punch == "wiederstand_staatsgewalt_w", tostring(female_punch))
cop_f_o:remove()
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Bewegungs-Diagnose-Logs nur im Debug-Modus.
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
local upos = urs:get_pos()
local cop_l_o = minetest.add_entity(
  vector.new(upos.x, upos.y, upos.z - 2), "tag_agitator:police")
local cop_l = cop_l_o and cop_l_o:get_luaentity()
local new_logs = 0
if cop_l then
  cop_l.state = "PATROL"
  cop_l.waypoints = {}
  local log_before = #log_lines
  police_def.on_step(cop_l, 0.1)
  new_logs = #log_lines - log_before
end
check("Diagnose: keine Zustands-Logs ohne Debug", new_logs == 0,
  tostring(new_logs))
TagAgitator.config.debug = true
if cop_l then
  cop_l.state = "PATROL"
  local vis = TagAgitator.detection.can_see(cop_l.object:get_pos(),
    cop_l.object:get_yaw(), urs:get_pos(), urs)
  local log_before = #log_lines
  police_def.on_step(cop_l, 0.1)
  new_logs = #log_lines - log_before
end
TagAgitator.config.debug = false
cop_l_o:remove()
check("Diagnose: Zustands-Log mit Debug", new_logs > 0, tostring(new_logs))
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Lobby: Plattform vor dem Levelstart, Neueinsteiger landen dort.
check("Lobby: Bau beim Mods-geladen-Hook eingereiht",
  #mods_loaded_hooks == 2, tostring(#mods_loaded_hooks)
    .. " (Lobby-Bau + Tageszeit-Grundstellung)")
for _, f in ipairs(mods_loaded_hooks) do f() end
check("Lobby: after(0) haelt den Bau bereit", #pending >= 1,
  tostring(#pending))
for i = 1, #pending do
  local p = pending[i]
  if p then p.f() end
  pending[i] = nil
end
agitator.level.running = false
agitator_mapgen.build_lobby()
local lob = agitator_mapgen.lobby_spawn()
local lspot = agitator_mapgen.lobby_spawn()
local cx, cz = math.floor(lob.x + 0.5), math.floor(lob.z + 0.5)
local center_node = cid_name[node_at(cx, 0, cz)]
local edge_node = cid_name[node_at(cx + agitator_mapgen.LOBBY_HALF, 0, cz)]
check("Lobby: Boden gebaut (Teppichornament in der Mitte, Issue #28)",
  center_node == "agitator_nodes:carpet_ornament", tostring(center_node))
check("Lobby: Rand aus Pflasterring",
  edge_node == "agitator_nodes:cobble_trim", tostring(edge_node))
check("Lobby: Randwand ueber dem Rand",
  node_at(cx + agitator_mapgen.LOBBY_HALF, 1, cz) ~= 0,
  tostring(node_at(cx + agitator_mapgen.LOBBY_HALF, 1, cz)))

-- Neuer Spieler ohne laufendes Level -> auf die Lobby.
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
TagAgitator.hud.hide_captured(urs)
urs:set_pos(vector.new(500, 40, 500))
for _, f in ipairs(registered_on_new) do f(urs) end
check("Lobby: Neuer Spieler startet auf der Lobby",
  vector.distance(urs:get_pos(), lspot) < 0.1,
  minetest.pos_to_string(urs:get_pos()))

-- Auffangnetz: Spieler unter y=-20 ohne laufendes Level -> Lobby.
urs:set_pos(vector.new(lob.x, -30, lob.z))
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Lobby: Fall-Netz holt den Spieler zurueck",
  vector.distance(urs:get_pos(), lspot) < 0.1,
  minetest.pos_to_string(urs:get_pos()))

-- Mit laufendem Level landen Neulinge am Level-Spawn (nicht Lobby).
agitator.level.running = true
agitator.level.spawn_pos = vector.new(10, 2, 10)
urs:set_pos(vector.new(500, 40, 500))
for _, f in ipairs(registered_on_new) do f(urs) end
check("Lobby: Neuling im laufenden Level kommt zum Spawn",
  vector.distance(urs:get_pos(), vector.new(10, 2, 10)) < 0.1,
  minetest.pos_to_string(urs:get_pos()))
agitator.level.running = false
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Schlag auf den Maler: alle Polizisten in der Naehe kommen zum Maler.
urs:set_hp(20)
local alarm_pos = vector.new(4000, 1, 0)
local copA_o = minetest.add_entity({x=4005, y=1, z=0}, "tag_agitator:police")
local copB_o = minetest.add_entity({x=4020, y=1, z=0}, "tag_agitator:police")
local copA = copA_o and copA_o:get_luaentity()
local copB = copB_o and copB_o:get_luaentity()
local painter_o = minetest.add_entity({x=4000, y=1, z=0},
  "tag_agitator:painter", "test_key")
local painter_ent = painter_o and painter_o:get_luaentity()
local called = painter_ent
  and TagAgitator.police.alarm_at(painter_ent.object:get_pos()) or 0
check("Maler schlagen: Polizei gerufen", called >= 2, tostring(called))
check("Maler schlagen: Cop A jagt zur Quelle",
  copA and copA.state == "CHASE" and copA.last_known
    and copA.last_known.x == 4000,
  string.format("%s/%s", copA and copA.state or "?",
    copA and copA.last_known and tostring(copA.last_known.x) or "?"))
check("Maler schlagen: Cop B jagt zur Quelle",
  copB and copB.state == "CHASE" and copB.last_known
    and copB.last_known.x == 4000,
  string.format("%s/%s", copB and copB.state or "?",
    copB and copB.last_known and tostring(copB.last_known.x) or "?"))
local chase_sounds = {
  ["halt_stehen_bleiben"] = true,
  ["wir_kriegen_dich"] = true,
  ["ich_rufe_meine_kollegen"] = true,
  ["halt_stehen_bleiben_w"] = true,
  ["wir_kriegen_dich_w"] = true,
  ["ich_rufe_meine_kollegen_w"] = true,
}
local chase_sound = false
for _, snd in ipairs(played_sounds) do
  if chase_sounds[snd.name] then chase_sound = true end
end
check("Maler schlagen: Verfolgungs-Sound", chase_sound)
copA_o:remove()
copB_o:remove()
painter_o:remove()

-- Alarm-Statuszeile: eine Textaenderung legt das Element neu an
-- (hud_change auf den Text zeigte im Spiel keine Wirkung, Test
-- 2026-12-18: nur der NPC-Status erschien) und uebersetzt serverseitig
-- in der Client-Sprache. Gleiche Werte legen nichts neu an.
do
local function alarm_entry(p)
  for k, h in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(h) == "table" and h.name == "tag_agitator_alarm" then
      return k, h
    end
  end
  return nil, nil
end
TagAgitator.hud.set_alarm(urs, "verfolgung")
local ak1, ah1 = alarm_entry(urs)
check("Alarm: Text bei Verfolgung aktualisiert", ah1 ~= nil
  and ah1.text == "Verfolgung!" and ah1.number == 0xff5555,
  tostring(ah1 and ah1.text))
TagAgitator.hud.set_alarm(urs, "sicher")
local ak2, ah2 = alarm_entry(urs)
check("Alarm: Wechsel zurueck auf GRUEN", ah2 ~= nil
  and ah2.text == "Sicher" and ah2.number == 0x55ff55,
  tostring(ah2 and ah2.text))
check("Alarm: alt entfernt, nur ein Element",
  ak1 == nil or urs[ak1] == nil, tostring(ak1) .. "/" .. tostring(ak2))
local ak3 = alarm_entry(urs)
TagAgitator.hud.set_alarm(urs, "sicher")
local ak4 = alarm_entry(urs)
check("Alarm: gleicher Wert legt nicht neu an", ak3 == ak4,
  tostring(ak3) .. "/" .. tostring(ak4))
end

-- Issue #86: Alarm-Icon (PNG-Export der SVG-Quelle) unten links,
-- Puls der Verfolgungs-Anzeige zwischen zwei Frames.
do
  local function icon_entry(p)
    for k, h in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(h) == "table" and h.name == "tag_agitator_alarm_icon" then
        return k, h
      end
    end
    return nil, nil
  end
  local function icon_tex(p)
    local k, h = icon_entry(p)
    return h and h.text or nil
  end
  TagAgitator.hud.set_alarm(urs, "verfolgung")
  local ik1, ih1 = icon_entry(urs)
  check("Alarm-Icon: Verfolgung unten links angelegt", ih1 ~= nil
    and ih1.text:match("^agitator_hud_verfolgung_[12]%.png$") ~= nil
    and ih1.position.x == 0 and ih1.position.y == 1
    and ih1.alignment.x == 1 and ih1.alignment.y == -1,
    tostring(ih1 and ih1.text))
  TagAgitator.hud.set_alarm(urs, "sicher")
  local ik2, ih2 = icon_entry(urs)
  check("Alarm-Icon: Wechsel auf Sicher, altes Icon entfernt", ih2 ~= nil
    and ih2.text == "agitator_hud_sicher.png"
    and ik1 ~= nil and urs[ik1] == nil,
    tostring(ih2 and ih2.text))

  local pp = make_player("puls8", {x=71, y=1, z=71})
  players_by_name["puls8"] = pp
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  local t0 = icon_tex(pp)
  TagAgitator.hud.pulse_step(0.5)
  local t1 = icon_tex(pp)
  TagAgitator.hud.pulse_step(0.5)
  local t2 = icon_tex(pp)
  check("Alarm-Puls: zwei Frames im Wechsel und zurueck",
    t0 ~= nil and t0:match("^agitator_hud_verfolgung_[12]%.png$") ~= nil
      and t1 ~= nil and t1 ~= t0
      and t1:match("^agitator_hud_verfolgung_[12]%.png$") ~= nil
      and t2 == t0,
    string.format("%s/%s/%s", tostring(t0), tostring(t1), tostring(t2)))
  TagAgitator.hud.pulse_step(0.1)
  check("Alarm-Puls: unter dem Intervall kein Wechsel",
    icon_tex(pp) == t2, tostring(icon_tex(pp)))
  TagAgitator.hud.set_alarm(pp, "sicher")
  local s0 = icon_tex(pp)
  TagAgitator.hud.pulse_step(0.5)
  check("Alarm-Puls: sicher-Icon pulsiert nicht",
    s0 == "agitator_hud_sicher.png" and icon_tex(pp) == s0,
    tostring(icon_tex(pp)))
  local ok_q = pcall(function() TagAgitator.hud.set_alarm(pp, "quark") end)
  check("Alarm: unbekannter Key ist No-op",
    ok_q == true and icon_tex(pp) == s0,
    string.format("ok=%s tex=%s", tostring(ok_q), tostring(icon_tex(pp))))

  -- Review PR #93 P2: wiederholter gleicher Key darf das Icon nicht
  -- neu anlegen (sonst wuerde jede AI-Bestaetigung die Pulse
  -- zuruecksetzen).
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  local r0k, r0 = icon_entry(pp)
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  TagAgitator.hud.set_alarm(pp, "verfolgung")
  local r1k, r1 = icon_entry(pp)
  check("Alarm-Icon: gleicher Key legt Icon nicht neu an (Review PR #93)",
    r0k ~= nil and r1k == r0k and r1 ~= nil and r0 ~= nil
      and r1.text == r0.text,
    string.format("%s/%s -> %s/%s", tostring(r0k), tostring(r0 and r0.text),
      tostring(r1k), tostring(r1 and r1.text)))

  -- Review PR #93 P2: bei deaktiviertem HUD pulsiert nichts (Guard in
  -- pulse_step, wie bei set_alarm und den anderen HUD-Funktionen).
  local d0k, d0 = icon_entry(pp)
  local saved_hud8 = TagAgitator.config.enable_hud
  TagAgitator.config.enable_hud = false
  TagAgitator.hud.pulse_step(0.5)
  TagAgitator.config.enable_hud = saved_hud8
  local d1k, d1 = icon_entry(pp)
  check("Alarm-Puls: bei deaktiviertem HUD kein Frame-Wechsel (Review PR #93)",
    d0k ~= nil and d1k == d0k and d1 ~= nil and d0 ~= nil
      and d1.text == d0.text,
    string.format("%s/%s -> %s/%s", tostring(d0k), tostring(d0 and d0.text),
      tostring(d1k), tostring(d1 and d1.text)))
  players_by_name["puls8"] = nil
end

-- Festnahme raeumt den roten Alarm weg (HUD zeigt wieder GRUEN).
urs:set_hp(20)
TagAgitator.hud.set_alarm(urs, "verfolgung")
TagAgitator.police.arrest_player(urs)
local alarm_after = nil
for k, h in pairs(urs) do
  if type(k) == "string" and k:sub(1, 3) == "hud"
      and type(h) == "table" and h.name == "tag_agitator_alarm" then
    alarm_after = h.text
  end
end
check("Festnahme: Alarm zeigt blauen NPC-Status",
  alarm_after == "Getarnt", tostring(alarm_after))
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)

-- Freilassung: Alarm zurueck auf GRUEN.
local alarm_released = nil
for k, h in pairs(urs) do
  if type(k) == "string" and k:sub(1, 3) == "hud"
      and type(h) == "table" and h.name == "tag_agitator_alarm" then
    alarm_released = h.text
  end
end
check("Freilassung: Alarm zurueck auf GRUEN",
  alarm_released == "Sicher", tostring(alarm_released))

-- Schlag auf den Polizisten (Issue #16): der Schlager wird selbst zum
-- Polizisten (Cop-Modus) statt festgenommen zu werden - am Schlagort
-- stehend, mit Polizei-Optik, Dauer wie bisher +60 s. In do/end gekapselt,
-- weil der Chunk am Limit von 200 lokalen Variablen ist.
do
urs:set_hp(20)
TagAgitator.captured.release(urs, "time")
local punch_x, punch_z = urs:get_pos().x, urs:get_pos().z
local cop_o = minetest.add_entity({x=3000, y=1, z=0}, "tag_agitator:police")
local cop_ent = cop_o and cop_o:get_luaentity()
if cop_ent then
  police_def.on_punch(cop_ent, urs)
end
local punch_cap = TagAgitator.captured.debug_state("urs")
local punch_extra = punch_cap
  and (punch_cap.until_ts - os.time()) - 180 or -1
check("Polizist geschlagen: Cop-Modus aktiv (#16)", punch_cap ~= nil
  and punch_cap.mode == "cop", tostring(punch_cap and punch_cap.mode))
check("Polizist geschlagen: Dauer +60 s (#16)",
  punch_extra >= 58 and punch_extra <= 62, tostring(punch_extra))
check("Polizist geschlagen: steht am Schlagort (#16)",
  math.abs(urs:get_pos().x - punch_x) < 0.01
  and math.abs(urs:get_pos().z - punch_z) < 0.01,
  string.format("%.2f/%.2f", urs:get_pos().x - punch_x,
    urs:get_pos().z - punch_z))
check("Polizist geschlagen: Polizei-Optik (#16)",
  urs.props and urs.props.mesh == "police.b3d",
  tostring(urs.props and urs.props.mesh))
TagAgitator.captured.release(urs, "time")
urs:set_hp(20)
TagAgitator.hud.hide_captured(urs)
cop_o:remove()
end

-- Regression: jede in captured.lua referenzierte Textur muss existieren
-- (fehlende Namen => Model ohne Skin beim Gefangenwerden).
check("captured.lua: Texturen vorhanden", #captured_tex_missing == 0,
  table.concat(captured_tex_missing, ", "))
check("captured.lua: genuegend Passanten-Skins",
  captured_tex_count >= 10, "nur " .. captured_tex_count)

-- Werbetafeln: Wand-Nodes registriert, und der Levelbau haengt
-- tatsaechlich Poster an Hauswaende (Content-IDs im VoxelManip zaehlen).
for _, n in ipairs({"agitator_nodes:billboard_wall_zn_regierung",
    "agitator_nodes:billboard_wall_zn_melden",
    "agitator_nodes:billboard_wall_zn_spray",
    "agitator_nodes:billboard_wall_zp_regierung",
    "agitator_nodes:billboard_wall_zp_melden",
    "agitator_nodes:billboard_wall_zp_spray",
    "agitator_nodes:billboard_wall_xn_regierung",
    "agitator_nodes:billboard_wall_xn_melden",
    "agitator_nodes:billboard_wall_xn_spray",
    "agitator_nodes:billboard_wall_xp_regierung",
    "agitator_nodes:billboard_wall_xp_melden",
    "agitator_nodes:billboard_wall_xp_spray"}) do
  check("Werbetafel registriert: " .. n,
    minetest.registered_nodes[n] ~= nil, tostring(minetest.registered_nodes[n]))
end
local bb_ids, bb_lookup = {}, {}
for _, n in ipairs({"agitator_nodes:billboard_wall_zn_regierung",
    "agitator_nodes:billboard_wall_zn_melden",
    "agitator_nodes:billboard_wall_zn_spray",
    "agitator_nodes:billboard_wall_zp_regierung",
    "agitator_nodes:billboard_wall_zp_melden",
    "agitator_nodes:billboard_wall_zp_spray",
    "agitator_nodes:billboard_wall_xn_regierung",
    "agitator_nodes:billboard_wall_xn_melden",
    "agitator_nodes:billboard_wall_xn_spray",
    "agitator_nodes:billboard_wall_xp_regierung",
    "agitator_nodes:billboard_wall_xp_melden",
    "agitator_nodes:billboard_wall_xp_spray"}) do
  local id = minetest.get_content_id(n)
  bb_ids[#bb_ids + 1] = id
  bb_lookup[id] = true
end
local bb_placed = 0
for _, vm in ipairs(vm_all) do
  for _, v in ipairs(vm.data) do
    if bb_lookup[v] then bb_placed = bb_placed + 1 end
  end
end
check("Werbetafeln an Hauswaenden platziert", bb_placed >= 1,
  "nur " .. tostring(bb_placed))

do
  -- Issue #90: Werbetafeln sind jetzt volle Bloecke IN der Hauswand
  -- (ersetzen die Fassadenzelle auf ground_y + 2, Poster zur Strasse).
  -- Die Seite im Node-Namen (zn/zp/xn/xp) bezeichnet die STRASSENSEITE.
  -- Die folgenden Checks scannen vm_all (alle bisher geschriebenen
  -- VoxelManips); idx -> (x, y, z) dekodiert wie der Mapgen schreibt
  -- (x fastest, dann y, dann z).
  local function bb_decode(vm, idx)
    local W, H = vm.W, vm.H
    local xo = (idx - 1) % W
    local rem = math.floor((idx - 1 - xo) / W)
    local yo = rem % H
    return vm.emin.x + xo, vm.emin.y + yo, vm.emin.z + math.floor(rem / H)
  end
  local function bb_probe(vm, x, y, z)
    -- Node-Name an (x,y,z); nil ausserhalb der VM. Unbekannte IDs
  -- (inkl. 0 = ungeschrieben) zaehlen wie der Stub-get_node als "air".
    local W, H = vm.W, vm.H
    local xo, yo, zo = x - vm.emin.x, y - vm.emin.y, z - vm.emin.z
    if xo < 0 or yo < 0 or zo < 0 or xo >= W or yo >= H then
      return nil
    end
    local wi = (zo * H + yo) * W + xo + 1
    if wi < 1 or wi > #vm.data then
      return nil
    end
    return cid_name[vm.data[wi]] or "air"
  end
  local BB_STREET = { zp = { 0, 1 }, zn = { 0, -1 }, xp = { 1, 0 }, xn = { -1, 0 } }

  -- 1) Node-Definition: voller Wuerfel (kein Nodebox-Paneel mehr),
  -- begehbar wie die Fassade, Poster-Tile auf der Strassenseite,
  -- Rahmen auf den uebrigen (im Wandverband unsichtbaren) Flaechen.
  local bb_def_bad = {}
  for _, side in ipairs({ "zp", "zn", "xp", "xn" }) do
    local n = "agitator_nodes:billboard_wall_" .. side .. "_regierung"
    local def = minetest.registered_nodes[n]
    local face = ({ zp = 5, zn = 6, xp = 3, xn = 4 })[side]
    local ok = def and (def.drawtype == nil or def.drawtype == "normal")
      and def.node_box == nil and def.walkable ~= false
      and def.tiles and def.tiles[face]
      and def.tiles[face].name == "agitator_billboard_regierung.png"
      and def.tiles[1] and def.tiles[1].name == "agitator_billboard_frame.png"
    if not ok then
      bb_def_bad[#bb_def_bad + 1] = side
    end
  end
  check("Werbetafel: voller Block, Poster auf Strassenseite (Node-Def)",
    #bb_def_bad == 0, "fehlerhaft: " .. table.concat(bb_def_bad, ","))

  -- 2) Geometrie: jede Werbetafel sitzt auf ground_y + 2 IN der Wand
  -- (Zelle darunter solid), die Strassenzelle davor ist frei (air) —
  -- genau das macht pointed_thing.under beim Anvisieren zur
  -- Poster-Zelle statt zur Luftzelle davor.
  local bb_geo_found, bb_geo_bad, bb_list = 0, {}, {}
  for _, vm in ipairs(vm_all) do
    for idx, v in ipairs(vm.data) do
      local name = cid_name[v]
      if name and name:find("billboard_wall_", 1, true) then
        local x, y, z = bb_decode(vm, idx)
        local side = name:match("billboard_wall_(%a+)_")
        local st = BB_STREET[side]
        bb_geo_found = bb_geo_found + 1
        local why = nil
        if y ~= agitator_mapgen.GROUND_Y + 2 then
          why = "y=" .. y
        else
          local ahead = bb_probe(vm, x + st[1], y, z + st[2])
          local below = bb_probe(vm, x, y - 1, z)
          if ahead and ahead ~= "air" then
            why = "davor=" .. ahead
          elseif below == "air" then
            why = "darunter luft"
          end
        end
        bb_list[#bb_list + 1] = { vm = vm, x = x, y = y, z = z,
          dx = st[1], dz = st[2] }
        if why then
          bb_geo_bad[#bb_geo_bad + 1] = string.format("%s@%d,%d,%d(%s)",
            side, x, y, z, why)
        end
      end
    end
  end
  do
    local shown = {}
    for i = 1, math.min(5, #bb_geo_bad) do
      shown[#shown + 1] = bb_geo_bad[i]
    end
    check("Werbetafeln: Block in der Wand, Strasse davor frei",
      bb_geo_found >= 1 and #bb_geo_bad == 0,
      string.format("gefunden=%d fehler=%d%s", bb_geo_found, #bb_geo_bad,
        #bb_geo_bad > 0 and (" : " .. table.concat(shown, " ")) or ""))
  end

  -- 3) Regression: kein Poster direkt unter einem Fenster. Das Poster
  -- besetzt hh = 2, Fenster beginnen im Band hh = 3 — der Mapgen
  -- schliesst Fenster-Spalten (along % 3 == 1) aus, sonst staende das
  -- Poster direkt unter einem Fenster.
  local bb_win_hits = 0
  for _, vm in ipairs(vm_all) do
    for idx, v in ipairs(vm.data) do
      local name = cid_name[v]
      if name and name:find("billboard_wall_", 1, true) then
        local x, y, z = bb_decode(vm, idx)
        local above = bb_probe(vm, x, y + 1, z) or ""
        if above:find("window", 1, true) then
          bb_win_hits = bb_win_hits + 1
        end
      end
    end
  end
  check("Werbetafeln gefunden", bb_geo_found >= 1, "nur " .. tostring(bb_geo_found))
  check("Werbetafeln nicht unter Fenstern", bb_win_hits == 0,
    bb_win_hits .. " Treffer")

  -- 4) End-to-End (Issue #90-Kern): Sprühen auf eine gefundene
  -- Werbetafel legt das Decal auf die Poster-Fläche (Poster-Zelle +
  -- Strassenrichtung * DECAL_OFFSET 0.51), nicht in die Zellenmitte
  -- davor. Das Decal liegt in der freien Strassenzelle, die Zelle
  -- hinter ihm ist das Poster. Auf dem Alt-Stand (Paneel in der
  -- Luftzelle) läge das Decal in der Wand bzw. die Zelle dahinter
  -- waere kein Poster — der Check ist damit mutationssensitiv.
  local bb_spray_msg = "keine Werbetafel mit freiem Speicherplatz"
  local bb_spray_ok = false
  for _, b in ipairs(bb_list) do
    local g = TagAgitator.graffiti
    local pos = { x = b.x, y = b.y, z = b.z }
    local key = minetest.pos_to_string(pos)
    if not g.storage[key] then
      local dir = vector.new(b.dx, 0, b.dz)
      local ok = g.place_graffiti(pos, dir, nil)
      local obj = ok and g.objects[key] or nil
      local dpos = obj and obj:get_pos() or nil
      local function cell_of(px, py, pz)
        return { math.floor(px + 0.5), math.floor(py + 0.5),
          math.floor(pz + 0.5) }
      end
      local ok_pos = dpos
        and math.abs(dpos.x - (b.x + b.dx * 0.51)) < 0.001
        and math.abs(dpos.y - b.y) < 0.001
        and math.abs(dpos.z - (b.z + b.dz * 0.51)) < 0.001
      local decal_cell, behind_name = nil, nil
      if dpos then
        local dc = cell_of(dpos.x, dpos.y, dpos.z)
        decal_cell = bb_probe(b.vm, dc[1], dc[2], dc[3])
        local bh = cell_of(dpos.x - b.dx, dpos.y, dpos.z - b.dz)
        behind_name = bb_probe(b.vm, bh[1], bh[2], bh[3])
      end
      bb_spray_ok = ok == true and ok_pos == true
        and decal_cell == "air"
        and behind_name ~= nil
        and behind_name:find("billboard_wall_", 1, true) ~= nil
      bb_spray_msg = string.format("ok=%s dpos=%s decalzelle=%s hinter=%s",
        tostring(ok),
        dpos and string.format("%.2f,%.2f,%.2f", dpos.x, dpos.y, dpos.z)
          or "nil",
        tostring(decal_cell), tostring(behind_name))
      if ok then
        g.remove_entry(key)
        g.persist()
      end
      break
    end
  end
  check("Werbetafel: Spruehen landet auf der Poster-Flaeche",
    bb_spray_ok, bb_spray_msg)
end

-- Spielerzahl-Hinweis: Karten notieren Min/Max (spieler_min/spieler_max)
check("Level-Meta spieler_min/max gelesen",
  agitator_mapgen.LEVELS[2].players_min == 1
    and agitator_mapgen.LEVELS[2].players_max == 4
    and agitator_mapgen.LEVELS[4].players_min == 3
    and agitator_mapgen.LEVELS[4].players_max == 8,
  ("L2: %s-%s, L4: %s-%s"):format(
    tostring(agitator_mapgen.LEVELS[2].players_min),
    tostring(agitator_mapgen.LEVELS[2].players_max),
    tostring(agitator_mapgen.LEVELS[4].players_min),
    tostring(agitator_mapgen.LEVELS[4].players_max)))

local function chat_contains(part)
  for _, l in ipairs(chat_lines) do
    if l:find(part, 1, true) then return true end
  end
  return false
end

-- Warnung bei zu wenigen Spielern (Level 3: min 3, aktuell 0)
players_list = {}
chat_lines = {}
agitator.start_level(4)
for _, p in ipairs(pending) do p.f() end
check("Spielerinfo Level 4", chat_contains("Karte fuer 3 bis 8 Spieler ausgelegt."))
check("Warnung bei zu wenigen Spielern",
  chat_contains("Nur 0 Spieler anwesend - Karte ist fuer mindestens 3 ausgelegt."))

-- Warnung bei zu vielen Spielern (Level 1: max 4, aktuell 9)
players_list = {}
for i = 1, 9 do
  players_list[#players_list + 1] = make_player("extra" .. i, {x = 0, y = 20, z = 0})
end
chat_lines = {}
agitator.start_level(1)
for _, p in ipairs(pending) do p.f() end
check("Warnung bei zu vielen Spielern",
  chat_contains("9 Spieler anwesend - Karte ist fuer hoechstens 4 ausgelegt."))

-- Level-Menue: /agitator (ohne Sub) oeffnet Formspec mit Meta + Minimap
local cmd = registered_chatcommands["agitator"]
check("Chatcommand agitator da", cmd ~= nil)
do
  local level_range = "1-" .. #agitator_mapgen.LEVELS
  local start_ok, start_msg = cmd.func("urs", "start keine_zahl")
  local usage_ok, usage_msg = cmd.func("urs", "unbekannt")
  check("Chatcommand-Hilfe nutzt aktuelle Level-Anzahl",
    cmd.params:find("start <" .. level_range .. ">", 1, true) ~= nil
    and start_ok == false
    and tostring(start_msg):find("<" .. level_range .. ">", 1, true) ~= nil
    and usage_ok == false
    and tostring(usage_msg):find("start <" .. level_range .. ">", 1, true) ~= nil,
    string.format("params=%s start=%s usage=%s",
      cmd.params, tostring(start_msg), tostring(usage_msg)))
end
chat_lines = {}
translated_strings = {}
local cmd_ok = cmd.func("urs", "")
local last = shown_formspecs[#shown_formspecs]
check("Level-Menue geoeffnet", cmd_ok == true and last ~= nil
  and last.form == "agitator:levels", tostring(last and last.form))
check("Menue zeigt Minimap", last ~= nil
  and last.spec:find("agitator_mapgen_minimap_level", 1, true) ~= nil)
check("Menue zeigt Meta-Zeit", last ~= nil
  and last.spec:find("Zeit: ", 1, true) ~= nil)
check("Menue zeigt Spielerzahl", last ~= nil
  and (last.spec:find("Karte fuer ", 1, true) ~= nil))
-- Formspec-Texte sind server-seitig uebersetzt (label[] wird vom
-- Client nicht uebersetzt), fuer die gemeldete Client-Sprache.
check("Menue-Texte serverseitig uebersetzt", #translated_strings >= 6,
  tostring(#translated_strings))
check("Uebersetzung nutzt Client-Sprache",
  #translated_strings > 0 and translated_strings[1].lang == "de",
  tostring(translated_strings[1] and translated_strings[1].lang))

-- Dropdown-Auswahl wechseln -> Formspec zeigt Level 2
shown_formspecs = {}
local menu_handled = false
for _, f in ipairs(registered_on_receive) do
  if f(urs, "agitator:levels", { level_sel = "Level 2" }) then
    menu_handled = true
  end
end
local last2 = shown_formspecs[#shown_formspecs]
check("Dropdown-Auswahl uebernommen", menu_handled and last2 ~= nil
  and last2.spec:find("agitator_mapgen_minimap_level2.png", 1, true) ~= nil,
  tostring(last2 and last2.spec:sub(1, 120)))
check("Menue zeigt Level-2-Zeit", last2 ~= nil
  and last2.spec:find("Zeit: 5:00", 1, true) ~= nil)
check("Menue zeigt Level-2-Tageszeit (Tag)", last2 ~= nil
  and last2.spec:find("Tageszeit: Tag", 1, true) ~= nil,
  tostring(last2 and last2.spec:sub(1, 200)))

-- lightdebug: Licht-Diagnose an der Blickposition (Issue #29)
do
  local ld_ok, ld_msg = cmd.func("urs", "lightdebug")
  check("lightdebug antwortet", ld_ok == true and ld_msg ~= nil
    and ld_msg:find("aktuell 15%.0", 1) ~= nil
    and ld_msg:find("kuenstlich 11%.0", 1) ~= nil
    and ld_msg:find("Zeit 0%.50", 1) ~= nil, tostring(ld_msg))
  local ld_bad_ok = select(1, cmd.func("niemand_gibts_nicht", "lightdebug"))
  check("lightdebug ohne Spieler: Fehler", ld_bad_ok == false)
end

-- Start-Button: der echte Client sendet den Dropdown-Wert und quit mit
chat_lines = {}
shown_formspecs = {}
for _, f in ipairs(registered_on_receive) do
  f(urs, "agitator:levels", { start = "Starten", level_sel = "Level 2",
    quit = "true" })
end
check("Menue-Start-Button startet Level 2", agitator.current_level == 2,
  tostring(agitator.current_level))
check("Menue-Start-Meldung", chat_contains("Karte fuer 1 bis 4 Spieler ausgelegt."))
check("Start trotz mitgesendetem Dropdown", #shown_formspecs == 0)

-- Esc (quit ohne Button) schliesst, ohne neu anzuzeigen / zu starten
chat_lines = {}
shown_formspecs = {}
for _, f in ipairs(registered_on_receive) do
  f(urs, "agitator:levels", { quit = "true" })
end
check("Esc schliesst Menue ohne Neu-Anzeige", #shown_formspecs == 0
  and agitator.current_level == 2)

-- Esc raeumt auch die Dropdown-Merkliste (menu_sel) auf: nach quit ist
-- die Auswahl vergessen, das naechste Menue zeigt wieder current_level
-- (hier 2) statt der zuletzt gewaehlten Level 3. Gegenprobe: quit-Guard
-- auf false mutiert -> dieser Check schlaegt fehl (Dropdown zeigt ;3]).
do
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(urs, "agitator:levels", { level_sel = "Level 3" })
  end
  for _, f in ipairs(registered_on_receive) do
    f(urs, "agitator:levels", { quit = "true" })
  end
  shown_formspecs = {}
  agitator.show_level_menu("urs")
  local last3 = shown_formspecs[#shown_formspecs]
  check("Esc vergisst Dropdown-Auswahl (menu_sel aufgeraeumt)", last3 ~= nil
    and last3.spec:find("level_sel;Level 1,Level 2,Level 3,Level 4,Level 5,Level 6,Level 7,Level 8,Level 9,Level 10;2]", 1, true) ~= nil,
    tostring(last3 and last3.spec:sub(1, 200)))
end

-- Verstaerkungs-Ruf: verliert ein Verfolger den Spieler aus den Augen,
-- ruft er Kollegen im Umkreis zur letzten bekannten Position. Der Ruf
-- selbst bleibt im CHASE und sucht dort weiter.
do
local fleeing = make_player("fluechtling", {x = 4050, y = 1, z = 0})
players_list[#players_list + 1] = fleeing
players_by_name["fluechtling"] = fleeing
local caller_o = minetest.add_entity({x = 4035, y = 1, z = 0}, "tag_agitator:police")
local mate_o = minetest.add_entity({x = 4020, y = 1, z = 0}, "tag_agitator:police")
local mate2_o = minetest.add_entity({x = 4080, y = 1, z = 0}, "tag_agitator:police")
local far_o = minetest.add_entity({x = 4150, y = 1, z = 0}, "tag_agitator:police")
local caller = caller_o and caller_o:get_luaentity()
local mate = mate_o and mate_o:get_luaentity()
local mate2 = mate2_o and mate2_o:get_luaentity()
local far_cop = far_o and far_o:get_luaentity()
local chat_before = #chat_lines
local sounds_before = #played_sounds
if caller then
  caller.state = "CHASE"
  caller.target = fleeing
  caller.last_known = vector.new(4050, 1, 0)
  caller.lost_timer = 6.0
  caller.call_cd = 0
  police_def.on_step(caller, 0.2)
end
local call_heard = false
for i = sounds_before + 1, #played_sounds do
  if played_sounds[i].name == "ich_rufe_meine_kollegen" then
    call_heard = true
  end
end
check("Verstaerkung: Ruf-Sound gespielt", call_heard)
local call_chat = false
for i = chat_before + 1, #chat_lines do
  if chat_lines[i]:find("ruft nach Verstaerkung", 1, true) then
    call_chat = true
  end
end
check("Verstaerkung: Hinweis an den Fluechtling", call_chat,
  tostring(#chat_lines - chat_before) .. " Chat-Zeilen")
check("Verstaerkung: Kollege im Radius bricht auf",
  mate and mate.state == "CHASE" and mate.last_known
    and vector.distance(mate.last_known, vector.new(4050, 1, 0)) <= 10.01
    and (mate.lost_timer or 0) < 0,
  mate and (mate.state .. "/" .. tostring(mate.last_known
    and mate.last_known.x)) or "nil")
check("Verstaerkung: Suchpunkte im Umkreis verteilt",
  mate and mate2 and mate.last_known and mate2.last_known
    and vector.distance(mate.last_known, vector.new(4050, 1, 0)) <= 10.01
    and vector.distance(mate2.last_known, vector.new(4050, 1, 0)) <= 10.01
    and vector.distance(mate.last_known, mate2.last_known) > 1,
  mate and mate2 and string.format("%.1f/%.1f",
    vector.distance(mate.last_known, vector.new(4050, 1, 0)),
    vector.distance(mate.last_known, mate2.last_known)) or "nil")
check("Verstaerkung: Rufer behaelt echte letzte Position",
  caller and caller.last_known
    and vector.distance(caller.last_known,
      vector.new(4050, 1, 0)) < 0.01,
  caller and tostring(caller.last_known and caller.last_known.x) or "nil")
check("Verstaerkung: Rufer sucht selbst weiter",
  caller and caller.state == "CHASE" and (caller.lost_timer or 0) < 0,
  caller and (caller.state .. "/" .. tostring(caller.lost_timer)) or "nil")
check("Verstaerkung: Entfernter Polizist unberuehrt",
  far_cop and far_cop.state ~= "CHASE",
  far_cop and far_cop.state or "nil")

-- Cooldown: direkt nach dem Ruf loest ein erneuter Sichtverlust
-- keinen neuen Ruf aus (keine zweite Chat-Zeile, kein zweiter Sound).
chat_before = #chat_lines
sounds_before = #played_sounds
if caller then
  caller.target = fleeing
  caller.lost_timer = 6.0
  police_def.on_step(caller, 0.2)
end
check("Verstaerkung: Cooldown verhindert Doppelruf",
  #chat_lines == chat_before and #played_sounds == sounds_before,
  tostring(#chat_lines - chat_before) .. "/" .. tostring(#played_sounds - sounds_before))
end

-- Verstaerkung Eskalation: keine Patrouille im Ruf-Radius (30) -> der
-- Ruf greift im Alarm-Radius (60), sonst kaeme nie jemand an.
do
local runner = make_player("eskalfluechtling", {x = 5400, y = 1, z = 0})
players_list[#players_list + 1] = runner
players_by_name["eskalfluechtling"] = runner
local far_o = minetest.add_entity({x = 5350, y = 1, z = 0}, "tag_agitator:police")
local far_cop = far_o and far_o:get_luaentity()
local caller_o = minetest.add_entity({x = 5370, y = 1, z = 0}, "tag_agitator:police")
local caller = caller_o and caller_o:get_luaentity()
if far_cop and caller then
  far_cop.state = "PATROL"
  caller.state = "CHASE"
  caller.target = runner
  caller.last_known = vector.new(5400, 1, 0)
  caller.lost_timer = 6.0
  caller.call_cd = 0
  police_def.on_step(caller, 0.2)
  check("Verstaerkung: Eskalation holt Patrouille aus 50 Nodes",
    far_cop.state == "CHASE" and far_cop.last_known
      and vector.distance(far_cop.last_known,
        vector.new(5400, 1, 0)) <= 10.01
      and (far_cop.lost_timer or 0) < 0,
    far_cop and (far_cop.state .. "/" .. tostring(
      far_cop.last_known and far_cop.last_known.x)) or "nil")
end
if far_o then far_o:remove() end
if caller_o then caller_o:remove() end
end

-- Suche nach dem Verstaerkungsruf: wer den Suchpunkt erreicht hat,
-- schlaendert in kleinen Schleifen um die letzte bekannte Position
-- (wechseldene Suchziele, Patrouillentempo), statt mit Laufanimation
-- wie eine Statue stehenzubleiben. Erst nach CHASE_LOST_TIME (ab Ruf:
-- +ALARM_GRACE) kehrt er zur Patrouille zurueck.
do
local runner = make_player("suchfluechtling", {x = 5200, y = 1, z = 0})
players_list[#players_list + 1] = runner
players_by_name["suchfluechtling"] = runner
local cop_o = minetest.add_entity({x = 5100, y = 1, z = 0}, "tag_agitator:police")
local cop = cop_o and cop_o:get_luaentity()
if cop then
  cop.state = "CHASE"
  cop.target = nil
  cop.last_known = vector.new(5120, 1, 0)
  cop.lost_timer = -10
  cop.call_cd = 15
  police_def.on_step(cop, 0.2)
  local vel = cop.object:get_velocity()
  check("Suche: Anreise zum Suchpunkt", cop.state == "CHASE" and vel.x > 0,
    cop.state .. "/" .. tostring(vel.x))

  cop.object:set_pos({x = 5120, y = 1, z = 0})
  local max_speed = 0
  local targets = {}
  for _ = 1, 25 do
    police_def.on_step(cop, 0.2)
    local v = cop.object:get_velocity()
    local sp = math.sqrt(v.x * v.x + v.z * v.z)
    if sp > max_speed then max_speed = sp end
    if cop.search_target then
      targets[tostring(math.floor(cop.search_target.x)) .. ","
        .. tostring(math.floor(cop.search_target.z))] = true
    end
  end
  check("Suche: um den Suchpunkt herumlaufen (kein Standbild)",
    max_speed > 0.5 and cop.anim_name == "walk",
    tostring(max_speed) .. "/" .. tostring(cop.anim_name))
  local target_count = 0
  for _ in pairs(targets) do target_count = target_count + 1 end
  check("Suche: wechselt die Suchziele", target_count >= 2,
    tostring(target_count))
  local near = true
  if cop.search_target then
    near = vector.distance(cop.search_target, cop.last_known) <= 4.01
  end
  check("Suche: Suchziele nahe am Suchpunkt", near,
    tostring(cop.search_target and vector.distance(
      cop.search_target, cop.last_known) or "nil"))
  check("Suche: gibt am Suchpunkt nicht vorzeitig auf",
    cop.state == "CHASE", cop.state)

  for _ = 1, 65 do
    police_def.on_step(cop, 0.2)
  end
  check("Suche: nach CHASE_LOST_TIME zurueck zur Patrouille",
    cop.state == "PATROL", cop.state)
end
end

-- i18n-Konsistenz: jeder S("...")-String im Mod-Code braucht einen
-- Key in der .en.tr-Datei (und umgekehrt). Verkettete Literale
-- (S("a" .. "b")) werden zusammengesetzt.
local function read_literal(code, i)
  local j, buf = i + 1, {}
  while true do
    local c = code:sub(j, j)
    if c == '"' then
      return table.concat(buf), j + 1
    end
    if c == "\\" then
      j = j + 2
    else
      buf[#buf + 1] = c
      j = j + 1
    end
  end
end
local function extract_s_strings(code)
  local out, i = {}, 1
  while true do
    local st = code:find('S("', i, true)
    if not st then
      break
    end
    if not code:sub(st - 1, st - 1):match("[%w_]") then
      local lit, j = read_literal(code, st + 2)
      while true do
        local k = j
        while code:sub(k, k):match("%s") do
          k = k + 1
        end
        if code:sub(k, k + 1) ~= ".." then
          break
        end
        k = k + 2
        while code:sub(k, k):match("%s") do
          k = k + 1
        end
        if code:sub(k, k) ~= '"' then
          break
        end
        local lit2, k2 = read_literal(code, k)
        lit = lit .. lit2
        j = k2
      end
      out[#out + 1] = lit
      i = j
    else
      i = st + 2
    end
  end
  return out
end
local function read_tr_keys(path)
  local f = io.open(path, "r")
  if not f then
    return nil
  end
  local keys = {}
  for line in f:lines() do
    if line:sub(1, 1) ~= "#" and line ~= "" then
      local eq = line:find("=", 1, true)
      keys[line:sub(1, eq - 1)] = line:sub(eq + 1)
    end
  end
  f:close()
  return keys
end
for _, domain in ipairs({
  { "agitator_core", { "mods/agitator_core/init.lua", "mods/agitator_core/hud.lua", "mods/agitator_core/players.lua", "mods/agitator_core/menu.lua" } },
  { "agitator_nodes", { "mods/agitator_nodes/init.lua" } },
  { "tag_agitator", {
    "mods/tag_agitator/init.lua",
    "mods/tag_agitator/src/config.lua",
    "mods/tag_agitator/src/detection.lua",
    "mods/tag_agitator/src/police_move.lua",
    "mods/tag_agitator/src/police_perception.lua",
    "mods/tag_agitator/src/police.lua",
    "mods/tag_agitator/src/graffiti.lua",
    "mods/tag_agitator/src/painter_path.lua",
    "mods/tag_agitator/src/painter.lua",
    "mods/tag_agitator/src/hud.lua",
    "mods/tag_agitator/src/sprint.lua",
    "mods/tag_agitator/src/cop_ai.lua",
    "mods/tag_agitator/src/captured.lua",
    "mods/tag_agitator/src/commands.lua",
  } },
}) do
  -- Jede .tr-Datei muss ihre Textdomain deklarieren, sonst landen die
  -- Eintraege unter leerer Domain und der Client findet sie nie
  -- (S() sucht unter "<modname>|<String>").
  local trf = io.open("mods/" .. domain[1] .. "/locale/"
    .. domain[1] .. ".en.tr", "r")
  if trf then
    local first = trf:read("*l")
    trf:close()
    check("i18n: textdomain-Zeile: " .. domain[1],
      first == ("# textdomain: " .. domain[1]), tostring(first))
  end
  local keys = read_tr_keys("mods/" .. domain[1] .. "/locale/"
    .. domain[1] .. ".en.tr")
  check("i18n: .en.tr vorhanden: " .. domain[1], keys ~= nil, "fehlt")
  if keys then
    local used = {}
    for _, file in ipairs(domain[2]) do
      local f = io.open(file, "r")
      if f then
        local code = f:read("*a")
        f:close()
        for _, lit in ipairs(extract_s_strings(code)) do
          used[lit] = true
          if not keys[lit] then
            check("i18n: S-String uebersetzt: " .. domain[1], false, lit)
          end
          if lit:match("%%[%.dxs0-9]") then
            check("i18n: S-String ohne %%-Platzhalter (Args als @1 uebergeben): "
              .. domain[1], false, lit)
          end
        end
      end
    end
    for k in pairs(keys) do
      if not used[k] then
        check("i18n: .tr-Key im Code benutzt: " .. domain[1], false, k)
      end
    end
  end

  -- Deutsch-Datei: muss existieren (Identitaets-Zuordnung), sonst faellt
  -- der Client auf neueren Engine-Versionen vom fehlenden Deutsch in die
  -- mitgelieferte englische Fallback-Datei statt auf den Quelltext.
  local dpath = "mods/" .. domain[1] .. "/locale/" .. domain[1] .. ".de.tr"
  local df = io.open(dpath, "r")
  check("i18n: .de.tr vorhanden: " .. domain[1], df ~= nil, "fehlt")
  if df then
    local dfirst = df:read("*l")
    df:close()
    check("i18n: textdomain-Zeile (de): " .. domain[1],
      dfirst == ("# textdomain: " .. domain[1]), tostring(dfirst))
    local dkeys = read_tr_keys(dpath)
    if keys and dkeys then
      for k in pairs(keys) do
        if not dkeys[k] then
          check("i18n: de.tr-Key fehlt: " .. domain[1], false, k)
        end
      end
      for k in pairs(dkeys) do
        if not keys[k] then
          check("i18n: de.tr-Key zu viel: " .. domain[1], false, k)
        end
      end
    end
  end
end

''')

# ---- Lua-Chunk 2: spaete Verhaltenstests (eigener Chunk, damit das
# 200-Locals-Limit des Haupt-Chunks nicht sprengt). Greift ueber Globals
# auf die Stub-Umgebung aus Chunk 1 zu (results, players_list, registered_entities).
lua.execute(r'''
local function check(name, cond, detail)
  results[#results+1] = {name = name, ok = cond, detail = detail or ""}
end
local urs = players_by_name["urs"]
local police_def = registered_entities["tag_agitator:police"]
-- Chunk 1 baut players_list fuer die Spielerzahl-Tests neu (extra1..n);
-- urs fuer die Sicht-Tests wieder aufnehmen.
local urs_in_list = false
for _, p in ipairs(players_list) do
  if p == urs then urs_in_list = true end
end
if not urs_in_list then players_list[#players_list + 1] = urs end

-- Gefangene (Passanten-Modus) koennen nicht spruehen: on_use_spray
-- bricht ab, bevor ein Vorgang startet oder ein Symbol gezaehlt wird.
do
TagAgitator.graffiti.clear_all()
TagAgitator.graffiti.cooldowns["urs"] = nil
TagAgitator.graffiti.active["urs"] = nil
agitator.level.running = true
agitator.level.symbols = 0
urs:set_pos({x = 3000, y = 1, z = 10})
urs:set_hp(20)
urs:set_wielded_item(
  { get_name = function() return "tag_agitator:spray_can" end })
TagAgitator.captured.start(urs, nil)
TagAgitator.graffiti.on_use_spray(nil, urs,
  { type = "node", under = vector.new(3001, 1, 10),
    above = vector.new(3001, 1, 11) }, "LMB")
check("Gefangen: Spruehen blockiert",
  TagAgitator.graffiti.active["urs"] == nil
  and agitator.level.symbols == 0,
  tostring(TagAgitator.graffiti.active["urs"] ~= nil) .. "/symbols="
    .. tostring(agitator.level.symbols))
TagAgitator.captured.release(urs, "time")
TagAgitator.graffiti.on_use_spray(nil, urs,
  { type = "node", under = vector.new(3001, 1, 10),
    above = vector.new(3001, 1, 11) }, "LMB")
check("Gefangen: nach Freilassung sprueht es wieder",
  TagAgitator.graffiti.active["urs"] ~= nil,
  tostring(TagAgitator.graffiti.active["urs"] ~= nil))
TagAgitator.graffiti.cancel_spray(urs)
TagAgitator.graffiti.active["urs"] = nil
TagAgitator.graffiti.clear_all()
agitator.level.symbols = 0
TagAgitator.hud.hide_captured(urs)
end

-- Meta "! abstand" gilt in ALLEN Levels (Regression 2026-12-19: vorher
-- hatte nur Level 2 das Meta, Level 1/3 zaehlten ohne Mindestabstand).
do
for _, lvl in ipairs({1, 3, 4}) do
  TagAgitator.graffiti.clear_all()
  agitator.level.running = true
  agitator.level.symbols = 0
  agitator.current_level = lvl
  local pts = agitator_mapgen.street_points(lvl)
  local nah, fern = nil, nil
  for _, p in ipairs(pts) do
    local d = vector.distance(p, pts[1])
    if not nah and d > 0.1 and d < 20 then nah = p end
    if not fern and d > 25 then fern = p end
  end
  check("Abstand Level " .. lvl .. ": Test-Punkte gefunden",
    nah ~= nil and fern ~= nil)
  if nah and fern then
    TagAgitator.graffiti.place_graffiti(pts[1], {x=0, y=0, z=1}, nil)
    TagAgitator.graffiti.place_graffiti(nah, {x=0, y=0, z=1}, nil)
    check("Abstand Level " .. lvl .. ": zu nah nicht gezaehlt",
      agitator.level.symbols == 1, tostring(agitator.level.symbols))
    TagAgitator.graffiti.place_graffiti(fern, {x=0, y=0, z=1}, nil)
    check("Abstand Level " .. lvl .. ": entfernt gezaehlt",
      agitator.level.symbols == 2, tostring(agitator.level.symbols))
  end
  TagAgitator.graffiti.clear_all()
  agitator.level.symbols = 0
end
agitator.current_level = 2
end

-- Hoeren: Dosenschuetteln dreht PATROL-Patrouillen im Hoer-Radius zur
-- Quelle; CHASE-Patrouillen lassen sich nicht ablenken.
do
local hear_o = minetest.add_entity({x=3000, y=1, z=30}, "tag_agitator:police")
local chase_o = minetest.add_entity({x=3000, y=1, z=34}, "tag_agitator:police")
local hear_e = hear_o and hear_o:get_luaentity()
local chase_e = chase_o and chase_o:get_luaentity()
check("Hoeren: Test-Patrouillen da", hear_e ~= nil and chase_e ~= nil)
if hear_e and chase_e then
  hear_e.state = "PATROL"
  chase_e.state = "CHASE"
  local turned = TagAgitator.police.hear_sound({x=3000, y=1, z=40})
  check("Hoeren: PATROL-Patrouille dreht zur Quelle",
    hear_e.look_target ~= nil and (hear_e.look_timer or 0) > 0,
    tostring(hear_e.look_target) .. "/" .. tostring(hear_e.look_timer))
  check("Hoeren: CHASE-Patrouille nicht abgelenkt",
    chase_e.look_target == nil, tostring(chase_e.look_target))
  check("Hoeren: Rueckgabewert zaehlt gedrehte Patrouillen", turned == 1,
    tostring(turned))
end
end

-- Sicht-Eskalation: Sichtung macht SUSPICIOUS (GELB), gehaltener
-- Blickkontakt ueber SUSPICION_TIME (1,5 s) eskaliert zu CHASE (ROT).
do
local esc_o = minetest.add_entity({x=2000, y=1, z=0}, "tag_agitator:police")
local esc = esc_o and esc_o:get_luaentity()
check("Eskalation: Test-Patrouille da", esc ~= nil)
if esc then
  esc.waypoints = nil
  esc.state = "PATROL"
  urs:set_pos({x=2000, y=1, z=8})
  urs:set_hp(20)
  TagAgitator.captured.release(urs, "time")
  police_def.on_step(esc, 0.2)
  check("Eskalation: Sichtung macht SUSPICIOUS",
    esc.state == "SUSPICIOUS" and esc.target == urs,
    tostring(esc.state))
  police_def.on_step(esc, 1.0)
  check("Eskalation: unter 1,5 s noch SUSPICIOUS",
    esc.state == "SUSPICIOUS", tostring(esc.state))
  police_def.on_step(esc, 1.0)
  check("Eskalation: nach 1,5 s CHASE",
    esc.state == "CHASE", tostring(esc.state))
  local alarm_txt = nil
  for k, h in pairs(urs) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(h) == "table" and h.name == "tag_agitator_alarm" then
      alarm_txt = h.text
    end
  end
  check("Eskalation: ROT-Alarm im HUD",
    alarm_txt ~= nil and alarm_txt:find("Verfolgung", 1, true) ~= nil,
    tostring(alarm_txt))
  TagAgitator.hud.set_alarm(urs, "sicher")
end
end

-- HUD-Alarm (Annäherungs-Anzeige): kompletter Lebenszyklus ueber die
-- echte Zustandsmaschine der Patrouille - GRUEN (sicher), GELB
-- (Verdacht), ROT (Verfolgung), Entkommen zurueck auf GRUEN. Deckt die
-- bisherigen Fehlerquellen ab: haengender ROT-Alarm nach Entkommen,
-- doppelte Alarm-Elemente und verlorener Zustand nach Rejoin.
do
local hud_p = make_player("hud_alarm", {x=2500, y=1, z=8})
players_list[#players_list+1] = hud_p
players_by_name["hud_alarm"] = hud_p

local function alarm_element(p)
  for k, v in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      return v
    end
  end
  return nil
end
local function alarm_count(p)
  local n = 0
  for k, v in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      n = n + 1
    end
  end
  return n
end

-- Grundzustand: GRUEN (wie beim Join)
TagAgitator.hud.reset_alarm(hud_p)
local el = alarm_element(hud_p)
check("Alarm: Start GRUEN", el ~= nil
  and el.text:find("Sicher", 1, true) ~= nil and el.number == 0x55ff55,
  tostring(el and el.text))

local cop_o = minetest.add_entity({x=2500, y=1, z=0}, "tag_agitator:police")
local cop = cop_o and cop_o:get_luaentity()
check("Alarm: Test-Patrouille da", cop ~= nil)
if cop then
  cop.waypoints = nil
  cop.state = "PATROL"
  cop.object:set_yaw(0)

  -- Annäherung: Sichtkontakt macht GELB (Verdacht)
  police_def.on_step(cop, 0.2)
  el = alarm_element(hud_p)
  check("Alarm: GELB bei Verdacht", cop.state == "SUSPICIOUS"
    and el ~= nil and el.text:find("Verdacht", 1, true) ~= nil
    and el.number == 0xffaa00, tostring(el and el.text))
  check("Alarm: kein doppeltes Element bei GELB", alarm_count(hud_p) == 1)

  -- 1,5 s Blickkontakt: ROT (Verfolgung)
  police_def.on_step(cop, 1.0)
  police_def.on_step(cop, 1.0)
  el = alarm_element(hud_p)
  check("Alarm: ROT bei Verfolgung", cop.state == "CHASE"
    and el ~= nil and el.text:find("Verfolgung", 1, true) ~= nil
    and el.number == 0xff5555, tostring(el and el.text))
  check("Alarm: kein doppeltes Element bei ROT", alarm_count(hud_p) == 1)

  -- Entkommen: Sichtkontakt verlieren -> Ruf + Suche -> Aufgabe:
  -- die Anzeige muss zurueck auf GRUEN gehen (nicht haengen bleiben)
  hud_p:set_pos({x=2500, y=1, z=120})
  for _ = 1, 24 do police_def.on_step(cop, 1.0) end
  check("Alarm: Patrouille nach Verlust zurueck in PATROL",
    cop.state == "PATROL", tostring(cop.state))
  el = alarm_element(hud_p)
  check("Alarm: GRUEN nach Entkommen", el ~= nil
    and el.text:find("Sicher", 1, true) ~= nil and el.number == 0x55ff55,
    tostring(el and el.text))
  check("Alarm: kein doppeltes Element nach Entkommen",
    alarm_count(hud_p) == 1)

  -- Wiederholtes PATROL ohne Sichtkontakt: keine HUD-Spam-Neuanlage
  for _ = 1, 5 do police_def.on_step(cop, 0.2) end
  check("Alarm: ruhiges PATROL ohne Neuanlage",
    alarm_count(hud_p) == 1, tostring(alarm_count(hud_p)))

  -- Zwei Patrouillen jagen denselben Spieler: gibt EINE auf, darf der
  -- Alarm nicht auf GRUEN zurueckfallen (die andere jagt noch).
  local cop2_o = minetest.add_entity({x=2500, y=1, z=4}, "tag_agitator:police")
  local cop2 = cop2_o and cop2_o:get_luaentity()
  if cop2 then
    cop2.waypoints = nil
    cop2.state = "PATROL"
    cop2.object:set_yaw(0)
    hud_p:set_pos({x=2500, y=1, z=8})
    police_def.on_step(cop, 0.2)
    police_def.on_step(cop2, 0.2)
    police_def.on_step(cop, 1.6)
    police_def.on_step(cop2, 1.6)
    check("Alarm: beide Patrouillen in CHASE",
      cop.state == "CHASE" and cop2.state == "CHASE",
      tostring(cop.state) .. "/" .. tostring(cop2.state))
    el = alarm_element(hud_p)
    check("Alarm: ROT bei zwei Verfolgern", el ~= nil
      and el.text:find("Verfolgung", 1, true) ~= nil, tostring(el and el.text))

    -- nur die zweite Patrouille verliert den Spieler: ROT bleibt
    hud_p:set_pos({x=2500, y=1, z=120})
    for _ = 1, 24 do police_def.on_step(cop2, 1.0) end
    check("Alarm: zweite Patrouille in PATROL",
      cop2.state == "PATROL", tostring(cop2.state))
    el = alarm_element(hud_p)
    check("Alarm: ROT bleibt solange die erste jagt", el ~= nil
      and el.text:find("Verfolgung", 1, true) ~= nil, tostring(el and el.text))

    -- jetzt gibt auch die erste auf: GRUEN
    for _ = 1, 24 do police_def.on_step(cop, 1.0) end
    el = alarm_element(hud_p)
    check("Alarm: GRUEN nachdem die letzte aufgibt", el ~= nil
      and el.text:find("Sicher", 1, true) ~= nil, tostring(el and el.text))
  end

  -- Verhaftung (echter Pfad ueber arrest_player): NPC-Status (blau)
  TagAgitator.police.arrest_player(hud_p)
  el = alarm_element(hud_p)
  check("Alarm: NPC-Status gefangen", el ~= nil
    and el.text:find("Getarnt", 1, true) ~= nil and el.number == 0x5599ff,
    tostring(el and el.text))
  check("Alarm: Gefangener hat NPC statt GRUEN",
    TagAgitator.captured.is_captured("hud_alarm") == true)
  TagAgitator.captured.release(hud_p, "time")

  -- Rejoin-Simulation: HUD-Zustand weg -> neuer Alarm muss angelegt
  -- werden (hud.clear loescht beim Leaveplayer die IDs)
  for _, cb in ipairs(registered_on_leave) do cb(hud_p) end
  for _, cb in ipairs(registered_on_join) do cb(hud_p) end
  el = alarm_element(hud_p)
  check("Alarm: nach Rejoin wieder GRUEN angelegt", el ~= nil
    and el.text:find("Sicher", 1, true) ~= nil,
    tostring(el and el.text))
end
end

-- Persistenz: gezaehlte Graffiti landen sofort im mod_storage
-- (ueberleben Serverneustarts), clear_all raeumt den Storage leer.
do
TagAgitator.graffiti.clear_all()
agitator.level.running = true
agitator.level.symbols = 0
local pers = agitator_mapgen.street_points(2)
TagAgitator.graffiti.place_graffiti(pers[1], {x=0, y=0, z=1}, nil)
local key = minetest.pos_to_string(pers[1])
local raw = minetest.get_mod_storage():get_string("graffiti")
local back = minetest.deserialize(raw)
check("Persistenz: Symbol im Storage",
  TagAgitator.graffiti.storage[key] ~= nil
  and back ~= nil and back[key] ~= nil,
  tostring(raw))
TagAgitator.graffiti.clear_all()
local raw2 = minetest.get_mod_storage():get_string("graffiti")
local back2 = minetest.deserialize(raw2)
check("Persistenz: clear_all leert Storage",
  TagAgitator.graffiti.storage[key] == nil
  and back2 ~= nil and next(back2) == nil,
  tostring(raw2))
agitator.level.symbols = 0
end

-- Statische Checks: Default-Sounds muessen als .ogg existieren
-- (fehlende Dateien = stiller Mod, fällt im Spiel nicht auf).
do
local missing = {}
local function want_sound(mod, name)
  if name == "" then return end
  local f = io.open("mods/" .. mod .. "/sounds/" .. name .. ".ogg", "rb")
  if not f then missing[#missing + 1] = mod .. ":" .. name end
  if f then f:close() end
end

-- Finaler Sieg (letztes Level): Polizei/Passanten/Maler werden entfernt,
-- gefangene Spieler freigegeben - keine Verhaftungen/Maler-Rufe mehr.
do
local last = #agitator_mapgen.LEVELS
local origin = agitator_mapgen.level_origin(last)
local center = vector.offset(origin, 64, 1, 64)
local cop_win = minetest.add_entity(center, "tag_agitator:police")
local passant_win = minetest.add_entity(center, "agitator_npcs:passant")
local painter_win = minetest.add_entity(center, "tag_agitator:painter", "(64,1,64)")
local key_win = "(64,1,64)"
TagAgitator.painter.is_summoned(key_win)
TagAgitator.captured.start(urs, 60)
agitator.current_level = last
agitator.level.running = true
agitator.level.symbols = agitator_mapgen.LEVELS[last].required_symbols
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Finaler Sieg: running aus", agitator.level.running == false)
check("Finaler Sieg: Patrouille entfernt",
  cop_win.removed == true, tostring(cop_win.removed))
check("Finaler Sieg: Passant entfernt",
  passant_win.removed == true, tostring(passant_win.removed))
check("Finaler Sieg: Maler entfernt",
  painter_win.removed == true, tostring(painter_win.removed))
check("Finaler Sieg: Maler-Summon frei",
  TagAgitator.painter.is_summoned(key_win) == false)
check("Finaler Sieg: Gefangene frei",
  TagAgitator.captured.is_captured("urs") == false)
-- Folgetests wieder mit Level 2
agitator.start_level(2)
for _, p in ipairs(pending) do p.f() end
end

-- Server-Betrieb: Das Level-Menue oeffnet sich beim Join automatisch
-- (Privileg server, kein laufendes Level), Erstanmeldung verkettet es
-- nach der Charakter-Wahl.
do
local function count_menu_formspecs(pname, from)
  local n = 0
  for i = from, #shown_formspecs do
    if shown_formspecs[i].name == pname
        and shown_formspecs[i].form == "agitator:levels" then
      n = n + 1
    end
  end
  return n
end

local was_running = agitator.level.running
agitator.level.running = false
pending = {}

-- privilegierte(r) Host mit gewaehltem Charakter: Menue beim Join
server_privs["host"] = true
local host = make_player("host", {x=2600, y=1, z=8})
players_list[#players_list+1] = host
players_by_name["host"] = host
host:get_meta():set_string("agitator_gender", "m")
local fs_before = #shown_formspecs
for _, cb in ipairs(registered_on_join) do cb(host) end
for _, f in ipairs(pending) do f.f() end
check("Menue: Join oeffnet Level-Menue (server-Priv)",
  count_menu_formspecs("host", fs_before + 1) == 1)
check("Menue: Join oeffnet kein Gender-Dialog",
  host:get_meta():get_string("agitator_gender") ~= "")

-- kein Privileg: kein automatisches Menue
local guest = make_player("guest", {x=2600, y=1, z=12})
players_list[#players_list+1] = guest
players_by_name["guest"] = guest
guest:get_meta():set_string("agitator_gender", "f")
fs_before = #shown_formspecs
pending = {}
for _, cb in ipairs(registered_on_join) do cb(guest) end
for _, f in ipairs(pending) do f.f() end
check("Menue: ohne server-Priv kein Auto-Menue",
  count_menu_formspecs("guest", fs_before + 1) == 0)

-- laufendes Level: kein Auto-Menue (nervt sonst bei jedem Rejoin)
pending = {}
agitator.level.running = true
fs_before = #shown_formspecs
for _, cb in ipairs(registered_on_join) do cb(host) end
for _, f in ipairs(pending) do f.f() end
check("Menue: kein Auto-Menue waehrend ein Level laeuft",
  count_menu_formspecs("host", fs_before + 1) == 0)
agitator.level.running = false

-- Erstanmeldung: nach der Charakter-Wahl verkettet das Menue
local newbie = make_player("newbie", {x=2600, y=1, z=16})
players_list[#players_list+1] = newbie
players_by_name["newbie"] = newbie
server_privs["newbie"] = true
pending = {}
for _, cb in ipairs(registered_on_join) do cb(newbie) end
for _, f in ipairs(pending) do f.f() end
fs_before = #shown_formspecs
for _, f in ipairs(registered_on_receive) do
  f(newbie, "agitator:gender", { male = true })
end
check("Menue: Charakter-Wahl setzt Gender",
  newbie:get_meta():get_string("agitator_gender") == "m")
check("Menue: nach Charakter-Wahl oeffnet das Level-Menue",
  count_menu_formspecs("newbie", fs_before + 1) == 1)

server_privs["host"] = nil
server_privs["newbie"] = nil
pending = {}
agitator.level.running = was_running

-- Privileg-Schutz des Start-Klicks: ohne server-Priv startet der
-- Klick auf "Starten" kein Level (das Menue kann automatisch erscheinen).
do
agitator.level.running = false
local level_before = agitator.current_level
fs_before = #shown_formspecs
for _, f in ipairs(registered_on_receive) do
  f(guest, "agitator:levels", { start = true })
end
check("Menue: ohne Priv kein Levelstart",
  agitator.level.running == false
  and agitator.current_level == level_before,
  tostring(agitator.current_level))
check("Menue: ohne Priv kein Neustart-Formspec",
  count_menu_formspecs("guest", fs_before + 1) == 0)
end

server_privs["host"] = nil
server_privs["newbie"] = nil
pending = {}
agitator.level.running = was_running
end
local cf = io.open("mods/tag_agitator/src/config.lua", "r")
if cf then
  local src = cf:read("*a")
  cf:close()
  for set, def in src:gmatch('get_%w+%("([%w_.]+)",%s*"([^"]*)"%)') do
    if set:find("sound", 1, true) then
      for name in def:gmatch("[^,%s]+") do
        want_sound("tag_agitator", name)
      end
    end
  end
else
  check("Sounds: config.lua lesbar", false, "fehlt")
end
for _, name in ipairs({"win_theme", "win_theme_1", "win_theme_2"}) do
  want_sound("agitator_core", name)
end
check("Sounds: alle Default-Sounds vorhanden", #missing == 0,
  table.concat(missing, ", "))
end

-- Statische Checks: jede im Code referenzierte agitator_*-Textur
-- und jedes Modell muss existieren (Tippfehler => fehlende Skin im Spiel).
do
local tex_dirs = {}
for _, mod in ipairs({"agitator_core", "agitator_mapgen", "agitator_nodes",
    "agitator_npcs", "tag_agitator"}) do
  tex_dirs[#tex_dirs + 1] = "mods/" .. mod .. "/textures/"
end
local function exists(rel)
  local f = io.open(rel, "rb")
  if f then f:close() return true end
  return false
end
local missing = {}
local files = {
  "mods/agitator_core/init.lua", "mods/agitator_core/hud.lua",
  "mods/agitator_core/players.lua", "mods/agitator_core/menu.lua",
  "mods/agitator_nodes/init.lua",
  "mods/agitator_mapgen/init.lua", "mods/agitator_npcs/init.lua",
  "mods/agitator_npcs/wander.lua",
  "mods/tag_agitator/init.lua", "mods/tag_agitator/src/graffiti.lua",
  "mods/tag_agitator/src/police_move.lua",
  "mods/tag_agitator/src/police_perception.lua",
  "mods/tag_agitator/src/police.lua", "mods/tag_agitator/src/hud.lua",
  "mods/tag_agitator/src/cop_ai.lua",
  "mods/tag_agitator/src/captured.lua", "mods/tag_agitator/src/painter_path.lua",
  "mods/tag_agitator/src/painter.lua",
  "mods/tag_agitator/src/sprint.lua",
}
for _, file in ipairs(files) do
  local f = io.open(file, "r")
  if f then
    local src = f:read("*a")
    f:close()
    for tex in src:gmatch('"([%w_]+%.png)"') do
      if tex:sub(1, 9) == "agitator_" then
        local found = false
        for _, dir in ipairs(tex_dirs) do
          if exists(dir .. tex) then found = true break end
        end
        if not found then missing[#missing + 1] = tex end
      end
    end
    for mdl in src:gmatch('"([%w_]+%.b3d)"') do
      if mdl:sub(1, 9) == "agitator_" then
        if not exists("mods/tag_agitator/models/" .. mdl)
            and not exists("mods/agitator_core/models/" .. mdl)
            and not exists("mods/agitator_npcs/models/" .. mdl) then
          missing[#missing + 1] = mdl
        end
      end
    end
  end
end
check("Assets: alle referenzierten agitator_*-Texturen/Modelle vorhanden",
  #missing == 0, table.concat(missing, ", "))
end

-- Statische Checks: mod.conf-Dependencies muessen auf Mods des Spiels
-- aufloesbar sein.
do
local mod_names = {"agitator_core", "agitator_mapgen", "agitator_nodes",
  "agitator_npcs", "tag_agitator"}
local mods = {}
for _, m in ipairs(mod_names) do mods[m] = true end
for _, m in ipairs(mod_names) do
  local f = io.open("mods/" .. m .. "/mod.conf", "r")
  if f then
    local src = f:read("*a")
    f:close()
    for field in src:gmatch("depends = ([^\n]+)") do
      for dep in field:gmatch("[^,%s]+") do
        if dep ~= "default" and not mods[dep] then
          check("Dependencies: " .. m .. " -> " .. dep, false, "Mod fehlt")
        end
      end
    end
  end
end
check("Dependencies: alle aufloesbar", true)
end

do
  local old_get = minetest.settings.get
  minetest.settings.get = function(_, key)
    if key == "tag_agitator.police_painter_sound" then return "spray_hiss" end
    return nil
  end
  TagAgitator.config.reload()
  local custom_loaded = TagAgitator.config.police_painter_sound == "spray_hiss"
  local custom_registered = TagAgitator.police.sound_available["spray_hiss"] == true
  minetest.settings.get = old_get
  TagAgitator.config.reload()
  check("Sounds: Maler-Setting und Reload-Registrierung",
    custom_loaded and custom_registered,
    tostring(custom_loaded) .. "/" .. tostring(custom_registered))
  check("Sounds: Reload stellt Default-Soundlisten wieder her",
    TagAgitator.config.police_painter_sound == "ich_ruf_den_maler"
      and TagAgitator.police.sound_available["spray_hiss"] == nil)
end

do
  local function pos_eq(p, x, y, z)
    return p ~= nil and math.abs(p.x - x) < 1e-9
      and math.abs(p.y - y) < 1e-9 and math.abs(p.z - z) < 1e-9
  end
  local function pos_str(p)
    return p and ("%s,%s,%s"):format(p.x, p.y, p.z) or "nil"
  end
  local pp = TagAgitator.config.parse_pos
  local has_pp = type(pp) == "function"
  check("Config: parse_pos existiert (fuer Tests exportiert)",
    has_pp, type(pp))
  if has_pp then
    local p_valid = pp("1,2,3", "0,10,0")
    check("Config: parse_pos gueltig", pos_eq(p_valid, 1, 2, 3), pos_str(p_valid))
    local p_float = pp(" -1.5 , 2 , 3 ", "0,10,0")
    check("Config: parse_pos float + whitespace",
      pos_eq(p_float, -1.5, 2, 3), pos_str(p_float))
    local p_dots = pp(".5,-.5,5.", "0,10,0")
    check("Config: parse_pos fuehrende/abschliessende Punkte",
      pos_eq(p_dots, 0.5, -0.5, 5), pos_str(p_dots))
    local p_badnum = pp("1.2.3,4,5", "0,10,0")
    check("Config: parse_pos Teil-Number faellt auf Default",
      pos_eq(p_badnum, 0, 10, 0), pos_str(p_badnum))
    local p_fallback = pp("kaputt", "5,10,5")
    check("Config: parse_pos Fallback-Parameter wird geparst",
      pos_eq(p_fallback, 5, 10, 5), pos_str(p_fallback))
    local p_doublebad = pp("kaputt", "auch_kaputt")
    check("Config: parse_pos ungueltiger Fallback -> Notfall",
      pos_eq(p_doublebad, 0, 10, 0), pos_str(p_doublebad))
  end
  local old_get = minetest.settings.get
  minetest.settings.get = function(_, key)
    if key == "tag_agitator.spawn_pos" then return "1.2.3,4,5" end
    return nil
  end
  TagAgitator.config.reload()
  local p_reload = TagAgitator.config.spawn_pos
  minetest.settings.get = old_get
  TagAgitator.config.reload()
  check("Config: reload mit ungueltiger spawn_pos faellt auf Default",
    pos_eq(p_reload, 0, 10, 0), pos_str(p_reload))
  check("Config: reload danach wieder Default",
    pos_eq(TagAgitator.config.spawn_pos, 0, 10, 0),
    pos_str(TagAgitator.config.spawn_pos))
end

do
  local plf = agitator_mapgen.parse_level_file
  local has_plf = type(plf) == "function"
  check("Mapgen: parse_level_file existiert (fuer Tests exportiert)",
    has_plf, type(plf))
  if has_plf then
    local function write_tmp(content)
      local path = os.tmpname()
      local fh = assert(io.open(path, "w"))
      fh:write(content)
      fh:close()
      return path
    end
    local function log_matches(needle, from)
      local n = 0
      for i = from, #log_lines do
        if log_lines[i]:find(needle, 1, true) then
          n = n + 1
        end
      end
      return n
    end

    -- Bestandslevel muessen unveraendert laden: die Trenn-Leerzeilen
    -- in level1/level3 duerfen nicht als Kartenzeilen zaehlen.
    local levels_ok = #agitator_mapgen.LEVELS > 0
    local detail = {}
    for i, cfg in ipairs(agitator_mapgen.LEVELS) do
      local expected = i == 10 and 256 or (i >= 7 and 192 or 128)
      if cfg.map.w ~= expected or cfg.map.h ~= expected then
        levels_ok = false
        detail[#detail + 1] = ("L%d:%dx%d"):format(i, cfg.map.w, cfg.map.h)
      end
    end
    check("Mapgen: Levelgroessen (1-6=128, 7-9=192, 10=256)",
      levels_ok, table.concat(detail, " "))

    -- Leerzeile INNERHALB der Karte zaehlt als '.'-Zeile + Warning.
    local p1 = write_tmp("! zeit: 60\n###\n#.#\n\n#.#\n###\n")
    local log_from = #log_lines + 1
    local m1 = plf(p1)
    os.remove(p1)
    check("Mapgen: Innen-Leerzeile zaehlt als Kartenzeile",
      m1 and m1.h == 5 and m1.w == 3 and m1.rows[3] == ""
        and m1.meta.zeit == "60",
      m1 and ("h=" .. m1.h .. " w=" .. m1.w ..
        " row3=" .. string.format("%q", m1.rows[3])) or "nil")
    check("Mapgen: Warning zur Innen-Leerzeile geloggt",
      log_matches("Leerzeile in der Karte", log_from) == 1,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- Fuehrende Leerzeilen (Meta/Map-Trenner) zaehlen nicht.
    local p2 = write_tmp("! zeit: 60\n\n\n###\n#.#\n")
    log_from = #log_lines + 1
    local m2 = plf(p2)
    os.remove(p2)
    check("Mapgen: Trenn-Leerzeilen vor Karte werden uebersprungen",
      m2 and m2.h == 2 and m2.rows[1] == "###",
      m2 and ("h=" .. m2.h) or "nil")
    check("Mapgen: keine Warning fuer Trenn-Leerzeilen",
      log_matches("Leerzeile in der Karte", log_from) == 0,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- Trailing Leerzeilen werden abgeschnitten, ohne Warning.
    local p3 = write_tmp("###\n#.#\n\n\n")
    log_from = #log_lines + 1
    local m3 = plf(p3)
    os.remove(p3)
    check("Mapgen: End-Leerzeilen abgeschnitten",
      m3 and m3.h == 2, m3 and ("h=" .. m3.h) or "nil")
    check("Mapgen: keine Warning fuer End-Leerzeilen",
      log_matches("Leerzeile in der Karte", log_from) == 0,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- Kombiniert: innen zaehlt als Zeile, Ende wird abgeschnitten.
    local p4 = write_tmp("###\n\n#.#\n\n")
    log_from = #log_lines + 1
    local m4 = plf(p4)
    os.remove(p4)
    check("Mapgen: innen zaehlt + Ende abgeschnitten (kombiniert)",
      m4 and m4.h == 3 and m4.rows[2] == "" and m4.rows[3] == "#.#",
      m4 and ("h=" .. m4.h) or "nil")
    check("Mapgen: genau eine Warning im Kombinationsfall",
      log_matches("Leerzeile in der Karte", log_from) == 1,
      tostring(log_matches("Leerzeile in der Karte", log_from)))

    -- '!'-Zeile INNERHALB der Karte (Review PR #51, P2): zaehlt als
    -- '.'-Zeile, ueberschreibt kein Meta, Warning mit Position.
    local p5 = write_tmp("! zeit: 60\n###\n! zeit: 999\n#.#\n")
    log_from = #log_lines + 1
    local m5 = plf(p5)
    os.remove(p5)
    check("Mapgen: '!'-Zeile in der Karte zaehlt als Kartenzeile",
      m5 and m5.h == 3 and m5.rows[1] == "###" and m5.rows[2] == ""
        and m5.rows[3] == "#.#",
      m5 and ("h=" .. m5.h) or "nil")
    check("Mapgen: '!'-Zeile in der Karte ueberschreibt kein Meta",
      m5 and m5.meta.zeit == "60",
      m5 and tostring(m5.meta.zeit) or "nil")
    check("Mapgen: Warning zur '!'-Zeile in der Karte geloggt",
      log_matches("Meta-Eintrag nicht uebernommen", log_from) == 1,
      tostring(log_matches("Meta-Eintrag nicht uebernommen", log_from)))

    -- Meta-Zeilen im Kopf (auch mit Trenn-Leerzeilen dazwischen) bleiben
    -- Meta und loesen keine Warning aus.
    local p6 = write_tmp("! zeit: 60\n\n! symbole: 2\n###\n")
    log_from = #log_lines + 1
    local m6 = plf(p6)
    os.remove(p6)
    check("Mapgen: Meta im Kopf wird weiter eingelesen",
      m6 and m6.meta.zeit == "60" and m6.meta.symbole == "2"
        and m6.h == 1,
      m6 and ("zeit=" .. tostring(m6.meta.zeit) .. " h=" .. m6.h) or "nil")
    check("Mapgen: keine Warning fuer Meta im Kopf",
      log_matches("Leerzeile in der Karte", log_from) == 0
        and log_matches("Meta-Eintrag nicht uebernommen", log_from) == 0
        and log_matches("als Meta verworfen", log_from) == 0,
      "warnings=" .. tostring(log_matches("Leerzeile in der Karte", log_from)
        + log_matches("Meta-Eintrag nicht uebernommen", log_from)
        + log_matches("als Meta verworfen", log_from)))

    -- '!'-Zeile am Dateiende: keine Kartenzeile, kein Meta, aber Warning
    -- (der Meta-Wunsch darf nicht still verloren gehen).
    local p7 = write_tmp("###\n#.#\n! zeit: 999\n")
    log_from = #log_lines + 1
    local m7 = plf(p7)
    os.remove(p7)
    check("Mapgen: '!'-Zeile am Dateiende zaehlt nicht als Kartenzeile",
      m7 and m7.h == 2, m7 and ("h=" .. m7.h) or "nil")
    check("Mapgen: '!'-Zeile am Dateiende ueberschreibt kein Meta",
      m7 and m7.meta.zeit == nil,
      m7 and tostring(m7.meta.zeit) or "nil")
    check("Mapgen: Warning fuer '!'-Zeile am Dateiende",
      log_matches("als Meta verworfen", log_from) == 1,
      tostring(log_matches("als Meta verworfen", log_from)))
  end
end

do
  -- Issue #43: Der ARREST-Zustand ist entfernt; eine Verhaftung ueber
  -- den echten CHASE-Pfad (Sichtkontakt + ARREST_DIST) fuehrt den Cop
  -- direkt nach RETURN.
  check("Polizei: ARREST-Zustand entfernt (#43)",
    TagAgitator.police.STATE.ARREST == nil,
    tostring(TagAgitator.police.STATE.ARREST))
  local victim = make_player("arrestopfer", {x = 5300, y = 1, z = 1})
  victim:set_hp(20)
  local saved_players = players_list
  players_list = { victim }
  players_by_name["arrestopfer"] = victim
  local cop_o = minetest.add_entity({x = 5300, y = 1, z = 0},
    "tag_agitator:police")
  local cop = cop_o and cop_o:get_luaentity()
  if cop then
    cop.state = "CHASE"
    cop.target = nil
    cop.chase_name = nil
    police_def.on_step(cop, 0.1)
    check("Polizei: Verhaftung ueber CHASE-Pfad greift (#43)",
      TagAgitator.captured.is_captured("arrestopfer") == true,
      tostring(TagAgitator.captured.is_captured("arrestopfer")))
    check("Polizei: nach Verhaftung direkt RETURN (#43)",
      cop.state == "RETURN", tostring(cop.state))
    TagAgitator.captured.release(victim, "reset")
    cop_o:remove()
  else
    check("Polizei: Verhaftung ueber CHASE-Pfad greift (#43)", false,
      "Cop konnte nicht gespawnt werden")
    check("Polizei: nach Verhaftung direkt RETURN (#43)", false,
      "Cop konnte nicht gespawnt werden")
  end
  players_list = saved_players
  players_by_name["arrestopfer"] = nil
  victim:set_hp(20)
end

do
  -- Issue #37: clear_all (z. B. /tag_agitator cleargraffiti) muss den
  -- Score mit zuruecksetzen - sonst zaehlen neu gespruehte Symbole
  -- doppelt und loesen einen vorzeitigen Sieg aus. Repro: 3 Symbole
  -- zaehlen, clear_all, 1 neues Symbol -> darf 1 zaehlen, nicht 4.
  local saved_storage = TagAgitator.graffiti.storage
  local saved_objects = TagAgitator.graffiti.objects
  local saved_counted = agitator.counted_symbols
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_symbols = agitator.level.symbols
  TagAgitator.graffiti.storage = {}
  TagAgitator.graffiti.objects = {}
  agitator.counted_symbols = {}
  agitator.current_level = 1
  agitator.level.running = true
  agitator.level.symbols = 0
  local dir = {x = 0, y = 0, z = 1}
  TagAgitator.graffiti.place_graffiti({x = 10, y = 1, z = 10}, dir, nil)
  TagAgitator.graffiti.place_graffiti({x = 50, y = 1, z = 50}, dir, nil)
  TagAgitator.graffiti.place_graffiti({x = 90, y = 1, z = 90}, dir, nil)
  check("Score: Setup - drei Symbole gezaehlt (#37)",
    agitator.level.symbols == 3, tostring(agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  check("Score: clear_all setzt den Zaehler zurueck (#37)",
    agitator.level.symbols == 0, tostring(agitator.level.symbols))
  check("Score: clear_all leert counted_symbols (#37)",
    next(agitator.counted_symbols) == nil,
    tostring(next(agitator.counted_symbols)))
  TagAgitator.graffiti.place_graffiti({x = 10, y = 1, z = 10}, dir, nil)
  check("Score: neues Symbol zaehlt nach clear_all einzeln (#37)",
    agitator.level.symbols == 1, tostring(agitator.level.symbols))
  check("Score: kein vorzeitiger Sieg nach clear_all (#37)",
    agitator.level.symbols < agitator_mapgen.LEVELS[1].required_symbols,
    tostring(agitator.level.symbols) .. "/"
      .. agitator_mapgen.LEVELS[1].required_symbols)
  -- Test-Decals entfernen, dann alten Zustand restaurieren.
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.storage = saved_storage
  TagAgitator.graffiti.objects = saved_objects
  agitator.counted_symbols = saved_counted
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
end

do
  -- Issues #39/#45: Join-Handler (Dose nachreichen, Rejoiner-Teleport)
  -- und Fall-Netz waehrend eines laufenden Levels.
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_spawn = agitator.level.spawn_pos
  local saved_locked = agitator.level.time_locked
  local saved_time_left = agitator.level.time_left
  local saved_symbols = agitator.level.symbols
  local saved_players = players_list

  local function join_player(name, pos)
    local p = make_player(name, pos)
    p:get_meta():set_string("agitator_gender", "m")
    players_by_name[name] = p
    for _, f in ipairs(registered_on_join) do f(p) end
    return p
  end

  -- #45: Dose wird beim Join nachgereicht (Inventar startet leer).
  agitator.level.running = false
  agitator.level.time_locked = false
  local p1 = join_player("dose_test", {x = -288, y = 1, z = -288})
  check("Join: Dose wird nachgereicht (#45)",
    p1:get_inventory():contains_item("main", "tag_agitator:spray_can") == true,
    "keine Dose im Inventar")
  for _, f in ipairs(registered_on_join) do f(p1) end
  check("Join: Rejoin mit Dose bleibt konsistent (#45)",
    p1:get_inventory():contains_item("main", "tag_agitator:spray_can") == true,
    "Dose nach Rejoin weg?")

  -- #39a: Rejoiner mitten im laufenden Level.
  agitator.current_level = 1
  agitator.level.running = true
  agitator.level.time_locked = true
  agitator.level.spawn_pos = vector.new(10, 1, 10)
  agitator.level.time_left = 9999
  agitator.level.symbols = 0
  local spawn = vector.new(10, 1, 10)
  local p2 = join_player("rejoiner_lobby", {x = -288, y = 1, z = -288})
  check("Join: Rejoiner von der Lobby kommt zum Level-Spawn (#39)",
    vector.distance(p2:get_pos(), spawn) < 0.01,
    minetest.pos_to_string(p2:get_pos()))
  local p3 = join_player("rejoiner_level", {x = 50, y = 1, z = 50})
  check("Join: Rejoiner im Level bleibt an seiner Position (#39)",
    vector.distance(p3:get_pos(), vector.new(50, 1, 50)) < 0.01,
    minetest.pos_to_string(p3:get_pos()))
  local p4 = join_player("rejoiner_void", {x = 50, y = -50, z = 50})
  check("Join: Rejoiner im Voids kommt zum Level-Spawn (#39)",
    vector.distance(p4:get_pos(), spawn) < 0.01,
    minetest.pos_to_string(p4:get_pos()))

  -- #39b: Fall-Netz greift auch waehrend des laufenden Levels.
  local p5 = make_player("faellt_im_level", {x = 60, y = -30, z = 60})
  players_list = { p5 }
  players_by_name["faellt_im_level"] = p5
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Fall-Netz: Sturz im laufenden Level endet am Level-Spawn (#39)",
    vector.distance(p5:get_pos(), spawn) < 0.01,
    minetest.pos_to_string(p5:get_pos()))

  -- Aufraeumen / Zustand restaurieren.
  players_list = saved_players
  for _, n in ipairs({ "dose_test", "rejoiner_lobby", "rejoiner_level",
      "rejoiner_void", "faellt_im_level" }) do
    players_by_name[n] = nil
  end
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.spawn_pos = saved_spawn
  agitator.level.time_locked = saved_locked
  agitator.level.time_left = saved_time_left
  agitator.level.symbols = saved_symbols
end

do
  -- Issue #44: Offline-Spieler mit abgelaufener Absitzzeit duerfen
  -- nicht als Ghost in der captured-Tabelle haengen bleiben.
  local saved_running = agitator.level.running
  local saved_players = players_list
  agitator.level.running = false  -- Timer-Globalstep soll nicht arbeiten

  local ghost = make_player("ghostgefangener", {x = 70, y = 1, z = 70})
  ghost:set_hp(20)
  players_list = { ghost }
  players_by_name["ghostgefangener"] = ghost
  TagAgitator.captured.start(ghost)
  local st = TagAgitator.captured.debug_state("ghostgefangener")
  check("Ghost: Setup - Spieler gefangen (#44)",
    st ~= nil and TagAgitator.captured.is_captured("ghostgefangener") == true,
    tostring(st))

  -- Absitzzeit ablaufen lassen und Spieler "disconnecten".
  st.until_ts = os.time() - 1
  players_by_name["ghostgefangener"] = nil
  players_list = {}
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Ghost: abgelaufener Offline-Eintrag wird entfernt (#44)",
    TagAgitator.captured.is_captured("ghostgefangener") == false,
    tostring(TagAgitator.captured.is_captured("ghostgefangener")))

  -- Rejoin: force_release verhindert das Wieder-Einsperren und leert
  -- das (noch gesetzte) Spieler-Meta.
  local returning = make_player("ghostgefangener", {x = 70, y = 1, z = 70})
  returning:set_hp(20)
  returning:get_meta():set_string("tag_agitator_captured",
    tostring(os.time() - 1))
  players_by_name["ghostgefangener"] = returning
  players_list = { returning }
  TagAgitator.captured.reapply(returning)
  check("Ghost: Rejoin nach Ghost-Abbau ist frei (#44)",
    TagAgitator.captured.is_captured("ghostgefangener") == false
      and returning:get_meta():get_string("tag_agitator_captured") == "",
    "captured=" .. tostring(TagAgitator.captured.is_captured("ghostgefangener"))
      .. " meta=" .. returning:get_meta():get_string("tag_agitator_captured"))

  -- Gegengewicht: noch laufende Absitzzeit bleibt offline bestehen
  -- (Eintrag darf nicht voreilig entfernt werden).
  local waiting = make_player("wartender", {x = 80, y = 1, z = 80})
  waiting:set_hp(20)
  players_list = { waiting }
  players_by_name["wartender"] = waiting
  TagAgitator.captured.start(waiting)
  local wst = TagAgitator.captured.debug_state("wartender")
  if wst then wst.until_ts = os.time() + 1000 end
  players_by_name["wartender"] = nil
  players_list = {}
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Ghost: laufende Absitzzeit bleibt offline bestehen (#44)",
    TagAgitator.captured.is_captured("wartender") == true,
    tostring(TagAgitator.captured.is_captured("wartender")))
  -- Aufraeumen: wartenden Spieler wieder online holen und regulär
  -- ueber den Online-Pfad freilassen.
  players_by_name["wartender"] = waiting
  players_list = { waiting }
  local wst2 = TagAgitator.captured.debug_state("wartender")
  if wst2 then wst2.until_ts = os.time() - 1 end
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Ghost: Aufraeumen ueber Online-Pfad (#44)",
    TagAgitator.captured.is_captured("wartender") == false,
    tostring(TagAgitator.captured.is_captured("wartender")))

  players_list = saved_players
  players_by_name["ghostgefangener"] = nil
  players_by_name["wartender"] = nil
  agitator.level.running = saved_running
end

do
  -- Issue #47: rng_for muss das exakte LCG liefern (keine Double-
  -- Rundung ueber 2^53). Referenzwerte mit Python-Big-Ints berechnet
  -- (wahre Integer-Arithmetik, Konstanten a=1103515245, c=12345,
  -- m=2^31-1); der alte Code weicht ab dem zweiten Wert ab.
  local rng_for = agitator_mapgen.rng_for
  local has_rng = type(rng_for) == "function"
  check("RNG: rng_for existiert (fuer Tests exportiert) (#47)",
    has_rng, type(rng_for))
  if has_rng then
    local function seq(li, a, b, n, count)
      local r = rng_for(li, a, b)
      local out = {}
      for i = 1, count do out[i] = r(n) end
      return table.concat(out, ",")
    end
    check("RNG: exakte LCG-Folge (1,0,0) (#47)",
      seq(1, 0, 0, 100, 5) == "82,22,1,49,20", seq(1, 0, 0, 100, 5))
    check("RNG: exakte LCG-Folge (2,5,7) (#47)",
      seq(2, 5, 7, 100, 5) == "59,43,80,0,87", seq(2, 5, 7, 100, 5))
    check("RNG: exakte LCG-Folge (3,123,7) (#47)",
      seq(3, 123, 7, 100, 5) == "89,70,27,15,45", seq(3, 123, 7, 100, 5))
    local r = rng_for(1, 0, 0)
    local f1, f2, f3 = r(), r(), r()
    check("RNG: Float-Rueckgaben exakt (#47)",
      math.abs(f1 - 0.526539693832) < 1e-9
        and math.abs(f2 - 0.240938422382) < 1e-9
        and math.abs(f3 - 0.205139443839) < 1e-9,
      string.format("%.12f/%.12f/%.12f", f1, f2, f3))
    local ra, rb = rng_for(2, 5, 7), rng_for(2, 5, 7)
    local same = true
    for _ = 1, 20 do
      if ra(1000) ~= rb(1000) then same = false end
    end
    check("RNG: deterministisch pro Seed (#47)", same, tostring(same))
  end
end

do
  local name = "sound_settings"
  local p = make_player(name, {x=0, y=1, z=0})
  players_list[#players_list+1] = p
  players_by_name[name] = p
  local pt = {type="node", under=vector.new(16, 1, 12),
    above=vector.new(16, 1, 13)}
  local function start_spray()
    TagAgitator.graffiti.cooldowns[name] = nil
    TagAgitator.graffiti.on_use_spray(nil, p, pt, "LMB")
  end
  TagAgitator.config.spray_shake_sound = "spray_hiss"
  local before = #played_sounds
  start_spray()
  local custom_played = #played_sounds > before
    and played_sounds[#played_sounds].name == "spray_hiss"
  TagAgitator.graffiti.cancel_spray(p)
  TagAgitator.config.spray_shake_sound = "definitiv_nicht_vorhanden"
  before = #played_sounds
  start_spray()
  local missing_silent = #played_sounds == before
  TagAgitator.graffiti.cancel_spray(p)
  TagAgitator.config.spray_shake_sound = "shake_can"
  TagAgitator.graffiti.cooldowns[name] = nil
  check("Sounds: vorhandenener Custom-Spray-Sound wird abgespielt", custom_played)
  check("Sounds: fehlender Custom-Spray-Sound bleibt stumm", missing_silent)
end

do
  agitator.level.running = false
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.place_graffiti(vector.new(6200, 1, 0), vector.new(0,0,1), nil)
  TagAgitator.graffiti.place_graffiti(vector.new(6201, 1, 0), vector.new(0,0,1), nil)
  local removed = TagAgitator.graffiti.clear_all()
  check("Graffiti: clear_all liefert die Anzahl entfernter Symbole", removed == 2,
    tostring(removed))
end

do
  agitator_mapgen.LEVELS[99] = {
    time_limit = 60, required_symbols = 1, cops = 0, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    map = {w=7, h=7, rows={
      "#######", "#HHHHH#", "#HHHHH#", "#HHHHH#",
      "#HHHHH#", "#HHHHH#", "#######"}, meta={}},
  }
  agitator.start_level(99)
  local seed = (99 * 1000003 + 98 * 40503 + 7 * 65599 + 12345) % 2147483647
  seed = (seed * 1103515245 + 12345) % 2147483647
  local height = (2 + seed % 3) * 4
  local origin = agitator_mapgen.level_origin(99)
  local roof = minetest.get_content_id("agitator_nodes:roof")
  local outer = node_at(origin.x + 1, height + 1, origin.z + 1) == roof
  local inner = node_at(origin.x + 2, height + 2, origin.z + 2) == roof
  local center = node_at(origin.x + 3, height + 2, origin.z + 3) == roof
  check("Mapgen: zweiter Dachring liegt innen und nicht in der Mitte",
    outer and inner and not center,
    tostring(outer) .. "/" .. tostring(inner) .. "/" .. tostring(center))
  agitator_mapgen.LEVELS[99] = nil
  agitator.current_level = nil
  agitator.level.running = false
end

do
  agitator_mapgen.LEVELS[99] = {
    time_limit = 60, required_symbols = 1, cops = 1, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    map = {w=5, h=5, rows={".....", ".....", ".....", ".....", "....."}, meta={}},
  }
  local ok, started = pcall(agitator.start_level, 99)
  local cops = 0
  for _, obj in ipairs(objects_list) do
    local ent = obj:get_luaentity()
    local pos = obj:get_pos()
    if not obj.removed and ent and ent.name == "tag_agitator:police"
        and pos and pos.x >= 29400 and pos.x < 29405 then
      cops = cops + 1
    end
  end
  check("Levelstart: fehlende Polizei-Spawns sind crash-frei",
    ok and started == true and agitator.level.running and cops == 0,
    tostring(started) .. "/cops=" .. tostring(cops))
  agitator_mapgen.LEVELS[99] = nil
  agitator.current_level = nil
  agitator.level.running = false
end

do
  local p = make_player("level_cleanup", {x=0, y=1, z=0})
  players_list[#players_list+1] = p
  players_by_name["level_cleanup"] = p
  local function level_entity_count()
    local count = 0
    for _, obj in ipairs(objects_list) do
      local ent = obj:get_luaentity()
      local pos = obj:get_pos()
      if not obj.removed and ent and pos
          and (ent.name == "tag_agitator:police"
            or ent.name == "agitator_npcs:passant"
            or ent.name == "tag_agitator:painter")
          and pos.x >= 0 and pos.x < 128 and pos.z >= 0 and pos.z < 128 then
        count = count + 1
      end
    end
    return count
  end
  local function in_lobby()
    return vector.distance(p:get_pos(), agitator_mapgen.lobby_spawn()) < 0.01
  end

  agitator.start_level(1)
  local before = level_entity_count()
  TagAgitator.police.arrest_player(p)
  agitator.lose_level("Test")
  check("Levelende: Niederlage räumt auf und kehrt in Lobby zurück",
    before > 0 and level_entity_count() == 0 and in_lobby()
      and not TagAgitator.captured.is_captured("level_cleanup")
      and p:get_hp() == 20,
    tostring(before) .. "/" .. tostring(level_entity_count()))

  agitator.start_level(1)
  before = level_entity_count()
  agitator.win_level()
  check("Levelende: normaler Sieg räumt auf und kehrt in Lobby zurück",
    before > 0 and level_entity_count() == 0 and in_lobby()
      and not agitator.level.running,
    tostring(before) .. "/" .. tostring(level_entity_count()))
  agitator.level.start_seq = agitator.level.start_seq + 1
  agitator.level.running = false
end

local function review_alarm_text(p)
  for k, v in pairs(p) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      return v.text
    end
  end
  return nil
end

do
  local p = make_player("alarm_suspicious", {x=6600, y=1, z=8})
  players_list[#players_list+1] = p
  players_by_name["alarm_suspicious"] = p
  local c1o = minetest.add_entity(vector.new(6600, 1, 0), "tag_agitator:police")
  local c2o = minetest.add_entity(vector.new(6600, 1, 4), "tag_agitator:police")
  local c1, c2 = c1o:get_luaentity(), c2o:get_luaentity()
  c1.waypoints, c2.waypoints = nil, nil
  c1.state, c2.state = "PATROL", "PATROL"
  c1.object:set_yaw(0)
  c2.object:set_yaw(0)
  police_def.on_step(c1, 0.2)
  police_def.on_step(c2, 0.2)
  police_def.on_step(c1, 1.0)
  police_def.on_step(c1, 1.0)
  p:set_pos(vector.new(6600, 1, 120))
  police_def.on_step(c2, 1.0)
  police_def.on_step(c2, 1.0)
  local alarm = review_alarm_text(p)
  check("Alarm: SUSPICIOUS-Ende ueberschreibt fremdes ROT nicht",
    c1.state == "CHASE" and c2.state == "PATROL"
      and alarm ~= nil and alarm:find("Verfolgung", 1, true) ~= nil,
    tostring(c1.state) .. "/" .. tostring(c2.state) .. "/" .. tostring(alarm))
  c1o:remove()
  c2o:remove()
end

do
  local p = make_player("alarm_acquired", {x=6700, y=1, z=8})
  players_list[#players_list+1] = p
  players_by_name["alarm_acquired"] = p
  local obj = minetest.add_entity(vector.new(6700, 1, 0), "tag_agitator:police")
  local cop = obj:get_luaentity()
  cop.waypoints = nil
  cop.state = "CHASE"
  cop.target = nil
  cop.last_known = p:get_pos()
  cop.lost_timer = -10
  cop.call_cd = 15
  cop.object:set_yaw(0)
  police_def.on_step(cop, 0.2)
  local alarm = review_alarm_text(p)
  check("Alarm: im CHASE erworbenes Ziel wird registriert",
    cop.chase_name == "alarm_acquired" and alarm ~= nil
      and alarm:find("Verfolgung", 1, true) ~= nil,
    tostring(cop.chase_name) .. "/" .. tostring(alarm))
  p:set_pos(vector.new(6700, 1, 120))
  cop.lost_timer = 6
  police_def.on_step(cop, 0.2)
  alarm = review_alarm_text(p)
  check("Alarm: registrierter Verfolger wird beim Aufgeben abgezogen",
    cop.state == "PATROL" and cop.chase_name == nil and alarm ~= nil
      and alarm:find("Sicher", 1, true) ~= nil,
    tostring(cop.state) .. "/" .. tostring(cop.chase_name) .. "/" .. tostring(alarm))
  obj:remove()
end

do
  local name = "spray_lifecycle"
  local p = make_player(name, {x=0, y=1, z=0})
  players_list[#players_list+1] = p
  players_by_name[name] = p
  local pt = {type="node", under=vector.new(16, 1, 12),
    above=vector.new(16, 1, 13)}
  local key = minetest.pos_to_string(pt.under)
  agitator.start_level(1)
  TagAgitator.graffiti.cooldowns[name] = nil
  p:set_controls({LMB=true})
  TagAgitator.graffiti.on_use_spray(nil, p, pt, "LMB")
  local job = TagAgitator.graffiti.active[name]
  TagAgitator.police.arrest_player(p)
  check("Spruehen: Verhaftung bricht laufenden Job ab",
    job ~= nil and job.finished and TagAgitator.graffiti.active[name] == nil
      and TagAgitator.graffiti.storage[key] == nil)
  TagAgitator.captured.release_all()
  agitator.start_level(1)
  TagAgitator.graffiti.cooldowns[name] = nil
  TagAgitator.graffiti.on_use_spray(nil, p, pt, "LMB")
  job = TagAgitator.graffiti.active[name]
  agitator.start_level(1)
  check("Spruehen: Levelrestart bricht laufenden Job ab",
    job ~= nil and job.finished and TagAgitator.graffiti.active[name] == nil
      and TagAgitator.graffiti.storage[key] == nil)
  p:set_controls({})
  agitator.level.running = false
  TagAgitator.graffiti.clear_all()
end



-- Tageszeit (Issue #29): Zeit steht still, Grundstellung 0.5 (Mittag),
-- Lobby-Rueckkehr stellt 0.5 wieder her, laufendes Level bleibt unberuehrt.
do
local function last_timeofday()
  return timeofday_log[#timeofday_log]
end
check("Tageszeit: Mod-Start stellt Mittag",
  #timeofday_log >= 1 and last_timeofday() == 0.5,
  tostring(#timeofday_log) .. "/" .. tostring(last_timeofday()))
local log_len = #timeofday_log
local tp = make_player("time_joiner", {x=2800, y=1, z=8})
players_list[#players_list+1] = tp
players_by_name["time_joiner"] = tp
server_privs["time_joiner"] = false
tp:get_meta():set_string("agitator_gender", "m")
-- laeuft ein Level, darf die Zeit nicht angefasst werden
-- (Zeit ist an das Level gebunden)
agitator.level.running = true
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Join im laufenden Level laesst Zeit unberuehrt",
  #timeofday_log == log_len, tostring(#timeofday_log) .. "/" .. tostring(log_len))
-- Niederlage -> Lobby-Rueckkehr stellt Mittag
agitator.level.running = true
timeofday_log = {}
agitator.lose_level("test")
check("Tageszeit: Niederlage (Lobby) stellt Mittag",
  last_timeofday() == 0.5, tostring(last_timeofday()))
agitator.level.running = false
-- Join in der Lobby (Bindung geloest): Grundstellung wird gesichert
log_len = #timeofday_log
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Join in der Lobby stellt Mittag",
  #timeofday_log > log_len and last_timeofday() == 0.5,
  tostring(#timeofday_log) .. "/" .. tostring(last_timeofday()))

-- ! tageszeit: Meta wird geparst (Default 0.5, geclamped 0..1),
-- Levelstart setzt die Level-Zeit, finaler Sieg laesst sie stehen.
check("Tageszeit: Level-Meta geparst",
  agitator_mapgen.LEVELS[2].tageszeit == 0.5,
  tostring(agitator_mapgen.LEVELS[2].tageszeit))
check("Tageszeit: Level 4 ist Nacht (0.95)",
  agitator_mapgen.LEVELS[4].tageszeit == 0.95,
  tostring(agitator_mapgen.LEVELS[4].tageszeit))
local log_len2 = #timeofday_log
agitator.level.running = false
agitator.start_level(1)
check("Tageszeit: Levelstart setzt Level-Zeit",
  #timeofday_log > log_len2 and timeofday_log[#timeofday_log]
    == agitator_mapgen.LEVELS[1].tageszeit,
  tostring(timeofday_log[#timeofday_log]))
-- finaler Sieg: Zeit des Levels bleibt (kein Lobby-Reset)
timeofday_log = {}
agitator.current_level = #agitator_mapgen.LEVELS
agitator.level.running = true
agitator.level.symbols = agitator_mapgen.LEVELS[#agitator_mapgen.LEVELS].required_symbols
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("Tageszeit: finaler Sieg laesst Level-Zeit stehen",
  agitator.level.running == false and #timeofday_log == 0,
  tostring(#timeofday_log))

-- Rejoin nach dem finalen Sieg (P1, Review PR #30): Zeit bleibt an das
-- Level gebunden, der Join-Handler darf sie nicht auf Mittag ziehen.
local rejoin_len = #timeofday_log
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Rejoin nach finalem Sieg laesst Zeit stehen",
  #timeofday_log == rejoin_len,
  tostring(#timeofday_log) .. "/" .. tostring(rejoin_len))

-- Join waehrend des asynchronen Levelbaus (P1, Review PR #30):
-- emerge_area haelt den Callback zurueck (running=false, Zeit aber
-- an das Level gebunden) - ein Join darf die Nachtzeit nicht ziehen.
local orig_emerge = minetest.emerge_area
local held_cb
minetest.emerge_area = function(p1, p2, cb) held_cb = cb end
agitator.level.running = false
agitator.start_level(4)
check("Bau-Fenster: running false, Zeit gebunden",
  agitator.level.running == false and agitator.level.time_locked == true,
  tostring(agitator.level.time_locked))
local build_len = #timeofday_log
pending = {}
for _, cb in ipairs(registered_on_join) do cb(tp) end
for _, f in ipairs(pending) do f.f() end
check("Tageszeit: Join im Levelbau ueberschreibt Zeit nicht",
  #timeofday_log == build_len,
  tostring(#timeofday_log) .. "/" .. tostring(build_len))
-- Bau abschliessen (ein Callback mit calls_remaining == 0)
minetest.emerge_area = orig_emerge
held_cb(nil, nil, 0)
check("Bau-Fenster: Level laeuft nach Bauabschluss",
  agitator.level.running == true, tostring(agitator.level.running))
agitator.level.running = false

agitator.start_level(2)
for _, f in ipairs(pending) do f.f() end
end

-- Spieler-Animation fuer Beobachter (Issue #32): der Globalstep in
-- agitator_core schaltet anhand der Geschwindigkeit zwischen stehen
-- (0..24) und laufen (24..72) um; reset_player_anim setzt nach
-- Properties-Wechsel (Tarnung, Geschlecht) wieder Stand.
do
  local ap = make_player("anim_watch", {x=675, y=1, z=76})
  local saved_players = players_list
  players_list = {ap}
  agitator.level.running = false
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Spieler-Anim: Stand ohne Bewegung",
    ap.anim and ap.anim.frames
      and ap.anim.frames.x == 0 and ap.anim.frames.y == 24,
    tostring(ap.anim and ap.anim.frames
      and (ap.anim.frames.x .. "," .. ap.anim.frames.y)))
  ap.vel = {x=2, y=0, z=0}
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Spieler-Anim: Laufen bei Bewegung",
    ap.anim and ap.anim.frames
      and ap.anim.frames.x == 24 and ap.anim.frames.y == 72,
    tostring(ap.anim and ap.anim.frames
      and (ap.anim.frames.x .. "," .. ap.anim.frames.y)))
  agitator.reset_player_anim(ap)
  check("Spieler-Anim: reset setzt Stand",
    ap.anim and ap.anim.frames and ap.anim.frames.x == 0,
    tostring(ap.anim and ap.anim.frames and ap.anim.frames.x))
  ap.vel = {x=0, y=0, z=0}
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Spieler-Anim: Stoppen kehrt zu Stand zurueck",
    ap.anim and ap.anim.frames
      and ap.anim.frames.x == 0 and ap.anim.frames.y == 24,
    tostring(ap.anim and ap.anim.frames
      and (ap.anim.frames.x .. "," .. ap.anim.frames.y)))
  players_list = saved_players
end

do
  -- Issue #40: Zwei start_level-Aufrufe im Bau-Fenster - der ueberholte
  -- Bau darf weder Voxel schreiben noch on_done ausfuehren (keine
  -- doppelten Entities/Teleports, kein Entities-Zweier-Level-Mischmasch).
  -- emerge_area haelt beide Callbacks zurueck; abgearbeitet wird in
  -- umgekehrter Reihenfolge (neuerer Bau zuerst), wie es auch auf einem
  -- echten Server vorkommen kann.
  local orig_emerge = minetest.emerge_area
  local held = {}
  minetest.emerge_area = function(p1, p2, cb) held[#held + 1] = cb end
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_spawn = agitator.level.spawn_pos
  local saved_time_left = agitator.level.time_left
  local saved_symbols = agitator.level.symbols
  local saved_locked = agitator.level.time_locked
  local saved_players = players_list

  -- Deterministischer Ausgangszustand: keine Polizei/Passanten mehr da.
  for _, o in ipairs(objects_list) do
    local e = o:get_luaentity()
    if e and (e.name == "tag_agitator:police"
        or e.name == "agitator_npcs:passant") then
      pcall(function() o:remove() end)
    end
  end

  local runner = make_player("race_runner", {x = 0, y = 1, z = 0})
  runner:set_hp(20)
  players_list = { runner }
  players_by_name["race_runner"] = runner

  agitator.level.running = false
  local ok1 = agitator.start_level(1)
  local ok2 = agitator.start_level(2)
  check("Race: beide Starts im Bau-Fenster angenommen (#40)",
    ok1 == true and ok2 == true, tostring(ok1) .. "/" .. tostring(ok2))
  check("Race: waehrend des Baus laeuft kein Level (#40)",
    agitator.level.running == false, tostring(agitator.level.running))
  check("Race: zwei Bau-Callbacks gehalten (#40)",
    #held == 2, tostring(#held))

  local function count_cops_in(x0, x1)
    local n = 0
    for _, o in ipairs(objects_list) do
      local e = o:get_luaentity()
      -- der Stub remove() setzt nur das removed-Flag, get_pos() liefert
      -- weiterhin die Position - deshalb explizit filtern
      if e and e.name == "tag_agitator:police" and not o.removed then
        local p = o:get_pos()
        if p and p.x >= x0 and p.x < x1 then
          n = n + 1
        end
      end
    end
    return n
  end

  -- Erst der neuere Bau (Level 2), dann der ueberholte (Level 1).
  held[2](nil, nil, 0)
  held[1](nil, nil, 0)
  minetest.emerge_area = orig_emerge

  check("Race: nur das neueste Level laeuft (#40)",
    agitator.level.running == true and agitator.current_level == 2,
    tostring(agitator.level.running) .. "/" .. tostring(agitator.current_level))
  check("Race: Spawn zeigt auf das neueste Level (#40)",
    agitator.level.spawn_pos and agitator.level.spawn_pos.x >= 300,
    agitator.level.spawn_pos and minetest.pos_to_string(agitator.level.spawn_pos)
      or "nil")
  check("Race: Spieler am Spawn des neuesten Levels (#40)",
    runner:get_pos().x >= 300, minetest.pos_to_string(runner:get_pos()))
  check("Race: Cops nur im neuesten Level (#40)",
    count_cops_in(200, 500) == agitator_mapgen.LEVELS[2].cops
      and count_cops_in(-100, 200) == 0,
    string.format("L2=%d (erwartet %d) L1=%d (erwartet 0)",
      count_cops_in(200, 500), agitator_mapgen.LEVELS[2].cops,
      count_cops_in(-100, 200)))

  -- Aufraeumen / Zustand restaurieren.
  players_list = saved_players
  players_by_name["race_runner"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.spawn_pos = saved_spawn
  agitator.level.time_left = saved_time_left
  agitator.level.symbols = saved_symbols
  agitator.level.time_locked = saved_locked
end

do
  -- Issue #49, Punkte 1/2/7: eigene Polizei-Registry statt
  -- minetest.object_refs, in_level_area mit Kartenmasse, Minimap
  -- ausserhalb der KartenBounds ausblenden (Lobby nach Sieg/
  -- Niederlage) statt den alten Grundriss weiterzuzeigen.
  local saved_active = TagAgitator.police.active
  TagAgitator.police.active = {}
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  pending = {}
  agitator.level.running = false
  agitator.current_level = nil

  local reg_player = make_player("reg_map", {x=12, y=1, z=12})
  players_list = {reg_player}
  players_by_name["reg_map"] = reg_player
  for _, f in ipairs(registered_on_join) do f(reg_player) end
  local reg_hud = nil
  for i = 1, reg_player.hud_n or 0 do
    local d = reg_player["hud"..i]
    if d.type == "image" and d.name == "agitator_minimap" then reg_hud = d end
  end
  check("Registry-Test: Karten-HUD angelegt (#49)", reg_hud ~= nil)

  local function count_tex(s, needle)
    local n, from = 0, 1
    while true do
      local i = s:find(needle, from, true)
      if not i then return n end
      n = n + 1
      from = i + #needle
    end
  end

  -- Punkt 1: Spawn traegt in die Registry ein, on_deactivate aus.
  local cop = minetest.add_entity({x=20, y=1, z=12}, "tag_agitator:police")
  check("Polizei-Registry: Spawn traegt ein (#49)",
    TagAgitator.police.active[cop] == true)
  agitator.current_level = 1
  local reg_tex = agitator.minimap_texture(reg_player)
  check("Minimap: Polizist aus Registry sichtbar (#49)",
    reg_tex ~= nil and count_tex(reg_tex,
      "agitator_core_minimap_dot_police.png") == 1)
  local cop_ent = cop:get_luaentity()
  local police_def = registered_entities["tag_agitator:police"]
  check("Polizei-Registry: on_deactivate vorhanden (#49)",
    police_def.on_deactivate ~= nil)
  if police_def.on_deactivate then
    police_def.on_deactivate(cop_ent)
  end
  check("Polizei-Registry: on_deactivate traegt aus (#49)",
    TagAgitator.police.active[cop] == nil)
  local reg_tex2 = agitator.minimap_texture(reg_player)
  check("Minimap: ausgetragener Polizist nicht mehr sichtbar (#49)",
    reg_tex2 ~= nil and count_tex(reg_tex2,
      "agitator_core_minimap_dot_police.png") == 0)

  -- Punkt 7: ausserhalb der KartenBounds keine Textur, Globalstep
  -- leert das HUD; current_level bleibt bewusst gesetzt.
  reg_player:set_pos(agitator_mapgen.lobby_spawn())
  local lobby_tex = agitator.minimap_texture(reg_player)
  check("Minimap: auf der Lobby keine Textur (#49)",
    lobby_tex == nil and agitator.current_level == 1,
    tostring(lobby_tex) .. "/level=" .. tostring(agitator.current_level))
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Minimap: Globalstep leert HUD auf der Lobby (#49)",
    reg_hud.text == "", tostring(reg_hud.text))
  reg_player:set_pos({x=12, y=1, z=12})
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Minimap: zurueck im Level wieder Textur (#49)",
    reg_hud.text ~= nil and reg_hud.text:sub(1, 9) == "[combine:",
    tostring(reg_hud.text and reg_hud.text:sub(1, 20)))

  -- Punkt 2: in_level_area nutzt die Kartenmasse (w/h) statt der
  -- LEVEL_SIZE-Konstante 128. Die Dimensions-Checks laufen hinter
  -- einem Export-Guard (Muster wie bei rng_for/parse_level_file).
  check("in_level_area: fuer Tests exportiert (#49)",
    agitator.in_level_area ~= nil)
  if agitator.in_level_area then
    local lo = agitator_mapgen.level_origin(1)
    check("in_level_area: 128er-Karte wie bisher (#49)",
      agitator.in_level_area(vector.new(lo.x + 127, 1, lo.z + 127)) == true
      and agitator.in_level_area(vector.new(lo.x + 128, 1, lo.z)) == false
      and agitator.in_level_area(vector.new(lo.x, 1, lo.z + 128)) == false)
    local saved_w = agitator_mapgen.LEVELS[1].map.w
    local saved_h = agitator_mapgen.LEVELS[1].map.h
    agitator_mapgen.LEVELS[1].map.w = 100
    agitator_mapgen.LEVELS[1].map.h = 90
    check("in_level_area: Kartenbreite statt Konstante (#49)",
      agitator.in_level_area(vector.new(lo.x + 110, 1, lo.z + 50)) == false
      and agitator.in_level_area(vector.new(lo.x + 99, 1, lo.z + 50)) == true)
    check("in_level_area: Kartenhoehe statt Konstante (#49)",
      agitator.in_level_area(vector.new(lo.x + 50, 1, lo.z + 100)) == false
      and agitator.in_level_area(vector.new(lo.x + 50, 1, lo.z + 89)) == true)
    agitator_mapgen.LEVELS[1].map.w = saved_w
    agitator_mapgen.LEVELS[1].map.h = saved_h
    agitator.current_level = nil
    check("in_level_area: ohne Level false (#49)",
      agitator.in_level_area(vector.new(lo.x + 10, 1, lo.z + 10)) == false)
  end

  -- Aufraeumen / Zustand restaurieren.
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["reg_map"] = nil
  TagAgitator.police.active = saved_active
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  pending = {}
end

do
  -- Issue #38: Text-HUD-Elemente werden bei Aenderung neu angelegt
  -- (Helper TagAgitator.hud.set_text) statt per hud_change("text") -
  -- an allen drei Stellen: Level-Zeile, Gefangen-Countdown,
  -- Sprueh-Fortschritt. Der Stub bildet hud_change ab, deshalb pruefen
  -- die Checks das Neu-Anlegen ueber wechselnde Element-IDs und die
  -- Element-Anzahl (alt entfernt, nur eines vorhanden).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_time_left = agitator.level.time_left
  local saved_symbols = agitator.level.symbols
  pending = {}
  agitator.level.running = false
  agitator.current_level = nil

  local hp = make_player("hud_text", {x=12, y=1, z=12})
  players_list = {hp}
  players_by_name["hud_text"] = hp
  for _, f in ipairs(registered_on_join) do f(hp) end

  local function find_hud(p, name)
    for k, v in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(v) == "table" and v.name == name then
        return k, v
      end
    end
    return nil, nil
  end
  local function count_hud(p, name)
    local n = 0
    for k, v in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(v) == "table" and v.name == name then
        n = n + 1
      end
    end
    return n
  end

  check("HUD-Text: Helper set_text exportiert (#38)",
    TagAgitator.hud.set_text ~= nil)

  -- Level-Zeile (agitator_core): Anstoss ueber den Join-Handler, der
  -- bei laufendem Level update_hud aufruft.
  agitator.current_level = 1
  agitator.level.running = true
  agitator.level.time_left = 100
  agitator.level.symbols = 0
  pending = {}
  for _, f in ipairs(registered_on_join) do f(hp) end
  local lk1, lv1 = find_hud(hp, "agitator_level")
  local tk1, tv1 = find_hud(hp, "agitator_hud_time")
  local sk1, sv1 = find_hud(hp, "agitator_hud_symbols")
  check("HUD-Text: Info-Zeile angelegt (#38, Issue #86)",
    lk1 ~= nil and lv1.text:find("Level 1", 1, true) ~= nil
    and tk1 ~= nil and tv1.text == "1:40"
    and sk1 ~= nil
    and sv1.text == "0/" .. agitator_mapgen.LEVELS[1].required_symbols,
    tostring(lv1 and lv1.text) .. "|" .. tostring(tv1 and tv1.text)
      .. "|" .. tostring(sv1 and sv1.text))
  for _, f in ipairs(registered_on_join) do f(hp) end
  local lk2 = find_hud(hp, "agitator_level")
  local tk2 = find_hud(hp, "agitator_hud_time")
  check("HUD-Text: Info-Zeile bei gleichem Text unveraendert (#38)",
    lk2 == lk1 and tk2 == tk1 and count_hud(hp, "agitator_level") == 1
      and count_hud(hp, "agitator_hud_time") == 1,
    tostring(lk1) .. "/" .. tostring(lk2))
  agitator.level.time_left = 61
  for _, f in ipairs(registered_on_join) do f(hp) end
  local lk3 = find_hud(hp, "agitator_level")
  local tk3, tv3 = find_hud(hp, "agitator_hud_time")
  check("HUD-Text: Zeit neu angelegt, Level bleibt (#38, Issue #86)",
    lk3 == lk1 and tk3 ~= nil and tk3 ~= tk1
      and count_hud(hp, "agitator_hud_time") == 1
      and tv3.text == "1:01",
    tostring(lk1) .. "/" .. tostring(lk3) .. " " .. tostring(tv3 and tv3.text))

  -- Review PR #93 P2: Dose-/Uhr-Icon muessen mit den intended
  -- Definitionen angelegt werden.
  do
    local dk, dv = find_hud(hp, "agitator_hud_dose_icon")
    local uk, uv = find_hud(hp, "agitator_hud_uhr_icon")
    check("HUD-Info: Dose-/Uhr-Icon angelegt (Review PR #93)", dk ~= nil
      and dv.text == "agitator_hud_dose.png"
      and dv.position.x == 0 and dv.position.y == 1 and dv.alignment.y == -1
      and uk ~= nil and uv.text == "agitator_hud_uhr.png"
      and uv.position.x == 0 and uv.position.y == 1 and uv.alignment.y == -1,
      string.format("dose=%s uhr=%s", tostring(dv and dv.text),
        tostring(uv and uv.text)))
  end

  -- Review PR #93 P2: clear_hud muss alle fuenf Info-Elemente
  -- entfernen (Icons und Texte).
  do
    local cp = make_player("clear8", {x=71, y=1, z=71})
    players_by_name["clear8"] = cp
    agitator.core_hud.ensure_info_hud(cp)
    local names = { "agitator_hud_dose_icon", "agitator_hud_uhr_icon",
      "agitator_hud_symbols", "agitator_hud_time", "agitator_level" }
    local function count_names()
      local n = 0
      for _, nm in ipairs(names) do
        if find_hud(cp, nm) ~= nil then n = n + 1 end
      end
      return n
    end
    local before = count_names()
    agitator.core_hud.clear_hud(cp)
    local after = count_names()
    check("HUD-Info: clear_hud entfernt alle fuenf Elemente (Review PR #93)",
      before == 5 and after == 0,
      string.format("before=%d after=%d", before, after))
    players_by_name["clear8"] = nil
  end

  -- Gefangen-Countdown (show_captured).
  TagAgitator.hud.show_captured(hp, 0.5, "Gefangen 2:41")
  local ck1, cv1 = find_hud(hp, "tag_agitator_captured_label")
  check("HUD-Text: Gefangen-Label angelegt (#38)",
    ck1 ~= nil and cv1.text == "Gefangen 2:41", tostring(cv1 and cv1.text))
  TagAgitator.hud.show_captured(hp, 0.4, "Gefangen 2:40")
  local ck2, cv2 = find_hud(hp, "tag_agitator_captured_label")
  check("HUD-Text: Gefangen-Label bei Aenderung neu angelegt (#38)",
    ck2 ~= nil and ck2 ~= ck1 and cv2.text == "Gefangen 2:40"
    and count_hud(hp, "tag_agitator_captured_label") == 1,
    tostring(ck1) .. "/" .. tostring(ck2))
  TagAgitator.hud.show_captured(hp, 0.3, "Gefangen 2:40")
  local ck3 = find_hud(hp, "tag_agitator_captured_label")
  check("HUD-Text: Gefangen-Label bei gleichem Text unveraendert (#38)",
    ck3 == ck2, tostring(ck2) .. "/" .. tostring(ck3))
  -- Nach hide/Show mit demselben Text muss das Element wieder da sein
  -- (Tracking-Reset in hide_captured, sonst legt der Helper nichts an).
  TagAgitator.hud.hide_captured(hp)
  TagAgitator.hud.show_captured(hp, 0.2, "Gefangen 2:40")
  local ck4, cv4 = find_hud(hp, "tag_agitator_captured_label")
  check("HUD-Text: Label nach hide/Show trotz gleichem Text da (#38)",
    ck4 ~= nil and cv4.text == "Gefangen 2:40", tostring(cv4 and cv4.text))
  TagAgitator.hud.hide_captured(hp)
  check("HUD-Text: hide_captured entfernt das Label (#38)",
    count_hud(hp, "tag_agitator_captured_label") == 0)

  -- Sprueh-Fortschritt (show_progress, Label-Updates laufen ueber
  -- minetest.after -> pending-Liste).
  pending = {}
  TagAgitator.hud.show_progress(hp, 2.0, "Spruehen", 0x3cdc3c)
  local pk1, pv1 = find_hud(hp, "tag_agitator_progress_label")
  check("HUD-Text: Sprueh-Label angelegt (#38)",
    pk1 ~= nil and pv1.text == "Spruehen", tostring(pv1 and pv1.text))
  local step1 = table.remove(pending, 1)
  step1.f()
  local pk2, pv2 = find_hud(hp, "tag_agitator_progress_label")
  check("HUD-Text: Sprueh-Label bei Fortschritt neu angelegt (#38)",
    pk2 ~= nil and pk2 ~= pk1 and pv2.text == "Spruehen 5 %"
    and count_hud(hp, "tag_agitator_progress_label") == 1,
    tostring(pk1) .. "/" .. tostring(pk2) .. " " .. tostring(pv2 and pv2.text))
  for _, f in ipairs(pending) do f.f() end
  pending = {}
  local pke, pve = find_hud(hp, "tag_agitator_progress_label")
  check("HUD-Text: Sprueh-Label am Ende bei 100 % (#38)",
    pve ~= nil and pve.text:find("100 %", 1, true) ~= nil,
    tostring(pve and pve.text))
  TagAgitator.hud.hide_progress(hp)
  check("HUD-Text: hide_progress entfernt das Label (#38)",
    count_hud(hp, "tag_agitator_progress_label") == 0)

  -- Aufraeumen / Zustand restaurieren.
  players_list = saved_players
  players_by_name["hud_text"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.time_left = saved_time_left
  agitator.level.symbols = saved_symbols
  pending = {}
  TagAgitator.hud.clear(hp)
end

do
  -- Issue #41: Decals mit static_save=false gehen bei Block-Unload
  -- verloren, der Storage bleibt. Fix: respawn_all nur in geladenen
  -- Bloecken (get_node_or_nil-Guard) + periodischer Abgleich per
  -- Globalstep. Ausserdem: get_staticdata entfernt (tot bei
  -- static_save=false), on_activate-Staticdata-Pfad bleibt aktiv.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  players_list = {}
  agitator.level.running = false
  agitator.current_level = nil
  TagAgitator.graffiti.clear_all()

  local decal_name = "tag_agitator:graffiti_decal"
  local function count_decals()
    local n = 0
    for _, o in ipairs(objects_list) do
      local e = o:get_luaentity()
      if e and e.name == decal_name and not o.removed then
        n = n + 1
      end
    end
    return n
  end

  -- Referenz: Symbol setzen erzeugt Storage-Eintrag + Decal-Objekt.
  local wall = {x=16, y=1, z=12}
  local dir = {x=0, y=0, z=1}
  TagAgitator.graffiti.place_graffiti(wall, dir, nil)
  local key = minetest.pos_to_string(wall)
  check("Decal: Platzieren erzeugt Objekt (#41)",
    TagAgitator.graffiti.storage[key] ~= nil
    and TagAgitator.graffiti.objects[key] ~= nil)

  -- Verlust simulieren (Block-Unload): Objekt-Ref weg, Storage bleibt.
  TagAgitator.graffiti.objects[key] = nil
  TagAgitator.graffiti.respawn_all()
  local respawned = TagAgitator.graffiti.objects[key]
  check("Decal: respawn_all spawnt fehlendes Decal nach (#41)",
    respawned ~= nil and respawned:get_pos() ~= nil
    and math.abs(respawned:get_pos().z - 12.51) < 0.001,
    tostring(respawned and respawned:get_pos() and respawned:get_pos().z))

  -- Kein Doppel-Spawn bei vorhandenem Objekt.
  local before = count_decals()
  TagAgitator.graffiti.respawn_all()
  check("Decal: respawn_all dupliziert nicht (#41)",
    count_decals() == before, tostring(before) .. "/" .. tostring(count_decals()))

  -- Guard: ungeladener Block (get_node_or_nil -> nil) wird nicht
  -- bespawnt; der Eintrag bleibt fuer den naechsten Abgleich offen.
  local orig_get_node_or_nil = minetest.get_node_or_nil
  minetest.get_node_or_nil = function(p) return nil end
  TagAgitator.graffiti.objects[key] = nil
  TagAgitator.graffiti.respawn_all()
  check("Decal: ungeladener Block wird nicht bespawnt (#41)",
    TagAgitator.graffiti.objects[key] == nil)
  minetest.get_node_or_nil = orig_get_node_or_nil

  -- Periodischer Abgleich: Globalsteps mit insgesamt >= 2 s holen das
  -- Decal nach (Schleife, weil der Accumulator Vorgaenger-Zustand hat).
  -- Objekt explizit auf nil setzen: nach dem Guard-Check kann es auf
  -- Alt-Code schon wieder existieren (dort schlaegt der Guard fehl).
  TagAgitator.graffiti.objects[key] = nil
  local tries = 0
  while TagAgitator.graffiti.objects[key] == nil and tries < 30 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    tries = tries + 1
  end
  check("Decal: periodischer Abgleich holt Decal nach (#41)",
    TagAgitator.graffiti.objects[key] ~= nil, tostring(tries) .. " Schritte")

  -- on_activate-Staticdata-Pfad (Spawn-Textur) ist aktiv.
  local custom = TagAgitator.graffiti.spawn_decal(
    {x=20, y=1, z=20}, {x=0, y=0, z=1}, "custom_symbol.png")
  check("Decal: Spawn-Textur via on_activate (#41)",
    custom ~= nil and custom.props ~= nil
    and custom.props.textures ~= nil
    and custom.props.textures[1] == "custom_symbol.png",
    tostring(custom and custom.props and custom.props.textures
      and custom.props.textures[1]))

  -- get_staticdata ist bei static_save=false tot und entfernt.
  check("Decal: get_staticdata entfernt (#41)",
    registered_entities[decal_name].get_staticdata == nil)

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.graffiti.clear_all()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Issue #28 (Review PR #62): Lobby-Optik - zusammenhaengender
  -- Teppich (Grundgewebe innen, Goldband als Aussenring, Ornament nur
  -- in der Mitte) und 8 Laternen im Ring. Eigener Block am Chunk-Ende,
  -- weil Chunk 1 am Limit der lokalen Variablen ist. Baut die Lobby
  -- frisch, damit node_at auf diesem VM-Stand liest.
  local saved_running = agitator.level.running
  agitator.level.running = false
  agitator_mapgen.build_lobby()
  local lob28 = agitator_mapgen.lobby_spawn()
  local cx28 = math.floor(lob28.x + 0.5)
  local cz28 = math.floor(lob28.z + 0.5)

  -- Grundgewebe innen (Abstand <= 4), Goldband am Aussenring
  -- (Abstand 5), Kopfstein davor (Abstand 6).
  check("Lobby: Teppichfeld um den Spawn (#28)",
    cid_name[node_at(cx28 - 4, 0, cz28 - 4)] == "agitator_nodes:carpet"
    and cid_name[node_at(cx28 + 4, 0, cz28 + 4)] == "agitator_nodes:carpet"
    and cid_name[node_at(cx28 - 5, 0, cz28)] == "agitator_nodes:carpet_trim"
    and cid_name[node_at(cx28 - 6, 0, cz28)] == "agitator_nodes:cobble",
    tostring(cid_name[node_at(cx28 - 4, 0, cz28 - 4)]) .. "/"
      .. tostring(cid_name[node_at(cx28 - 5, 0, cz28)]) .. "/"
      .. tostring(cid_name[node_at(cx28 - 6, 0, cz28)]))

  -- Ornament nur in der Mitte, direkt daneben Grundgewebe.
  check("Lobby: Ornament nur in der Mitte (#28)",
    cid_name[node_at(cx28, 0, cz28)] == "agitator_nodes:carpet_ornament"
    and cid_name[node_at(cx28 - 1, 0, cz28)] == "agitator_nodes:carpet",
    tostring(cid_name[node_at(cx28, 0, cz28)]) .. "/"
      .. tostring(cid_name[node_at(cx28 - 1, 0, cz28)]))

  -- Goldband schliesst den Ring rundum (Abstand 5, alle Richtungen).
  local trim_ok = true
  for _, ox in ipairs({-5, 0, 5}) do
    for _, oz in ipairs({-5, 0, 5}) do
      if (ox ~= 0 or oz ~= 0)
          and cid_name[node_at(cx28 + ox, 0, cz28 + oz)]
            ~= "agitator_nodes:carpet_trim" then
        trim_ok = false
      end
    end
  end
  check("Lobby: Goldband als Aussenring (#28)", trim_ok)

  -- 8 Laternen im Ring um die Mitte (Offset +/-8 und 0, Mitte frei).
  local lamp_ok = true
  for _, ox in ipairs({-8, 0, 8}) do
    for _, oz in ipairs({-8, 0, 8}) do
      if not (ox == 0 and oz == 0)
          and cid_name[node_at(cx28 + ox, 4, cz28 + oz)]
            ~= "agitator_nodes:lantern_on" then
        lamp_ok = false
      end
    end
  end
  check("Lobby: 8 Laternen im Ring (#28)", lamp_ok)
  check("Lobby: Laternenmast unter der Laterne (#28)",
    cid_name[node_at(cx28 - 8, 2, cz28 - 8)] == "agitator_nodes:lantern_post",
    tostring(cid_name[node_at(cx28 - 8, 2, cz28 - 8)]))
  check("Lobby: Spawnmitte bleibt frei (#28)",
    cid_name[node_at(cx28, 1, cz28)] == "air"
    and cid_name[node_at(cx28, 4, cz28)] == "air",
    tostring(cid_name[node_at(cx28, 1, cz28)]) .. "/"
      .. tostring(cid_name[node_at(cx28, 4, cz28)]))

  agitator.level.running = saved_running
end

do
  -- Issue #15: Schlag auf einen Passanten -> Ruf "Ich ruf die
  -- Polizei!" (Sound sobald die .ogg geliefert ist) + Polizei-Alarm
  -- wie beim Maler. Tarn-Spieler sind Spieler-Objekte und loesen den
  -- Entity-Hook nicht aus. Guard: auf Alt-Code fehlt on_punch, die
  -- Punch-Checks laufen dann nicht (kein Crash in der Gegenprobe).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local puncher = make_player("puncher15", {x=2500, y=1, z=8})
  players_list = {puncher}
  players_by_name["puncher15"] = puncher

  local cop_o = minetest.add_entity({x=2500, y=1, z=0}, "tag_agitator:police")
  local cop = cop_o and cop_o:get_luaentity()
  local pas_o = minetest.add_entity({x=2500, y=1, z=4}, "agitator_npcs:passant")
  local pas = pas_o and pas_o:get_luaentity()
  local passant_def = registered_entities["agitator_npcs:passant"]
  local state_before = cop and cop.state or nil
  local has_punch = passant_def.on_punch ~= nil
  check("Passant: on_punch-Hook vorhanden (#15)", has_punch)

  if has_punch and cop and pas then
    -- Nicht-Spieler als Schlager: kein Alarm (ObjectRef der anderen
    -- Passantin, is_player() = false).
    local other_o = minetest.add_entity({x=2500, y=1, z=6},
      "agitator_npcs:passant")
    passant_def.on_punch(pas, other_o)
    check("Passant: Schlag durch Nicht-Spieler ohne Alarm (#15)",
      cop.state == state_before, tostring(cop.state))

    -- Spieler-Schlag: Patrouille geht in CHASE. Der Ruf-Sound bleibt
    -- ohne gelieferte .ogg stumm (kein Absturz); die Alarm-Sounds der
    -- Polizei duerfen weiterhin spielen.
    local sounds_before = #played_sounds
    passant_def.on_punch(pas, puncher)
    check("Passant: Schlag alarmiert die Polizei (#15)",
      cop.state == "CHASE", tostring(cop.state))
    local call_sound = nil
    for i = sounds_before + 1, #played_sounds do
      if played_sounds[i].name:find("ich_ruf_die_polizei", 1, true) then
        call_sound = played_sounds[i].name
      end
    end
    check("Passant: Ruf-Sound ohne .ogg stumm, crash-frei (#15)",
      call_sound == nil, tostring(call_sound))
    other_o:remove()

    -- Gefangener Schlager (Review PR #63, P1): wie der Polizei-Hook
    -- ausgeschlossen - kein Alarm, kein Ruf-Sound. Frische Patrouille,
    -- weil cop oben bereits in CHASE ist.
    local cop2_o = minetest.add_entity({x=2500, y=1, z=0},
      "tag_agitator:police")
    local cop2 = cop2_o and cop2_o:get_luaentity()
    local state2_before = cop2 and cop2.state or nil
    TagAgitator.captured.start(puncher, 60)
    local sounds_before2 = #played_sounds
    passant_def.on_punch(pas, puncher)
    local call_sound2 = nil
    for i = sounds_before2 + 1, #played_sounds do
      if played_sounds[i].name:find("ich_ruf_die_polizei", 1, true) then
        call_sound2 = played_sounds[i].name
      end
    end
    check("Passant: Gefangener Schlager ohne Alarm (#15, Review P1)",
      cop2 ~= nil and cop2.state == state2_before and call_sound2 == nil,
      tostring(cop2 and cop2.state) .. "/" .. tostring(call_sound2))
    TagAgitator.captured.release(puncher, "time")
    cop2_o:remove()
  end

  -- Tarn-Spieler: Gefangene tragen Passanten-Props als Spieler-Objekt,
  -- es gibt keine Passanten-Entity fuer sie, die geschlagen werden
  -- koennte - der Alarm-Hook kann bei ihnen nicht greifen.
  local tarn = make_player("tarn15", {x=2600, y=1, z=8})
  players_list = {puncher, tarn}
  players_by_name["tarn15"] = tarn
  TagAgitator.captured.start(tarn, 60)
  local near_passant = 0
  for _, o in ipairs(objects_list) do
    local e = o:get_luaentity()
    if e and e.name == "agitator_npcs:passant" and not o.removed then
      local p = o:get_pos()
      if p and vector.distance(p, tarn:get_pos()) < 2 then
        near_passant = near_passant + 1
      end
    end
  end
  check("Passant: Tarn-Spieler loest keinen Alarm aus (#15)",
    TagAgitator.captured.is_captured("tarn15")
    and tarn:is_player() and near_passant == 0, tostring(near_passant))
  TagAgitator.captured.release(tarn, "time")

  -- Aufraeumen / Zustand restaurieren.
  cop_o:remove()
  pas_o:remove()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["puncher15"] = nil
  players_by_name["tarn15"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Issue #16: Cop-Modus (Schlag auf einen Polizisten macht den
  -- Spieler selbst zum Polizisten). Endet nur nach Zeit, nicht an
  -- Symbolen (User-Entscheid); Polizei-Optik und Cop-Alarm; Rejoin
  -- behaelt den Modus ueber Meta. Bewegung/Jagd/Verhaftung der
  -- Cop-KI prueft der folgende Block (Lobby-Positionen).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cp = make_player("cop16", {x=2500, y=1, z=20})
  players_list = {cp}
  players_by_name["cop16"] = cp

  -- Cop-Modus starten (wie der Polizei-Hook es nach Issue #16 tut).
  TagAgitator.captured.start(cp, 60, "cop")
  local st = TagAgitator.captured.debug_state("cop16")
  check("Cop: Modus aktiv (#16)", st ~= nil and st.mode == "cop",
    tostring(st and st.mode))
  check("Cop: Polizei-Optik (#16)",
    cp.props and cp.props.mesh == "police.b3d",
    tostring(cp.props and cp.props.mesh))
  -- Eigene Bewegung gesperrt (Speed 0). Das Sperr-Niveau entspricht
  -- nach User-Entscheid (Review PR #64) der Passanten-Tarnung:
  -- Springen/Graben/Inventar sind wie bei bestehenden Gefangenen offen.
  check("Cop: eigene Bewegung gesperrt (#16)",
    (cp.physics or {}).speed == 0, tostring((cp.physics or {}).speed))

  -- Alarm-Zeile zeigt den Cop-Text.
  local alarm_txt = nil
  for k, v in pairs(cp) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      alarm_txt = v.text
    end
  end
  check("Cop: Alarm zeigt Cop-Text (#16)",
    alarm_txt ~= nil and alarm_txt:find("Cop", 1, true) ~= nil,
    tostring(alarm_txt))

  -- Symbol-Naehe befreit im Cop-Modus NICHT (User-Entscheid: nur Zeit).
  local wall = {x=2500, y=1, z=21}
  TagAgitator.graffiti.place_graffiti(wall, {x=0, y=0, z=-1}, nil)
  for _ = 1, 4 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  end
  check("Cop: Symbol befreit nicht (#16)",
    TagAgitator.captured.is_captured("cop16"),
    tostring(TagAgitator.captured.is_captured("cop16")))
  -- Positionsstabilitaet hier bewusst nicht mehr geprueft: Seit der
  -- Cop-KI (User-Entscheid) bewegt die KI den Charakter. Der
  -- Schlagort (2500,1,20) liegt ausserhalb der gebauten Welt (kein
  -- Boden), die KI kann dort nicht laufen - Bewegung, Jagd und
  -- Verhaftung prueft der Cop-KI-Block unten in der Lobby. Bewusst
  -- nicht geprueft: Springen/Graben/Inventar - nach User-Entscheid
  -- (Review PR #64) wie bei der Passanten-Tarnung offen.

  -- HUD-Countdown zeigt den Dienst-Text statt "Gefangen".
  local bar_txt = nil
  for k, v in pairs(cp) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_captured_label" then
      bar_txt = v.text
    end
  end
  check("Cop: Countdown als Dienst (#16)",
    bar_txt ~= nil and bar_txt:find("Dienst", 1, true) ~= nil,
    tostring(bar_txt))

  -- Rejoin: Modus ueber Meta, Optik und Alarm werden erneut angelegt
  -- (Props vorher auf Spieler-Optik zurueckgesetzt wie beim Join).
  cp:set_properties({ visual = "mesh", mesh = "agitator_player.b3d",
    textures = { "agitator_player_hoodie.png" },
    visual_size = { x = 0.9, y = 0.9 } })
  TagAgitator.captured.reapply(cp)
  local st2 = TagAgitator.captured.debug_state("cop16")
  check("Cop: Rejoin behaelt Modus und Optik (#16)",
    cp.props and cp.props.mesh == "police.b3d"
    and st2 ~= nil and st2.mode == "cop",
    tostring(cp.props and cp.props.mesh))

  -- Zeitablauf befreit und stellt die Spieler-Optik wieder her
  -- (State nach dem Reapply neu holen: reapply legt die Tabelle neu an).
  -- Guard: auf Alt-Code ist der Spieler durchs Symbol schon frei und
  -- es gibt keinen State mehr (Gegenprobe crash-frei halten).
  if st2 then
    st2.until_ts = os.time() - 1
    for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  end
  check("Cop: Zeitablauf befreit (#16)",
    not TagAgitator.captured.is_captured("cop16")
    and cp.props and cp.props.mesh == "agitator_player.b3d"
    and (cp.physics or {}).speed == 1.0,
    tostring(cp.props and cp.props.mesh) .. "/"
      .. tostring((cp.physics or {}).speed))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.graffiti.remove_entry(minetest.pos_to_string(wall))
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["cop16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cp)
end

do
  -- Issue #16 Cop-KI (User-Entscheid): Der Cop-Modus wird von einer
  -- vollwertigen Cop-KI gesteuert - Patrouille, Sichtkegel-Verdacht
  -- (GELB), Verfolgung (ROT), Verhaftung bei Kontakt und
  -- Verstaerkung rufen, wenn das Opfer entkommt (Spiegelung von
  -- police.lua chase_step). Alle Positionen liegen in der Lobby
  -- (vm_last = Lobby-Bau aus Block #28), nur dort existiert
  -- begehbarer Boden fuer die set_pos-Schritte der KI.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("copai16", {x=-288, y=1, z=12})
  players_list = {cop}
  players_by_name["copai16"] = cop
  TagAgitator.captured.start(cop, 60, "cop")

  -- Phase 1: Patrouille ohne Opfer - die KI bewegt den Charakter.
  -- Pfadlaenge ueber alle Schritte (nicht nur Endposition, die
  -- koennte nach Hin-und-Zurueck wieder am Start liegen).
  local path = 0
  local prev = cop:get_pos()
  for _ = 1, 60 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    local cur = cop:get_pos()
    path = path + math.abs(cur.x - prev.x) + math.abs(cur.z - prev.z)
    prev = cur
  end
  local st_ai = TagAgitator.captured.debug_state("copai16")
  check("Cop-KI: patrolliert ohne Opfer (#16)",
    path > 1.0 and st_ai ~= nil and st_ai.ai ~= nil
      and st_ai.ai.state == "patrol",
    string.format("Pfad %.2f, State %s", path,
      tostring(st_ai and st_ai.ai and st_ai.ai.state)))

  -- Phase 2: Opfer im Sichtkegel (+Z, freier Weg in der Lobby):
  -- Verdacht -> Verfolgung -> Verhaftung bei Kontakt.
  if st_ai then st_ai.ai = nil end  -- KI-Zustand neu aufbauen
  cop:set_pos({x=-288, y=1, z=12})
  cop.look_yaw = 0  -- Blick +Z (Stub: get_look_horizontal)
  local victim = make_player("victim16", {x=-288, y=1, z=16})
  players_list = {cop, victim}
  players_by_name["victim16"] = victim
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st_chase = TagAgitator.captured.debug_state("copai16")
  local v_alarm = nil
  for k, v in pairs(victim) do
    if type(k) == "string" and k:sub(1, 3) == "hud"
        and type(v) == "table" and v.name == "tag_agitator_alarm" then
      v_alarm = v.text
    end
  end
  -- Nach 20 Schritten (2 s): Verdachtszeit (1,5 s) um, Verfolgung
  -- laeuft, aber die Distanz (Start 4 Nodes, Chase 3,5/s) ist noch
  -- groesser als die Verhaftungsdistanz (1,5) - noch nicht zugepakt.
  check("Cop-KI: Verdacht wird Verfolgung (#16)",
    st_chase ~= nil and st_chase.ai ~= nil
      and st_chase.ai.state == "chase",
    tostring(st_chase and st_chase.ai and st_chase.ai.state))
  check("Cop-KI: Opfer-Alarm zeigt ROT (#16)",
    v_alarm ~= nil and v_alarm:find("Verfolgung", 1, true) ~= nil,
    tostring(v_alarm))
  for _ = 1, 40 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st_v = TagAgitator.captured.debug_state("victim16")
  local st_cop2 = TagAgitator.captured.debug_state("copai16")
  check("Cop-KI: verhaftet bei Kontakt (#16)",
    TagAgitator.captured.is_captured("victim16")
      and st_v ~= nil and st_v.mode == "passant",
    tostring(st_v and st_v.mode))
  check("Cop-KI: Cop bleibt im Dienst (#16)",
    TagAgitator.captured.is_captured("copai16")
      and st_cop2 ~= nil and st_cop2.mode == "cop",
    tostring(st_cop2 and st_cop2.mode))

  -- Phase 3: Opfer entkommt (ausser Sichtweite teleportiert) ->
  -- die KI gibt nach 5 s ohne Sicht auf und ruft Verstaerkung an
  -- der letzten bekannten Position (wie NPC-Cops).
  if st_cop2 then st_cop2.ai = nil end
  cop:set_pos({x=-288, y=1, z=12})
  cop.look_yaw = 0
  local victim2 = make_player("victim16b", {x=-288, y=1, z=16})
  players_list = {cop, victim2}
  players_by_name["victim16b"] = victim2
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local reinf_pos = nil
  local orig_reinf = TagAgitator.police.call_reinforcements
  if orig_reinf then
    TagAgitator.police.call_reinforcements = function(pos, ...)
      reinf_pos = pos
      return 0
    end
  end
  victim2:set_pos({x=-288, y=1, z=60})  -- ausser Sicht (15) und Reach
  for _ = 1, 60 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  if orig_reinf then
    TagAgitator.police.call_reinforcements = orig_reinf
  end
  local st_giveup = TagAgitator.captured.debug_state("copai16")
  check("Cop-KI: gibt Verfolgung auf (#16)",
    st_giveup ~= nil and st_giveup.ai ~= nil
      and st_giveup.ai.state == "patrol",
    tostring(st_giveup and st_giveup.ai and st_giveup.ai.state))
  check("Cop-KI: ruft Verstaerkung bei Flucht (#16)",
    reinf_pos ~= nil, tostring(reinf_pos))

  -- Aufraeumen / Zustand restaurieren (release ist auf Alt-Code
  -- fuer nicht Gefangene ein No-op, crash-frei fuer die Gegenprobe).
  TagAgitator.captured.release(cop, "time")
  TagAgitator.captured.release(victim, "time")
  TagAgitator.captured.release(victim2, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["copai16"] = nil
  players_by_name["victim16"] = nil
  players_by_name["victim16b"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
  TagAgitator.hud.clear(victim)
  TagAgitator.hud.clear(victim2)
end

do
  -- Review PR #64 P1: Zielwechsel zwischen zwei sichtbaren Opfern
  -- darf keine verwaisten Alarme hinterlassen (GELB/ROT beim alten
  -- Opfer) und muss Alarm/Timer fuer das neue Opfer sauber
  -- initialisieren (Spiegelung von NPC end_chase/add_chase).
  -- Geometrie in der Lobby, Verdachtsphase (Cop steht, dist A=4,
  -- B nach Teleport 3 -> B ist naechster Sichtbarer).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local function alarm_of(pl)
    for k, v in pairs(pl) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(v) == "table" and v.name == "tag_agitator_alarm" then
        return v.text
      end
    end
    return nil
  end

  local cop = make_player("cop2v16", {x=-288, y=1, z=12})
  cop.look_yaw = 0  -- Blick +Z
  local vicA = make_player("vicA16", {x=-288, y=1, z=16})
  local vicB = make_player("vicB16", {x=-288, y=1, z=40})  -- ausser Sicht (15)
  players_list = {cop, vicA, vicB}
  players_by_name["cop2v16"] = cop
  players_by_name["vicA16"] = vicA
  players_by_name["vicB16"] = vicB
  TagAgitator.captured.start(cop, 60, "cop")

  -- 5 Schritte: Verdacht auf A (einziger Sichtbarer, dist 4).
  for _ = 1, 5 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st = TagAgitator.captured.debug_state("cop2v16")
  check("Cop-KI: Verdacht auf Opfer A (#16, Review P1)",
    st ~= nil and st.ai ~= nil and st.ai.state == "suspicious"
      and st.ai.target_name == "vicA16",
    tostring(st and st.ai and st.ai.target_name))
  check("Cop-KI: A traegt GELB (#16, Review P1)",
    (alarm_of(vicA) or ""):find("Verdacht", 1, true) ~= nil,
    tostring(alarm_of(vicA)))

  -- B naeher teleportieren (dist 3 < 4): naechster Schritt muss auf
  -- B wechseln - A-Alarm aufraeumen, B bekommt GELB, Verdachtszeit
  -- startet neu (auf Alt-Code genau hier verwaist A auf GELB).
  vicB:set_pos({x=-288, y=1, z=15})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  st = TagAgitator.captured.debug_state("cop2v16")
  check("Cop-KI: Wechsel auf naehereres Opfer B (#16, Review P1)",
    st ~= nil and st.ai ~= nil and st.ai.target_name == "vicB16",
    tostring(st and st.ai and st.ai.target_name))
  check("Cop-KI: kein verwaister Alarm bei A (#16, Review P1)",
    (alarm_of(vicA) or ""):find("Verdacht", 1, true) == nil
      and (alarm_of(vicA) or ""):find("Verfolgung", 1, true) == nil,
    tostring(alarm_of(vicA)))
  check("Cop-KI: B traegt GELB nach Wechsel (#16, Review P1)",
    (alarm_of(vicB) or ""):find("Verdacht", 1, true) ~= nil,
    tostring(alarm_of(vicB)))

  -- Verdachtszeit lief seit Wechsel neu (1,5 s): nach 18 weiteren
  -- Schritten laeuft die Verfolgung auf B (ROT); die Distanz (Start
  -- 3 Nodes, Chase 3,5/s, wenige Chase-Schritte) ist noch ueber der
  -- Verhaftungsdistanz. A muss weiter sauber sein.
  for _ = 1, 18 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  st = TagAgitator.captured.debug_state("cop2v16")
  check("Cop-KI: Verfolgung gegen B nach Wechsel (#16, Review P1)",
    st ~= nil and st.ai ~= nil and st.ai.state == "chase"
      and st.ai.target_name == "vicB16",
    tostring(st and st.ai and st.ai.state))
  check("Cop-KI: B traegt ROT, A weiter sauber (#16, Review P1)",
    (alarm_of(vicB) or ""):find("Verfolgung", 1, true) ~= nil
      and (alarm_of(vicA) or ""):find("Verfolgung", 1, true) == nil
      and (alarm_of(vicA) or ""):find("Verdacht", 1, true) == nil,
    string.format("A=%s B=%s", tostring(alarm_of(vicA)),
      tostring(alarm_of(vicB))))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  TagAgitator.captured.release(vicA, "time")
  TagAgitator.captured.release(vicB, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["cop2v16"] = nil
  players_by_name["vicA16"] = nil
  players_by_name["vicB16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
  TagAgitator.hud.clear(vicA)
  TagAgitator.hud.clear(vicB)
end

do
  -- Review PR #64 P2 (User-Entscheid): Springen bleibt funktions-
  -- faehig - die KI snappt nur annähernd am Boden auf die Ober-
  -- flaeche; in der Luft setzt sie nur x/z (Engine-Gravitation
  -- regelt y, im Stub ohne Gravitation bleibt y exakt stehen).
  -- Kamera: bewusst NICHT technisch geaendert - set_yaw ist bei
  -- Spieler-Charakteren die Kamera-Yaw (wie Passanten-Tarnung),
  -- der Spieler-Text und PR-/Issue-Text sind entsprechend
  -- praezisiert statt "Kamera frei".
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("copjump16", {x=-288, y=1, z=12})
  players_list = {cop}
  players_by_name["copjump16"] = cop
  TagAgitator.captured.start(cop, 60, "cop")
  -- start() snappt auf den Boden (y=0.5); danach kuenstlich in die
  -- Luft setzen (Sprung-Simulation).
  cop:set_pos({x=-288, y=2.0, z=12})
  local prev = cop:get_pos()
  local moved = 0
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    local cur = cop:get_pos()
    moved = moved + math.abs(cur.x - prev.x) + math.abs(cur.z - prev.z)
    prev = cur
  end
  check("Cop-KI: Sprung wird nicht weggesnappt (#16, Review P2)",
    math.abs(cop:get_pos().y - 2.0) < 0.001 and moved > 0.5,
    string.format("y=%.2f bewegt=%.2f", cop:get_pos().y, moved))
  -- Gegenstueck: knapp ueber dem Boden (y=0.9, Schwellwert 0.6)
  -- snappt die KI weiter auf die Oberflaeche (0.5).
  cop:set_pos({x=-288, y=0.9, z=12})
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Cop-KI: Boden-Snap bleibt aktiv (#16, Review P2)",
    math.abs(cop:get_pos().y - 0.5) < 0.01,
    string.format("y=%.2f", cop:get_pos().y))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["copjump16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
end

do
  -- Review PR #64 P1 (Re-Review): SprungABBRUCH verhindern. Der
  -- Absprung wird wie in der Engine simuliert (Jump-Speed 6.5,
  -- Server-Schritt 0.09): Physik-Schritt und KI-Globalstep
  -- abwechselnd. Der erste Physik-Schritt hebt nur ~0.585 Nodes
  -- (unter dem alten 0.6-Schwellwert) - deshalb zaehlt jetzt
  -- Jump-Control/Velocity, nicht nur die Hoehe. Auf Alt-Code wird
  -- der Aufstieg weggesnappt (max_y bleibt 0.5, Review-Befund).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("coptakeoff16", {x=-288, y=1, z=12})
  players_list = {cop}
  players_by_name["coptakeoff16"] = cop
  TagAgitator.captured.start(cop, 60, "cop")
  cop:set_pos({x=-288, y=0.5, z=12})  -- am Boden
  cop:set_controls({jump = true})
  cop.vel = {x = 0, y = 6.5, z = 0}
  local max_y = 0.5
  for _ = 1, 10 do
    local p = cop:get_pos()
    cop:set_pos({x = p.x, y = p.y + 6.5 * 0.09, z = p.z})
    for _, gs in ipairs(registered_globalsteps) do gs(0.09) end
    if cop:get_pos().y > max_y then max_y = cop:get_pos().y end
  end
  check("Cop-KI: Sprungabbruch verhindert (#16, Review P1)",
    max_y > 1.5, string.format("max_y=%.2f", max_y))
  cop:set_controls({})
  cop.vel = nil

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["coptakeoff16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
end

do
  -- Review PR #64 P1 (Re-Review): Verwerfen des Cop-Zustands muss
  -- die Cop-KI aufraeumen (Opfer-Alarm + Chase-Buchhaltung) - auf
  -- ALLEN Pfaden: Zeit-Release (Review-Repro), Offline-Expiry,
  -- Release_all bei offline Cop und Rejoin (reapply ersetzt den
  -- Zustand). Jeweils: Chase aufsetzen (ROT beim Opfer), Pfad
  -- ausloesen, Opfer-Alarm muss auf GRUEN gehen.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil
  local made = {}

  local function setup_chase(tag)
    local cop = make_player("coprel_" .. tag, {x=-288, y=1, z=12})
    cop.look_yaw = 0
    local vic = make_player("vicrel_" .. tag, {x=-288, y=1, z=16})
    players_list = {cop, vic}
    players_by_name[cop:get_player_name()] = cop
    players_by_name[vic:get_player_name()] = vic
    made[#made + 1] = cop
    made[#made + 1] = vic
    TagAgitator.captured.start(cop, 60, "cop")
    for _ = 1, 20 do
      for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    end
    local st = TagAgitator.captured.debug_state(cop:get_player_name())
    return cop, vic, st, (st and st.ai and st.ai.state), review_alarm_text(vic)
  end

  -- Pfad 1: Zeit-Release waehrend der Verfolgung (Review-Repro).
  local cop1, vic1, st1, state1, before1 = setup_chase("time")
  st1.until_ts = os.time() - 1
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Cop-KI: Release raeumt Opfer-Alarm auf (#16, Review P1)",
    state1 == "chase"
      and not TagAgitator.captured.is_captured(cop1:get_player_name())
      and not TagAgitator.captured.is_captured(vic1:get_player_name())
      and (before1 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic1) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state1),
      tostring(before1), tostring(review_alarm_text(vic1))))

  -- Pfad 2: Offline-Expiry (Cop offline, Absitzzeit abgelaufen).
  local cop2, vic2, st2, state2, before2 = setup_chase("off")
  players_list = {vic2}
  players_by_name[cop2:get_player_name()] = nil
  st2.until_ts = os.time() - 1
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Cop-KI: Offline-Expiry raeumt Opfer-Alarm auf (#16, Review P1)",
    state2 == "chase"
      and not TagAgitator.captured.is_captured(cop2:get_player_name())
      and (before2 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic2) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state2),
      tostring(before2), tostring(review_alarm_text(vic2))))

  -- Pfad 3: Rejoin (reapply ersetzt den Zustand mitten in der Jagd).
  local cop3, vic3, st3, state3, before3 = setup_chase("rejoin")
  TagAgitator.captured.reapply(cop3)
  check("Cop-KI: Rejoin raeumt Opfer-Alarm auf (#16, Review P1)",
    state3 == "chase"
      and TagAgitator.captured.is_captured(cop3:get_player_name())
      and (before3 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic3) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state3),
      tostring(before3), tostring(review_alarm_text(vic3))))
  TagAgitator.captured.release(cop3, "time")

  -- Pfad 4: Release_all bei offline Cop (Level-Reset).
  local cop4, vic4, st4, state4, before4 = setup_chase("all")
  players_list = {vic4}
  players_by_name[cop4:get_player_name()] = nil
  TagAgitator.captured.release_all()
  check("Cop-KI: Release_all raeumt Opfer-Alarm auf (#16, Review P1)",
    state4 == "chase"
      and not TagAgitator.captured.is_captured(cop4:get_player_name())
      and (before4 or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vic4) or ""):find("Sicher", 1, true) ~= nil,
    string.format("state=%s before=%s after=%s", tostring(state4),
      tostring(before4), tostring(review_alarm_text(vic4))))

  -- Aufraeumen / Zustand restaurieren.
  for _, p in ipairs(made) do
    TagAgitator.captured.release(p, "time")
    TagAgitator.hud.clear(p)
    players_by_name[p:get_player_name()] = nil
  end
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Review PR #64 P2: Spieler-Cops und NPC-Cops teilen die Chase-
  -- Buchhaltung (police.lua chasers ueber die oeffentliche API
  -- chase_begin/chase_end/is_chased). Die NPC-Mitverfolgung wird
  -- ueber die API simuliert. Gibt der Spieler-Cop auf oder wechselt
  -- das Ziel, waehrend ein NPC noch jagt, darf der ROT-Alarm des
  -- Opfers nicht auf GRUEN gehen. Auf Alt-Code fehlt die API ->
  -- Check rot (api=nil), crash-frei.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil
  local made = {}
  local api_ok = TagAgitator.police.chase_begin ~= nil

  local function setup_chase(tag)
    local cop = make_player("copchase_" .. tag, {x=-288, y=1, z=12})
    cop.look_yaw = 0
    local vic = make_player("vicchase_" .. tag, {x=-288, y=1, z=16})
    players_list = {cop, vic}
    players_by_name[cop:get_player_name()] = cop
    players_by_name[vic:get_player_name()] = vic
    made[#made + 1] = cop
    made[#made + 1] = vic
    TagAgitator.captured.start(cop, 60, "cop")
    for _ = 1, 20 do
      for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    end
    local st = TagAgitator.captured.debug_state(cop:get_player_name())
    return cop, vic, st, (st and st.ai and st.ai.state)
  end

  -- Fall 1: Spieler-Cop gibt auf, NPC jagt noch -> Alarm bleibt ROT.
  local cop1, vic1, st1, state1 = setup_chase("giveup")
  if api_ok then
    TagAgitator.police.chase_begin(vic1:get_player_name())  -- NPC jagt mit
  end
  vic1:set_pos({x=-288, y=1, z=60})  -- ausser Sicht
  for _ = 1, 60 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Cop-KI: Aufgeben respektiert NPC-Verfolgung (#16, Review P2)",
    api_ok and state1 == "chase"
      and (review_alarm_text(vic1) or ""):find("Verfolgung", 1, true) ~= nil,
    string.format("api=%s state=%s alarm=%s", tostring(api_ok),
      tostring(state1), tostring(review_alarm_text(vic1))))
  if api_ok then
    TagAgitator.police.chase_end(vic1:get_player_name())  -- NPC gibt auf
  end
  TagAgitator.captured.release(cop1, "time")

  -- Fall 2: Zielwechsel im Chase, NPC jagt das alte Opfer noch ->
  -- dessen Alarm bleibt ROT, das neue Opfer bekommt ROT.
  local cop2, vicA, st2, state2 = setup_chase("swap")
  local vicB = make_player("vicchase_swapB", {x=-288, y=1, z=40})
  players_list = {cop2, vicA, vicB}
  players_by_name[vicB:get_player_name()] = vicB
  made[#made + 1] = vicB
  if api_ok then
    TagAgitator.police.chase_begin(vicA:get_player_name())  -- NPC jagt vicA
  end
  -- vicB naeher als vicA, aber ausserhalb Verhaftungsdistanz
  -- (Cop steht nach 20 Schritten bei z~13.4: vicA dist ~2.6,
  -- vicB z=15.2 -> dist ~1.9).
  vicB:set_pos({x=-288, y=1, z=15.2})
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  check("Cop-KI: Wechsel respektiert NPC-Verfolgung (#16, Review P2)",
    api_ok and state2 == "chase"
      and (review_alarm_text(vicA) or ""):find("Verfolgung", 1, true) ~= nil
      and (review_alarm_text(vicB) or ""):find("Verfolgung", 1, true) ~= nil,
    string.format("api=%s A=%s B=%s", tostring(api_ok),
      tostring(review_alarm_text(vicA)), tostring(review_alarm_text(vicB))))
  if api_ok then
    TagAgitator.police.chase_end(vicA:get_player_name())  -- NPC gibt auf
  end
  TagAgitator.captured.release(cop2, "time")

  -- Aufraeumen / Zustand restaurieren (release meldet etwaige
  -- Rest-Registrierungen ueber cop_discard_state ab).
  for _, p in ipairs(made) do
    TagAgitator.captured.release(p, "time")
    TagAgitator.hud.clear(p)
    players_by_name[p:get_player_name()] = nil
  end
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Review PR #64 P2 (3. Review): Levelstart-Fenster. start_level()
  -- ruft police.reset_chases() synchron, release_all() erst im
  -- asynchronen Build-Callback. Der Reset muss atomar sein: Nach
  -- reset_chases() darf kein Spieler-Cop mit altem Ziel ohne
  -- Registry-Eintrag und bei GRUEN-Alarm weiterjagen. Test bildet
  -- das Fenster nach: Chase aufsetzen, reset_chases() (wie start_level),
  -- dann EIN Globalstep vor dem (hier nicht ausgefuehrten) release_all.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local cop = make_player("copreset16", {x=-288, y=1, z=12})
  cop.look_yaw = 0
  local vic = make_player("vicreset16", {x=-288, y=1, z=16})
  players_list = {cop, vic}
  players_by_name["copreset16"] = cop
  players_by_name["vicreset16"] = vic
  TagAgitator.captured.start(cop, 60, "cop")
  for _ = 1, 20 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  local st = TagAgitator.captured.debug_state("copreset16")
  local state_before = st and st.ai and st.ai.state
  local alarm_before = review_alarm_text(vic)
  local api_ok = TagAgitator.police.is_chased ~= nil
  local chased_before = api_ok and TagAgitator.police.is_chased("vicreset16")

  -- Wie start_level(): Registry + Alarme zuruecksetzen (atomer Reset
  -- inkl. Spieler-Cop-KIs seit dem Fix).
  TagAgitator.police.reset_chases()
  local alarm_reset = review_alarm_text(vic)
  local chased_reset = api_ok and TagAgitator.police.is_chased("vicreset16")

  -- Ein Globalstep im Fenster vor release_all (Build-Callback).
  for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  local st2 = TagAgitator.captured.debug_state("copreset16")
  local state_after = st2 and st2.ai and st2.ai.state
  local target_after = st2 and st2.ai and st2.ai.target_name
  local alarm_after = review_alarm_text(vic)
  local chased_after = api_ok and target_after
    and TagAgitator.police.is_chased(target_after) or false

  -- Konsistenz: Entweder ist die KI nicht mehr im Chase (zurueck-
  -- gesetzt, ggf. neu akquirierend im Verdacht), oder ein fort-
  -- gesetzter Chase ist registriert und der Alarm ROT.
  check("Cop-KI: Level-Reset synchronisiert Chase (#16, Review P2)",
    api_ok and state_before == "chase" and chased_before
      and (alarm_before or ""):find("Verfolgung", 1, true) ~= nil
      and (alarm_reset or ""):find("Sicher", 1, true) ~= nil
      and not chased_reset
      and (state_after ~= "chase"
        or (chased_after and (alarm_after or ""):find("Verfolgung", 1, true) ~= nil)),
    string.format("before=%s/%s reset=%s/%s after=%s target=%s chased=%s alarm=%s",
      tostring(state_before), tostring(alarm_before),
      tostring(alarm_reset), tostring(chased_reset),
      tostring(state_after), tostring(target_after),
      tostring(chased_after), tostring(alarm_after)))

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.captured.release(cop, "time")
  TagAgitator.captured.release(vic, "time")
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["copreset16"] = nil
  players_by_name["vicreset16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  TagAgitator.hud.clear(cop)
  TagAgitator.hud.clear(vic)
end

do
  -- Review PR #64: der Maler-Hook hatte den Captured-Guard der anderen
  -- Hooks nicht (Defence in Depth). Gefangene Schlager - beide Modi -
  -- loesen keinen Alarm aus, normale Spieler alarmieren weiter.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local painter_def = registered_entities["tag_agitator:painter"]
  local puncher = make_player("painter16", {x=2500, y=1, z=8})
  players_list = {puncher}
  players_by_name["painter16"] = puncher
  local cop_o = minetest.add_entity({x=2500, y=1, z=0}, "tag_agitator:police")
  local cop = cop_o and cop_o:get_luaentity()
  local pain_o = minetest.add_entity({x=2500, y=1, z=4}, "tag_agitator:painter")
  local pain = pain_o and pain_o:get_luaentity()
  local state_before = cop and cop.state or nil

  -- Gefangener Schlager (Passanten-Modus): kein Alarm.
  TagAgitator.captured.start(puncher, 60)
  painter_def.on_punch(pain, puncher)
  check("Maler: Gefangener Schlager ohne Alarm (Review #64)",
    cop ~= nil and cop.state == state_before, tostring(cop and cop.state))
  TagAgitator.captured.release(puncher, "time")

  -- Cop-Modus-Schlager: ebenfalls kein Alarm (is_captured deckt beide
  -- Modi ab).
  TagAgitator.captured.start(puncher, 60, "cop")
  painter_def.on_punch(pain, puncher)
  check("Maler: Cop-Schlager ohne Alarm (Review #64)",
    cop ~= nil and cop.state == state_before, tostring(cop and cop.state))
  TagAgitator.captured.release(puncher, "time")

  -- Normaler Schlager: Alarm wie bisher.
  painter_def.on_punch(pain, puncher)
  check("Maler: Normaler Schlager alarmiert weiter (Review #64)",
    cop ~= nil and cop.state == "CHASE", tostring(cop and cop.state))

  -- Aufraeumen / Zustand restaurieren.
  cop_o:remove()
  pain_o:remove()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["painter16"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Coverage Batch 1a: /tag_agitator-Command (commands.lua) war komplett
  -- ungetestet (0% Funktions-Coverage). Alle Subcommands + Fehlerfaelle
  -- ueber den registrierten Handler, Muster wie der /agitator-Test.
  local cmd = registered_chatcommands["tag_agitator"]
  check("Cmd: /tag_agitator registriert", cmd ~= nil and type(cmd.func) == "function",
    tostring(cmd))
  if cmd then
    TagAgitator.graffiti.clear_all()
    local n0 = #objects_list
    local ok1, msg1 = cmd.func("urs", "spawn 100 1 200")
    check("Cmd: spawn legt Patrouille an",
      ok1 == true and #objects_list > n0
        and tostring(msg1):find("Patrouille gespawnt", 1, true) ~= nil,
      tostring(ok1) .. " " .. tostring(msg1))
    for i = #objects_list, n0 + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
    local ok2, msg2 = cmd.func("urs", "spawn abc")
    check("Cmd: spawn mit ungueltigen Koordinaten abgelehnt",
      ok2 == false and tostring(msg2):find("Benutzung", 1, true) ~= nil,
      tostring(ok2) .. " " .. tostring(msg2))
    TagAgitator.graffiti.place_graffiti({x=300, y=1, z=300}, {x=0, y=0, z=1}, nil)
    TagAgitator.graffiti.place_graffiti({x=301, y=1, z=300}, {x=0, y=0, z=1}, nil)
    local ok3, msg3 = cmd.func("urs", "cleargraffiti")
    local remaining = 0
    for _ in pairs(TagAgitator.graffiti.storage) do remaining = remaining + 1 end
    check("Cmd: cleargraffiti raeumt alle Symbole",
      ok3 == true and remaining == 0
        and tostring(msg3):find("2 Graffiti entfernt", 1, true) ~= nil,
      tostring(ok3) .. " " .. tostring(msg3) .. " rest=" .. remaining)
    local ok4, msg4 = cmd.func("urs", "reload")
    check("Cmd: reload laedt Konfiguration neu",
      ok4 == true and tostring(msg4):find("Konfiguration neu geladen", 1, true) ~= nil,
      tostring(ok4) .. " " .. tostring(msg4))
    local dbg0 = TagAgitator.config.debug
    local ok5, msg5 = cmd.func("urs", "debug")
    check("Cmd: debug schaltet Debug-Modus um",
      ok5 == true and TagAgitator.config.debug == (not dbg0)
        and tostring(msg5):find("Debug-Modus", 1, true) ~= nil,
      tostring(ok5) .. " " .. tostring(msg5))
    TagAgitator.config.debug = dbg0
    local ok6, msg6 = cmd.func("urs", "gibtesnicht")
    check("Cmd: unbekannter Subcommand abgelehnt",
      ok6 == false and tostring(msg6):find("Unbekannter Subcommand", 1, true) ~= nil,
      tostring(ok6) .. " " .. tostring(msg6))
    local ok7, msg7 = cmd.func("urs", "")
    check("Cmd: leerer Parameter zeigt Benutzung",
      ok7 == false and tostring(msg7):find("Benutzung", 1, true) ~= nil,
      tostring(ok7) .. " " .. tostring(msg7))
    -- Malformed numerische Koordinaten (Review PR #65 P2, Y-Achse aus
    -- der Nachpruefung): das Pattern matcht (nur Ziffern+Punkte),
    -- tonumber schlaegt fehl — Fälle fuer X-, Y- und Z-Achse. pcall faengt
    -- einen etwaigen Stub-Fehler ab, damit der Check sauber rot wird
    -- statt die Suite abzuerzen.
    for _, bad in ipairs({"1.2.3 1 200", "1 2.3.4 200", "1 2 3.4.5", "1..2 3 4"}) do
      local n1 = #objects_list
      local res = {pcall(cmd.func, "urs", "spawn " .. bad)}
      check("Cmd: malformed Koordinate abgelehnt: " .. bad,
        res[1] == true and res[2] == false and #objects_list == n1
          and tostring(res[3]):find("Benutzung", 1, true) ~= nil,
        string.format("pcall=%s ok=%s msg=%s obj+=%d", tostring(res[1]),
          tostring(res[2]), tostring(res[3]), #objects_list - n1))
    end
    -- Kontrolle: gueltige Float-Koordinaten muessen weiterhin gehen
    local n2 = #objects_list
    local okf, msgf = cmd.func("urs", "spawn -1.5 2 3")
    check("Cmd: gueltige Float-Koordinaten weiterhin akzeptiert",
      okf == true and #objects_list > n2,
      tostring(okf) .. " " .. tostring(msgf))
    for i = #objects_list, n2 + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
    TagAgitator.graffiti.clear_all()
  end
end

do
  -- Coverage Batch 1b: Spray-Einstiegskanten. Die bisherigen Sprueh-Tests
  -- rufen on_use_spray direkt auf — die Craftitem-Verdrahtung, Cooldown-
  -- Meldung, Schutz-Abfrage und Randfaelle waren ungesichert.
  pending = {}  -- frischer Pending-Stack (Stale-Eintraege sind job.finished-abgesichert)
  local sp = make_player("spraycov", {x=100, y=1, z=100})
  players_list = {sp}
  players_by_name["spraycov"] = sp
  local pt = {type = "node", under = {x=100, y=1, z=101}, above = {x=100, y=1, z=102}}
  local can = registered_craftitems["tag_agitator:spray_can"]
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
  local police_def = registered_entities["tag_agitator:police"]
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
  local o1 = minetest.add_entity({x=5, y=1, z=5}, "tag_agitator:police")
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
  local o2 = minetest.add_entity({x=5, y=1, z=5}, "tag_agitator:police")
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

do
  -- Coverage Batch 2b: RETURN-Zustand (return_step, police.lua:684, wurde
  -- nie aufgerufen). Gleiche Testwelt wie Batch 2a (vm_last steht noch).
  local police_def = registered_entities["tag_agitator:police"]
  local saved_players = players_list
  local saved_objects_n = #objects_list
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  -- G1: Verhaftung im Chase -> enter_return -> RETURN; der naechste
  -- on_step laeuft return_step und bewegt mit Patrouillen-Tempo.
  local vic = make_player("returnvic", {x=5, y=1, z=6})
  vic:set_hp(20)
  players_list = {vic}
  players_by_name["returnvic"] = vic
  local old_spawn = TagAgitator.config.spawn_pos
  TagAgitator.config.spawn_pos = {x=2, y=1, z=2}
  local o1 = minetest.add_entity({x=5, y=1, z=5}, "tag_agitator:police")
  local e1 = o1 and o1:get_luaentity()
  if e1 then
    e1.waypoints = {vector.new(9, 1, 9)}
    e1.waypoint_index = 1
    e1.state = "CHASE"
    e1.target = vic
    e1.last_known = vic:get_pos()
    police_def.on_step(e1, 0.2)  -- Sicht + Distanz < 1.5 -> Verhaftung
    check("Return: Verhaftung im Chase schaltet auf RETURN",
      TagAgitator.captured.is_captured("returnvic") and e1.state == "RETURN",
      string.format("captured=%s state=%s",
        tostring(TagAgitator.captured.is_captured("returnvic")),
        tostring(e1.state)))
    police_def.on_step(e1, 0.2)  -- return_step: Rueckweg zum Wegpunkt
    local vel = o1.vel or {x=0, y=0, z=0}
    local mag = math.sqrt(vel.x ^ 2 + vel.z ^ 2)
    check("Return: return_step laeuft mit Patrouillen-Tempo zum Wegpunkt",
      e1.state == "RETURN" and math.abs(mag - patrol_speed) < 0.01
        and vel.x > 0 and vel.z > 0,
      string.format("state=%s vel=%.2f,%.2f mag=%.2f speed=%.2f",
        tostring(e1.state), vel.x, vel.z, mag, patrol_speed))
    o1:remove()
  else
    check("Return: Verhaftung im Chase schaltet auf RETURN", false, "kein Entity")
    check("Return: return_step laeuft mit Patrouillen-Tempo zum Wegpunkt",
      false, "kein Entity")
  end
  TagAgitator.captured.release(vic, "time")
  TagAgitator.config.spawn_pos = old_spawn
  players_list = {}
  players_by_name["returnvic"] = nil

  -- G2: Wegpunkt erreicht (Distanz < 1.0) -> zurueck zu PATROL.
  local o2 = minetest.add_entity({x=5, y=1, z=8.6}, "tag_agitator:police")
  local e2 = o2 and o2:get_luaentity()
  if e2 then
    e2.waypoints = {vector.new(5, 1, 9)}
    e2.waypoint_index = 1
    e2.state = "RETURN"
    police_def.on_step(e2, 0.2)
    check("Return: Wegpunkt erreicht -> zurueck zu PATROL",
      e2.state == "PATROL", tostring(e2.state))
    o2:remove()
  else
    check("Return: Wegpunkt erreicht -> zurueck zu PATROL", false, "kein Entity")
  end
  players_list = saved_players
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Dead-Code-Bereinigung: remove_near (ohne Produktions-Aufrufer) und
  -- get_staticdata (engine-tot bei static_save=false) sind entfernt.
  -- Uebrig bleibt der AKTIVE Staticdata-Pfad: der Spawn uebergibt
  -- "x,y,z" als drittes add_entity-Argument (agitator_npcs/init.lua),
  -- on_activate parst daraus home_origin. Der Test fuettert genau
  -- dieses Format literal (statt frueher per Roundtrip ueber das
  -- entfernte get_staticdata). Entity-Callbacks haengt der Stub nicht
  -- an das Entity, sondern ruft sie ueber die registrierte Def auf.
  local saved_objects_n = #objects_list
  local p4 = minetest.add_entity({x=9, y=1, z=9}, "agitator_npcs:passant",
    "10,1,10")
  local e4 = p4 and p4:get_luaentity()
  check("NPC: on_activate stellt home_origin aus Staticdata wieder her",
    e4 ~= nil and e4.home_origin ~= nil and e4.home_origin.x == 10
      and e4.home_origin.y == 1 and e4.home_origin.z == 10,
    tostring(e4 and e4.home_origin
      and (e4.home_origin.x .. "," .. e4.home_origin.y .. ","
        .. e4.home_origin.z) or "keiner"))
  -- Ohne Staticdata (frischer Spawn ohne Heimat-Angabe) faellt
  -- home_origin auf die Spawn-Position zurueck.
  local p5 = minetest.add_entity({x=4, y=1, z=4}, "agitator_npcs:passant")
  local e5 = p5 and p5:get_luaentity()
  check("NPC: on_activate ohne Staticdata nutzt Spawn-Position als Heimat",
    e5 ~= nil and e5.home_origin ~= nil and e5.home_origin.x == 4
      and e5.home_origin.z == 4,
    tostring(e5 and e5.home_origin
      and (e5.home_origin.x .. "," .. e5.home_origin.z) or "keiner"))
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Coverage Batch 3a: Polizei-Bewegung — check_path-Zweige (police.lua:
  -- Step-up "free" Z353, Wasser auf Fuss-Zelle Z356, Wasser unter dem Loch
  -- Z361, Wand auf Kopfhoehe Z365), move_towards-Fruehausstieg Z403,
  -- avoid_side-Wechsel Z418, Suche an der letzten Position (search_step)
  -- sowie RETURN ohne Wegpunkte Z688 und CHASE ohne Ziel Z624.
  -- Eigene Testwelt mit registriertem Wasser-Node; vm_last wird ersetzt
  -- (der nachfolgende Batch-1e-Block liest keine Nodes).
  local police_def = registered_entities["tag_agitator:police"]
  local saved_players = players_list
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  players_list = {}  -- keine Spieler: keine Sichtung, reine Bewegung
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  minetest.register_node("test:water",
    { walkable = false, liquidtype = "source" })
  local water = minetest.get_content_id("test:water")
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=0, y=0, z=0}, {x=30, y=5, z=12})
  local emin, emax = vm:get_emerged_area()
  local data = vm:get_data()
  local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
  local function set_cid(x, y, z, cid)
    data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
  end
  -- Szenario-Zellen: Cop steht bei (x,1,5), Ziel +Z, Frontzelle (x,1,6)
  set_cid(5, 1, 6, cobble)    -- 1: Stufe nur auf Fusshoehe (Kopf frei)
  set_cid(10, 1, 6, water)    -- 2: Wasser auf der Fuss-Zelle
  set_cid(15, 0, 6, water)    -- 3: Wasser unter dem Loch vor dem Cop
  set_cid(20, 2, 6, cobble)   -- 4: Wand nur auf Kopfhoehe
  set_cid(25, 1, 6, cobble)   -- 5: volle Wand front (Fuss + Kopf)
  set_cid(25, 2, 6, cobble)
  vm:set_data(data)
  vm:write_to_map()

  local function spawn_cop(x, z)
    local o = minetest.add_entity({x=x, y=1, z=z}, "tag_agitator:police")
    local e = o and o:get_luaentity()
    if e then
      e.waypoints = {vector.new(x, 1, z + 4)}
      e.waypoint_index = 1
      e.state = "PATROL"
      e.female = false
    end
    return o, e
  end
  local function trim_objects()
    for i = #objects_list, saved_objects_n + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
  end

  -- 1: Step-up — Fuss-Zelle begehbar, Kopf frei -> "free", geradeaus
  local o1, e1 = spawn_cop(5, 5)
  if e1 then
    police_def.on_step(e1, 0.2)
    local vel = o1.vel or {x=0, y=0, z=0}
    check("Police check_path: 1-Node-Stufe gilt als frei (Step-up)",
      math.abs(vel.z - patrol_speed) < 0.01 and math.abs(vel.x) < 0.01,
      string.format("vel=%.2f,%.2f speed=%.2f", vel.x, vel.z, patrol_speed))
  else
    check("Police check_path: 1-Node-Stufe gilt als frei (Step-up)",
      false, "kein Entity")
  end
  trim_objects()

  -- 2: Wasser auf der Fuss-Zelle -> blockiert, Ausweichen nach rechts (+X)
  local o2, e2 = spawn_cop(10, 5)
  if e2 then
    police_def.on_step(e2, 0.2)
    local vel = o2.vel or {x=0, y=0, z=0}
    check("Police check_path: Wasser auf Fuss-Zelle blockiert (Ausweichen)",
      math.abs(vel.x - patrol_speed) < 0.01 and math.abs(vel.z) < 0.01
        and e2.detour ~= nil,
      string.format("vel=%.2f,%.2f detour=%s", vel.x, vel.z,
        tostring(e2.detour)))
  else
    check("Police check_path: Wasser auf Fuss-Zelle blockiert (Ausweichen)",
      false, "kein Entity")
  end
  trim_objects()

  -- 3: Wasser unter dem Loch vor dem Cop -> blockiert, Ausweichen
  local o3, e3 = spawn_cop(15, 5)
  if e3 then
    police_def.on_step(e3, 0.2)
    local vel = o3.vel or {x=0, y=0, z=0}
    check("Police check_path: Wasser unter dem Loch blockiert (Ausweichen)",
      math.abs(vel.x - patrol_speed) < 0.01 and math.abs(vel.z) < 0.01,
      string.format("vel=%.2f,%.2f", vel.x, vel.z))
  else
    check("Police check_path: Wasser unter dem Loch blockiert (Ausweichen)",
      false, "kein Entity")
  end
  trim_objects()

  -- 4: Wand nur auf Kopfhoehe -> blockiert, Ausweichen
  local o4, e4 = spawn_cop(20, 5)
  if e4 then
    police_def.on_step(e4, 0.2)
    local vel = o4.vel or {x=0, y=0, z=0}
    check("Police check_path: Wand auf Kopfhoehe blockiert (Ausweichen)",
      math.abs(vel.x - patrol_speed) < 0.01 and math.abs(vel.z) < 0.01,
      string.format("vel=%.2f,%.2f", vel.x, vel.z))
  else
    check("Police check_path: Wand auf Kopfhoehe blockiert (Ausweichen)",
      false, "kein Entity")
  end
  trim_objects()

  -- 5: avoid_side-Wechsel bei erneutem Blockieren (blocked_cool laeuft)
  local o5, e5 = spawn_cop(25, 5)
  if e5 then
    e5.blocked_cool = 1.0
    e5.avoid_side = "left"
    police_def.on_step(e5, 0.2)
    local vel = o5.vel or {x=0, y=0, z=0}
    check("Police move_towards: blockierte Seite wechselt bei Cooldown",
      e5.avoid_side == "right" and math.abs(vel.x - patrol_speed) < 0.01,
      string.format("side=%s vel=%.2f,%.2f", tostring(e5.avoid_side),
        vel.x, vel.z))
  else
    check("Police move_towards: blockierte Seite wechselt bei Cooldown",
      false, "kein Entity")
  end
  trim_objects()

  -- 6: Suche an der letzten bekannten Position (search_step) mit
  -- Patrouillen-Tempo; danach Fruehausstieg bei erreichtem Suchziel.
  local o6, e6 = spawn_cop(8, 9)
  if e6 then
    e6.waypoints = nil
    e6.state = "CHASE"
    e6.target = nil
    e6.last_known = vector.new(8, 1, 10)  -- Distanz 1.0 <= SEARCH_STAND_DIST
    e6.lost_timer = 0
    e6.call_cd = 10
    police_def.on_step(e6, 0.2)
    local vel = o6.vel or {x=0, y=0, z=0}
    local mag = math.sqrt(vel.x ^ 2 + vel.z ^ 2)
    check("Police Suche: CHASE ohne Sicht sucht mit Patrouillen-Tempo",
      e6.searching == true and e6.search_target ~= nil
        and math.abs(mag - patrol_speed) < 0.01,
      string.format("searching=%s mag=%.2f patrol=%.2f",
        tostring(e6.searching), mag, patrol_speed))
    -- Suchziel auf die eigene Position legen -> Fruehausstieg (Dist < 0.1)
    -- nullt die Geschwindigkeit, ZielReach-<0.5 raeumt das Suchziel ab.
    e6.search_target = vector.new(8, 1, 9)
    e6.search_repick = 3.0
    o6.vel = {x=1, y=-5, z=1}
    police_def.on_step(e6, 0.2)
    local vel2 = o6.vel or {x=0, y=0, z=0}
    check("Police move_towards: Ziel erreicht (<0.1) nullt die Geschwindigkeit",
      math.abs(vel2.x) < 0.01 and math.abs(vel2.y + 1) < 0.01
        and math.abs(vel2.z) < 0.01,
      string.format("vel=%.2f,%.2f,%.2f", vel2.x, vel2.y, vel2.z))
    check("Police Suche: Suchziel erreicht -> neues Ziel wird gewaehlt",
      e6.search_target == nil and e6.search_repick == 0,
      string.format("target=%s repick=%s", tostring(e6.search_target),
        tostring(e6.search_repick)))
  else
    check("Police Suche: CHASE ohne Sicht sucht mit Patrouillen-Tempo",
      false, "kein Entity")
    check("Police move_towards: Ziel erreicht (<0.1) nullt die Geschwindigkeit",
      false, "kein Entity")
    check("Police Suche: Suchziel erreicht -> neues Ziel wird gewaehlt",
      false, "kein Entity")
  end
  trim_objects()

  -- 7: RETURN ohne Wegpunkte -> zurueck zu PATROL
  local o7, e7 = spawn_cop(8, 2)
  if e7 then
    e7.waypoints = nil
    e7.state = "RETURN"
    police_def.on_step(e7, 0.2)
    check("Police RETURN: ohne Wegpunkte zurueck zu PATROL",
      e7.state == "PATROL", tostring(e7.state))
  else
    check("Police RETURN: ohne Wegpunkte zurueck zu PATROL", false, "kein Entity")
  end
  trim_objects()

  -- 8: CHASE ohne Ziel und ohne letzte Position -> zurueck zu PATROL
  local o8, e8 = spawn_cop(8, 3)
  if e8 then
    e8.waypoints = nil
    e8.state = "CHASE"
    e8.target = nil
    e8.last_known = nil
    e8.lost_timer = 0
    police_def.on_step(e8, 0.2)
    check("Police CHASE: ohne Ziel und Last-known zurueck zu PATROL",
      e8.state == "PATROL", tostring(e8.state))
  else
    check("Police CHASE: ohne Ziel und Last-known zurueck zu PATROL",
      false, "kein Entity")
  end
  trim_objects()

  players_list = saved_players
  vm_last = saved_vm
end

do
  -- Coverage Batch 3b: Polizei-Hören/Blick (hear_sound, Look-Vorrang in
  -- on_step Z741, face_towards-Guard Z310, Winkel-Wrap Z301), cfg-Default
  -- Z98 und Hör-Radius 0 Z237, Verstaerkungsruf (Radius 0 Z895, Escalation
  -- Z901), Verhaftungs-Guards Z946/949/953, spawn-Warnungen Z994/Z999,
  -- Debug-Schicht Z703/Z769 und Sound-Warnung Z133.
  local police_def = registered_entities["tag_agitator:police"]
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
  local oh = minetest.add_entity({x=40, y=1, z=40}, "tag_agitator:police")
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
  local oc = minetest.add_entity({x=40, y=1, z=40}, "tag_agitator:police")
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
  local or_ = minetest.add_entity({x=-4960, y=1, z=-5000}, "tag_agitator:police")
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
  local oa = minetest.add_entity({x=40, y=1, z=44}, "tag_agitator:police")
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
  local od = minetest.add_entity({x=100, y=1, z=200}, "tag_agitator:police")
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
    if key == "tag_agitator.patrol_rect_size" then return "abc" end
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
    if key == "tag_agitator.police_patrol_speed" then return "abc" end
    return nil
  end
  local nlog2 = #log_lines
  TagAgitator.config.reload()
  check("Config get_float: ungueltiger Wert warnt und nutzt Default",
    TagAgitator.config.police_patrol_speed == 2.0
      and log_contains("Ungueltiger Wert", nlog2 + 1),
    string.format("value=%s", tostring(TagAgitator.config.police_patrol_speed)))

  minetest.settings.get = function(_, key)
    if key == "tag_agitator.enable_hud" then return "true" end
    return nil
  end
  TagAgitator.config.reload()
  local bool_true = TagAgitator.config.enable_hud
  minetest.settings.get = function(_, key)
    if key == "tag_agitator.enable_hud" then return "0" end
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

do
  -- Coverage Batch 4a: Maler (painter.lua) — Branch-Tiefe fuer das
  -- zweitschwaechste Modul (89 % Zeilen). Abgedeckt: find_path-Grenzen
  -- (Box-Groesse Z96, unerreichbares Ziel Z121), summon_near-Guards
  -- (kein Symbol Z433, Spawn-Fehler Z442, keine Route Z457 + Direktlauf
  -- Z366), Maler-Lebenszyklus (TIMEOUT-Uebermalung Z318, Rueckweg ohne
  -- Heimat Z275, Symbol weg Z292, Route-Neuberechnung bei Blockade Z341,
  -- erschoepfte Route Z354, beidseitig blockiert Z200) und die Config-
  -- Defaults (call_radius Z25, walk_speed Z33, paint_time Z41).
  -- Weisse Box wo noetig (Entity-Felder via get_luaentity), Welten als
  -- eigene VMs; vm_last und Config werden restauriert.
  local painter_def = registered_entities["tag_agitator:painter"]
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  local saved_call_radius = TagAgitator.config.painter_call_radius
  local saved_speed = TagAgitator.config.painter_speed
  local saved_paint_time = TagAgitator.config.painter_paint_time
  TagAgitator.graffiti.clear_all()

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end

  -- Welt mit Boden (y=0) und optional zusaetzlichen Wandzellen {x,y,z}.
  local function build_world(x0, z0, x1, z1, walls)
    local vm = minetest.get_voxel_manip({x=x0, y=0, z=z0}, {x=x1, y=4, z=z1})
    local emin, emax = vm:get_emerged_area()
    local data = vm:get_data()
    local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
    local function set_cid(x, y, z, cid)
      data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
    end
    for x = x0, x1 do
      for z = z0, z1 do
        set_cid(x, 0, z, cobble)
      end
    end
    for _, w in ipairs(walls or {}) do
      set_cid(w[1], w[2], w[3], cobble)
    end
    vm:set_data(data)
    vm:write_to_map()
  end

  local function wall2(walls, x, z)
    walls[#walls + 1] = {x, 1, z}
    walls[#walls + 1] = {x, 2, z}
  end

  local function put_symbol(key, x, y, z, dx, dz)
    TagAgitator.graffiti.clear_all()
    TagAgitator.graffiti.storage[key] = {
      pos = { x = x, y = y, z = z },
      dir = { x = dx, y = 0, z = dz },
    }
  end

  local function spawn_painter(key, x, y, z)
    local o = minetest.add_entity({x=x, y=y, z=z}, "tag_agitator:painter", key)
    return o, o and o:get_luaentity()
  end

  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end

  local function flat_dist(a, b)
    return vector.distance(vector.new(a.x, 0, a.z), vector.new(b.x, 0, b.z))
  end

  -- S1: find_path Box-Groessengrenze (Z95-96) mit Kontrollee (kleine Box ok)
  build_world(-5, -5, 105, 105)
  local far = TagAgitator.painter.find_path({x=0, y=1, z=0}, {x=100, y=1, z=100})
  local near = TagAgitator.painter.find_path({x=0, y=1, z=0}, {x=10, y=1, z=0})
  check("Maler find_path: Box > 80x80 liefert nil, kleine Box Route",
    far == nil and near ~= nil,
    string.format("far=%s near=%s", tostring(far), tostring(near ~= nil)))

  -- S2: find_path bei ummauertem Ziel (Z120-121) mit Kontrolle
  local walls2 = {}
  for _, c in ipairs({{209, 210}, {211, 210}, {210, 209}, {210, 211}}) do
    wall2(walls2, c[1], c[2])
  end
  build_world(195, 195, 225, 225, walls2)
  local blocked = TagAgitator.painter.find_path({x=200, y=1, z=200},
    {x=210, y=1, z=210})
  local open = TagAgitator.painter.find_path({x=200, y=1, z=200},
    {x=205, y=1, z=200})
  check("Maler find_path: ummauertes Ziel nicht erreichbar (nil)",
    blocked == nil and open ~= nil,
    string.format("blocked=%s open=%s", tostring(blocked), tostring(open ~= nil)))

  -- S3: summon_near ohne Symbol im Radius (Z432-433)
  TagAgitator.graffiti.clear_all()
  local r3 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  check("Maler summon_near: ohne Symbol im Radius false", r3 == false,
    tostring(r3))

  -- S4: summon_near bei Spawn-Fehler (Z439-443)
  build_world(270, 270, 330, 330)
  put_symbol("k4", 300, 1, 300, 1, 0)
  local old_add = minetest.add_entity
  minetest.add_entity = function() return nil end
  local r4 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  minetest.add_entity = old_add
  check("Maler summon_near: Spawn-Fehler raeumt Beauftragung ab",
    r4 == false and TagAgitator.painter.is_summoned("k4") == false,
    string.format("r=%s summoned=%s", tostring(r4),
      tostring(TagAgitator.painter.is_summoned("k4"))))

  -- S5: summon_near ohne Route -> Log + Direktlauf (Z456-460, Z365-366)
  local walls5 = {}
  for _, c in ipairs({{300, 300}, {302, 300}, {301, 299}, {301, 301}}) do
    wall2(walls5, c[1], c[2])
  end
  build_world(270, 270, 330, 330, walls5)
  put_symbol("k5", 300, 1, 300, 1, 0)
  local nlog5 = #log_lines
  local r5 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  local o5 = objects_list[#objects_list]
  local e5 = o5 and o5:get_luaentity()
  check("Maler summon_near: keine Route -> Log, route nil, summoned",
    r5 == true and log_contains("keine Route", nlog5 + 1)
      and e5 ~= nil and e5.route == nil
      and TagAgitator.painter.is_summoned("k5"),
    string.format("r=%s log=%s route=%s", tostring(r5),
      tostring(log_contains("keine Route", nlog5 + 1)),
      tostring(e5 and e5.route)))
  local t5 = vector.new(301, 1, 300)
  local d5a = flat_dist(o5:get_pos(), t5)
  painter_def.on_step(e5, 0.1)
  local d5b = flat_dist(o5:get_pos(), t5)
  check("Maler ohne Route: walk_step laeuft direkt aufs Ziel zu",
    d5b < d5a, string.format("d=%.2f -> %.2f", d5a, d5b))

  -- S6: TIMEOUT-Uebermalung aus der Entfernung (Z317-320)
  build_world(395, 395, 425, 425)
  put_symbol("k6", 410, 1, 410, 1, 0)
  local o6, e6 = spawn_painter("k6", 400, 1, 400)
  e6.age = 61
  local nlog6 = #log_lines
  painter_def.on_step(e6, 0.1)
  check("Maler TIMEOUT: uebertuencht aus der Entfernung, geht zurueck",
    TagAgitator.graffiti.storage["k6"] == nil and e6.leaving == true
      and log_contains("fertig, geht zurueck", nlog6 + 1),
    string.format("storage=%s leaving=%s log=%s",
      tostring(TagAgitator.graffiti.storage["k6"]), tostring(e6.leaving),
      tostring(log_contains("fertig, geht zurueck", nlog6 + 1))))

  -- S7: Rueckweg ohne Spawnpunkt -> entfernen (Z273-276)
  local o7, e7 = spawn_painter("k7", 400, 1, 400)
  e7.leaving = true
  e7.spawn_pos = nil
  e7.leave_age = 0
  painter_def.on_step(e7, 0.1)
  check("Maler Rueckweg: ohne Heimat entfernt er sich", o7.removed == true,
    tostring(o7.removed))

  -- S8: Symbol inzwischen weg -> Beauftragung aufloesen + entfernen (Z288-294)
  build_world(270, 270, 330, 330)
  put_symbol("k8", 300, 1, 300, 1, 0)
  local r8 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  local o8 = objects_list[#objects_list]
  local e8 = o8 and o8:get_luaentity()
  local summoned8 = TagAgitator.painter.is_summoned("k8")
  TagAgitator.graffiti.clear_all()
  painter_def.on_step(e8, 0.1)
  check("Maler: Symbol weg -> summoned aufgeloest, Entity entfernt",
    r8 == true and summoned8 and o8.removed == true
      and TagAgitator.painter.is_summoned("k8") == false,
    string.format("r=%s summoned=%s removed=%s now=%s", tostring(r8),
      tostring(summoned8), tostring(o8.removed),
      tostring(TagAgitator.painter.is_summoned("k8"))))

  -- S9: blockiert >= 3 s -> Route neu berechnen (Z338-344)
  build_world(470, 470, 530, 530)
  put_symbol("k9", 500, 1, 500, 1, 0)
  local r9 = TagAgitator.painter.summon_near({x=500, y=1, z=500})
  local o9 = objects_list[#objects_list]
  local e9 = o9 and o9:get_luaentity()
  -- Unbedingter Check (Review-Erkenntnis aus Refactoring PR painter_path:
  -- der aeltere Check "Maler: Route wird abgelaufen" laeuft nur
  -- `if painter and painter.route` und waere bei kaputter
  -- Route-Vorberechnung still uebersprungen worden):
  local route9_initial = e9 and e9.route
  check("Maler summon_near: Route bei Beauftragung vorausberechnet",
    r9 == true and route9_initial ~= nil and #route9_initial >= 1,
    string.format("r=%s route=%s", tostring(r9),
      tostring(route9_initial and #route9_initial)))
  e9.route = nil
  e9.blocked_time = 2.95
  e9.last_walk_pos = o9:get_pos()
  painter_def.on_step(e9, 0.1)
  check("Maler blockiert >= 3 s: Route neu berechnet",
    r9 == true and e9.blocked_time == 0 and e9.route ~= nil
      and e9.route_index == 1,
    string.format("r=%s blocked=%.2f route=%s idx=%s", tostring(r9),
      e9.blocked_time, tostring(e9.route ~= nil), tostring(e9.route_index)))

  -- S10: Route erschoepft -> direkt aufs Ziel (Z352-354)
  e9.route_index = 99
  local t9 = vector.new(501, 1, 500)
  local d9a = flat_dist(o9:get_pos(), t9)
  painter_def.on_step(e9, 0.1)
  local d9b = flat_dist(o9:get_pos(), t9)
  check("Maler Route erschoepft: walk_step direkt aufs Ziel", d9b < d9a,
    string.format("d=%.2f -> %.2f", d9a, d9b))

  -- S11: walk_step beidseitig blockiert -> Stand-Animation (Z186-201)
  build_world(595, 595, 615, 615, {{600, 1, 600}, {600, 2, 600}})
  put_symbol("k11", 600, 1, 610, 0, 1)
  local o11, e11 = spawn_painter("k11", 600, 1, 600)
  e11.anim_name = "walk"
  local p11a = o11:get_pos()
  painter_def.on_step(e11, 0.1)
  local p11b = o11:get_pos()
  check("Maler walk_step beidseitig blockiert: Stand, Position hält",
    e11.anim_name == "stand" and p11b.x == p11a.x and p11b.z == p11a.z,
    string.format("anim=%s pos=%.2f,%.2f -> %.2f,%.2f", tostring(e11.anim_name),
      p11a.x, p11a.z, p11b.x, p11b.z))

  -- S12a: paint_time Config-Default (Z38-44)
  build_world(695, 695, 715, 715)
  put_symbol("k12a", 705, 1, 705, 1, 0)
  local o12a, e12a = spawn_painter("k12a", 706, 1, 705)
  TagAgitator.config.painter_paint_time = 0
  painter_def.on_step(e12a, 0.1)
  TagAgitator.config.painter_paint_time = saved_paint_time
  check("Maler Config: paint_time 0 -> Default 20 s", e12a.painting == 20,
    tostring(e12a.painting))

  -- S12b: walk_speed Config-Default (Z30-36)
  build_world(695, 695, 715, 715)
  put_symbol("k12b", 705, 1, 705, 1, 0)
  local o12b, e12b = spawn_painter("k12b", 700, 1, 705)
  TagAgitator.config.painter_speed = 0
  local p12a = o12b:get_pos()
  painter_def.on_step(e12b, 0.1)
  local p12b = o12b:get_pos()
  TagAgitator.config.painter_speed = saved_speed
  local moved12 = flat_dist(p12a, p12b)
  check("Maler Config: speed 0 -> Default 1.6 (Schritt 0.16)",
    math.abs(moved12 - 0.16) < 0.001, string.format("moved=%.3f", moved12))

  -- S12c: call_radius Config-Default (Z22-28)
  build_world(770, 770, 830, 830)
  put_symbol("k12c", 800, 1, 800, 1, 0)
  TagAgitator.config.painter_call_radius = 0
  local r12c = TagAgitator.painter.summon_near({x=802.5, y=1, z=800})
  TagAgitator.config.painter_call_radius = saved_call_radius
  check("Maler Config: call_radius 0 -> Default 3.0 (Summon bei 2.5)",
    r12c == true and TagAgitator.painter.is_summoned("k12c"),
    string.format("r=%s summoned=%s", tostring(r12c),
      tostring(TagAgitator.painter.is_summoned("k12c"))))

  -- S13: summon_near ohne freien Spawnpunkt (Luft-Welt, kein Boden ->
  -- free_spot ueberall false) -> find_spawn_pos nil (Z410) + false (Z437)
  vm_last = nil
  put_symbol("k13", 300, 1, 300, 1, 0)
  local r13 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  check("Maler summon_near: kein Spawnpunkt (Luft) -> false",
    r13 == false and TagAgitator.painter.is_summoned("k13") == false,
    string.format("r=%s summoned=%s", tostring(r13),
      tostring(TagAgitator.painter.is_summoned("k13"))))

  -- S14: summon_near bei fehlendem Storage (Load-Order-Guard Z419)
  local saved_storage = TagAgitator.graffiti.storage
  TagAgitator.graffiti.storage = nil
  local r14 = TagAgitator.painter.summon_near({x=300, y=1, z=300})
  TagAgitator.graffiti.storage = saved_storage
  check("Maler summon_near: Storage nil -> false", r14 == false,
    tostring(r14))

  -- Aufraeumen
  for _, k in ipairs({"k4", "k5", "k6", "k7", "k8", "k9", "k11",
      "k12a", "k12b", "k12c", "k13"}) do
    TagAgitator.painter.clear_summon(k)
  end
  TagAgitator.graffiti.clear_all()
  TagAgitator.config.painter_call_radius = saved_call_radius
  TagAgitator.config.painter_speed = saved_speed
  TagAgitator.config.painter_paint_time = saved_paint_time
  vm_last = saved_vm
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Coverage Batch 4b: Passanten (agitator_npcs/init.lua) — Branch-Tiefe
  -- fuer das schwaechste Modul (82 % Zeilen). Abgedeckt: wander_target-
  -- Fallback bei komplett verbauter Umgebung (Z138-143), Ziel erreicht
  -- (Z293-295), Wand-Log + 90-Grad-Drehung + Eck-Erkennung (Z305-308,
  -- Z312-317), Stuck-Diagnose-Log (Z250-259), Stand-Animation bei
  -- stehendem Entity (Z331-338), Debug-Spawn-Log (Z179-182) und
  -- spawn_civilians-Guards (keine Strassenpunkte Z346-348, Basis-Fallback
  -- Z368-369). Weisse Box wo noetig; vm_last, Config und Monkey-Patches
  -- werden restauriert.
  local passant_def = registered_entities["agitator_npcs:passant"]
  local saved_objects_n = #objects_list
  local saved_vm = vm_last
  local saved_debug = TagAgitator.config.debug

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end

  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end

  -- VM mit optionalen Wandzellen; ohne floor-Parameter nur Wände.
  local function build_cells(x0, z0, x1, z1, cells)
    local vm = minetest.get_voxel_manip({x=x0, y=0, z=z0}, {x=x1, y=4, z=z1})
    local emin, emax = vm:get_emerged_area()
    local data = vm:get_data()
    local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
    for _, c in ipairs(cells) do
      data[(c[3] - emin.z) * W * H + (c[2] - emin.y) * W
        + (c[1] - emin.x) + 1] = cobble
    end
    vm:set_data(data)
    vm:write_to_map()
  end

  local function spawn_passant(x, y, z)
    local o = minetest.add_entity({x=x, y=y, z=z}, "agitator_npcs:passant")
    return o, o and o:get_luaentity()
  end

  -- fallback_log_timer (modul-lokal) auf 0 ziehen, damit der naechste
  -- Wander-Fallback wieder loggt: ein Scratch-Passant in Luft mit
  -- grossem dtime baut den Timer ab (Dort ist jedes Ziel frei).
  vm_last = nil
  local o_drain, e_drain = spawn_passant(900, 1, 900)
  passant_def.on_step(e_drain, 100)

  -- N1+N4: komplett verbaute 49x49-Umgebung (y=1,2 ueberall Wand).
  -- is_free_spot prueft nur Fuss/Kopf, kein Boden -> alles blockiert.
  local cells = {}
  for x = 176, 224 do
    for z = 176, 224 do
      cells[#cells + 1] = {x, 1, z}
      cells[#cells + 1] = {x, 2, z}
    end
  end
  build_cells(176, 176, 224, 224, cells)

  -- N1: wander_target-Fallback -> Log + Heimat als Ziel (Z138-143)
  local o1, e1 = spawn_passant(200, 1, 200)
  e1.check_timer = 999
  e1.stuck_timer = 0
  e1.target = nil
  local nlog1 = #log_lines
  passant_def.on_step(e1, 0.1)
  check("Passant Wander-Fallback: verbaut -> Log + Heimat-Ziel",
    log_contains("kein freies Wanderziel", nlog1 + 1)
      and e1.target ~= nil and e1.target.x == 200 and e1.target.z == 200,
    string.format("log=%s target=%s",
      tostring(log_contains("kein freies Wanderziel", nlog1 + 1)),
      tostring(e1.target)))

  -- N4: Ecke -> gedrehte Seite auch zu -> neues Wanderziel (Z314-315)
  local o4, e4 = spawn_passant(200, 1, 200)
  e4.check_timer = 999
  e4.stuck_timer = 0
  e4.block_log_timer = 999
  e4.target = {x = 200, y = 1, z = 206}
  passant_def.on_step(e4, 0.1)
  check("Passant Ecke: Front und Seite zu -> Wanderziel Heimat",
    e4.target ~= nil and e4.target.x == 200 and e4.target.z == 200,
    string.format("target=%s", tostring(e4.target)))

  -- N3: Wand vorn -> Debug-Log, Drehung, Seitliche frei -> Ziel seitlich
  build_cells(1995, 1995, 2010, 2010, {{2000, 1, 2001}, {2000, 2, 2001}})
  local o3, e3 = spawn_passant(2000, 1, 2000)
  e3.check_timer = 999
  e3.stuck_timer = 0
  e3.block_log_timer = 0
  e3.target = {x = 2000, y = 1, z = 2006}
  TagAgitator.config.debug = true
  local nlog3 = #log_lines
  passant_def.on_step(e3, 0.1)
  TagAgitator.config.debug = saved_debug
  check("Passant Wand: Block-Log + 90-Grad-Drehung + neues Seitenziel",
    log_contains("blockiert bei", nlog3 + 1)
      and e3.target ~= nil and e3.target.x == 2006 and e3.target.z == 2000,
    string.format("log=%s target=%s",
      tostring(log_contains("blockiert bei", nlog3 + 1)),
      tostring(e3.target)))

  -- Ab hier Luft-Welt (vm_last = nil): is_free_spot ueberall true.
  vm_last = nil

  -- N2: Ziel erreicht (dist < 0.5) -> neues Wanderziel (Z293-295)
  local o2, e2 = spawn_passant(300, 1, 300)
  e2.check_timer = 999
  e2.stuck_timer = 0
  e2.target = {x = 300.3, y = 1, z = 300}
  passant_def.on_step(e2, 0.1)
  check("Passant Ziel erreicht: neues ganzzahliges Wanderziel",
    e2.target ~= nil and e2.target.x == math.floor(e2.target.x)
      and e2.target.z == math.floor(e2.target.z)
      and not (e2.target.x == 300.3 and e2.target.z == 300),
    string.format("target=%s", tostring(e2.target)))

  -- N5: Stuck-Diagnose-Log (Z250-259)
  local o5, e5 = spawn_passant(400, 1, 400)
  e5.check_timer = 999
  e5.stuck_timer = 1.5
  e5.stuck_anchor = {x = 400, y = 1, z = 400}
  e5.still_log_timer = 0
  e5.target = {x = 410, y = 1, z = 400}
  TagAgitator.config.debug = true
  local nlog5 = #log_lines
  passant_def.on_step(e5, 0.1)
  TagAgitator.config.debug = saved_debug
  check("Passant Stuck: Diagnose-Log 'bewegt sich nicht'",
    log_contains("bewegt sich nicht", nlog5 + 1),
    tostring(log_contains("bewegt sich nicht", nlog5 + 1)))

  -- N6: alte Velocity 0 -> Stand-Animation (Z331-338)
  local o6, e6 = spawn_passant(500, 1, 500)
  e6.check_timer = 999
  e6.stuck_timer = 0
  e6.target = {x = 510, y = 1, z = 500}
  e6.anim = "walk"
  o6:set_velocity({x = 0, y = 0, z = 0})
  passant_def.on_step(e6, 0.1)
  check("Passant Animation: stehend -> anim 'stand'", e6.anim == "stand",
    tostring(e6.anim))

  -- N7: Debug-Spawn-Log (Z179-182)
  TagAgitator.config.debug = true
  local nlog7 = #log_lines
  local o7, e7 = spawn_passant(600, 1, 600)
  TagAgitator.config.debug = saved_debug
  check("Passant Spawn: Debug-Log 'Passant gespawnt bei'",
    log_contains("Passant gespawnt bei", nlog7 + 1),
    tostring(log_contains("Passant gespawnt bei", nlog7 + 1)))

  -- N8: spawn_civilians ohne Strassenpunkte (Z346-348)
  local old_civ = agitator_mapgen.civilian_spawns
  agitator_mapgen.civilian_spawns = function() return {} end
  local nlog8 = #log_lines
  local n8 = agitator_npcs.spawn_civilians(1, 3)
  agitator_mapgen.civilian_spawns = old_civ
  check("Passant spawn_civilians: keine Punkte -> 0 + Warnung",
    n8 == 0 and log_contains("keine Strassenpunkte", nlog8 + 1),
    string.format("n=%s log=%s", tostring(n8),
      tostring(log_contains("keine Strassenpunkte", nlog8 + 1))))

  -- N9: spawn_civilians Basis-Fallback (Z368-369): alle 8 Zufalls-
  -- kandidaten blockiert (math.random gepatcht auf +6/+6), Basis frei.
  local rows9 = {}
  for z = 0, 14 do
    local row = {}
    for x = 0, 14 do
      row[x + 1] = (x == 7 and z == 7) and "N" or "."
    end
    rows9[z + 1] = table.concat(row)
  end
  agitator_mapgen.LEVELS[98] = {
    map = {w = 15, h = 15, meta = {}, rows = rows9}}
  local origin9 = agitator_mapgen.level_origin(98)
  local base9 = agitator_mapgen.civilian_spawns(98)[1]
  local cells9 = {}
  for x = 0, 14 do
    for z = 0, 14 do
      cells9[#cells9 + 1] = {origin9.x + x, 0, origin9.z + z}
    end
  end
  cells9[#cells9 + 1] = {base9.x + 6, 1, base9.z + 6}
  cells9[#cells9 + 1] = {base9.x + 6, 2, base9.z + 6}
  local saved_vm9 = vm_last
  build_cells(origin9.x - 1, origin9.z - 1,
    origin9.x + 15, origin9.z + 15, cells9)
  local old_random = math.random
  math.random = function(a, b)
    if b ~= nil then
      if a == -6 and b == 6 then return 6 end
      return old_random(a, b)
    elseif a ~= nil then
      return old_random(a)
    else
      return old_random()
    end
  end
  local n9 = agitator_npcs.spawn_civilians(98, 1)
  math.random = old_random
  local o9 = objects_list[#objects_list]
  local p9 = o9 and o9:get_pos()
  check("Passant spawn_civilians: Kandidaten zu -> Spawn auf Basis",
    n9 == 1 and p9 ~= nil and p9.x == base9.x and p9.y == base9.y
      and p9.z == base9.z,
    string.format("n=%s pos=%s", tostring(n9), tostring(p9)))
  agitator_mapgen.LEVELS[98] = nil
  agitator_npcs.wander.reset_navigation(98)
  vm_last = saved_vm9

  -- N10: has_graffiti_near bei Storage nil -> false, happy bleibt false
  local o10, e10 = spawn_passant(650, 1, 650)
  e10.check_timer = 0.05
  e10.stuck_timer = 0
  e10.target = {x = 660, y = 1, z = 650}
  local saved_storage10 = TagAgitator.graffiti.storage
  TagAgitator.graffiti.storage = nil
  passant_def.on_step(e10, 0.1)
  TagAgitator.graffiti.storage = saved_storage10
  check("Passant Graffiti-Prädikat: Storage nil -> false, happy false",
    e10.happy == false, tostring(e10.happy))

  -- Aufraeumen
  TagAgitator.config.debug = saved_debug
  vm_last = saved_vm
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
end

do
  -- Coverage Batch 5a: agitator_core/init.lua — Chatcommands
  -- (start/restart/status/Usage-Fallthrough), Level-Menue (Nicht-Level-
  -- Guard, sel-Reset, Daemmerung-Label, Mindestspieler-Label,
  -- Fallthrough), Gender-Dialog-Guard, reset_player_anim-Guard und
  -- update_hud-Guard. Weisse Box fuer level.running/current_level/
  -- LEVELS-Eintraege/start_level; alles wird restauriert.
  -- Nicht abgedeckt (dokumentiert im PR): spawn_cops-Routenfallback
  -- (Z242-248, nur via kompletter Levelbau mit unberechenbarer Route)
  -- und play_win_sound ohne Kandidaten (Z371, Load-Zeit-Zustand).
  -- update_hud-Guard (Z73) ist defensiv unerreichbar: Der Core-
  -- Globalstep returnt bei stehendem Level VOR dem update_hud-
  -- Aufruf (Z470), Build-Callback und Join pruefen running vorab.
  local cmd = registered_chatcommands["agitator"]
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_symbols = agitator.level.symbols
  local saved_time_left = agitator.level.time_left
  local saved_lang = player_lang["urs"]
  local saved_plist_n = #players_list

  -- 1) Chatcommand start ohne Zahl (Z904-906)
  local ok1, msg1 = cmd.func("urs", "start xyz")
  check("Core Chatcommand: start ohne Zahl -> Benutzung",
    ok1 == false and msg1:find("Benutzung", 1, true) ~= nil, tostring(msg1))

  -- 3) start mit Zahl (Z908-909) + restart (Z912-914), start_level gestubbt
  local old_start = agitator.start_level
  local started = {}
  agitator.start_level = function(n)
    started[#started + 1] = n
    return true
  end
  local ok2, msg2 = cmd.func("urs", "start 2")
  local ok3, msg3 = cmd.func("urs", "restart")
  agitator.start_level = old_start
  check("Core Chatcommand: start 2 ruft start_level(2) + Baumeldung",
    ok2 == true and started[1] == 2
      and msg2:find("Level 2 wird gebaut", 1, true) ~= nil,
    string.format("ok=%s n=%s msg=%s", tostring(ok2), tostring(started[1]),
      tostring(msg2)))
  check("Core Chatcommand: restart baut aktuelles Level neu",
    ok3 == true and started[2] == (saved_level or 1)
      and msg3:find("neu gebaut", 1, true) ~= nil,
    string.format("ok=%s n=%s msg=%s", tostring(ok3), tostring(started[2]),
      tostring(msg3)))

  -- 4) status ohne laufendes Level (Z956-961) inkl. Client-Sprache
  agitator.level.running = false
  player_lang["urs"] = "fr"
  local ok4, msg4 = cmd.func("urs", "status")
  agitator.level.running = saved_running
  player_lang["urs"] = saved_lang
  check("Core Chatcommand: status ohne Level + Client-Sprache",
    ok4 == true and msg4:find("Kein Level aktiv", 1, true) ~= nil
      and msg4:find("Client-Sprache: fr", 1, true) ~= nil, tostring(msg4))

  -- 5) status mit laufendem Level (Z963-966)
  agitator.level.running = true
  agitator.current_level = 2
  agitator.level.symbols = 7
  agitator.level.time_left = 95
  local ok5, msg5 = cmd.func("urs", "status")
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
  agitator.level.time_left = saved_time_left
  check("Core Chatcommand: status mit Level (Symbole/Zeit/Sprache)",
    ok5 == true and msg5:find("Symbole 7", 1, true) ~= nil
      and msg5:find("Zeit 95s", 1, true) ~= nil
      and msg5:find("Client-Sprache", 1, true) ~= nil, tostring(msg5))

  -- 6) unbekannter Subcommand -> Usage (Z968)
  local ok6, msg6 = cmd.func("urs", "quark")
  check("Core Chatcommand: unbekannter Sub -> Benutzung",
    ok6 == false and msg6:find("Benutzung", 1, true) ~= nil, tostring(msg6))

  -- 7) Level-Menue ohne Level (Z798)
  local old_levels = agitator_mapgen.LEVELS
  agitator_mapgen.LEVELS = {}
  local menu_none = agitator.show_level_menu("menu5")
  agitator_mapgen.LEVELS = old_levels
  check("Core Level-Menue: ohne Level false", menu_none == false,
    tostring(menu_none))

  -- 8) sel-Reset (Z802) + Daemmerung-Label (Z781) + Mindestspieler-Label
  -- (Z791-792) am Level-Menue
  local p_menu = make_player("menu5b", {x=71, y=1, z=71})
  players_by_name["menu5b"] = p_menu
  agitator.current_level = 99
  shown_formspecs = {}
  agitator.show_level_menu("menu5b")
  local spec_reset = shown_formspecs[#shown_formspecs]
  agitator.current_level = 1
  local cfg1 = agitator_mapgen.LEVELS[1]
  local saved_tageszeit = cfg1.tageszeit
  local saved_pmax = cfg1.players_max
  cfg1.tageszeit = 0.25
  cfg1.players_max = 0
  shown_formspecs = {}
  agitator.show_level_menu("menu5b")
  local spec_labels = shown_formspecs[#shown_formspecs]
  cfg1.tageszeit = saved_tageszeit
  cfg1.players_max = saved_pmax
  agitator.current_level = saved_level
  players_by_name["menu5b"] = nil
  check("Core Level-Menue: sel ausserhalb Range -> Level 1",
    spec_reset ~= nil
      and spec_reset.spec:find("minimap_level1", 1, true) ~= nil,
    tostring(spec_reset and spec_reset.spec:sub(1, 160)))
  check("Core Level-Menue: Daemmerung-Label (tageszeit 0.25)",
    spec_labels ~= nil
      and spec_labels.spec:find("Tageszeit: Daemmerung", 1, true) ~= nil,
    tostring(spec_labels and spec_labels.spec:sub(1, 160)))
  check("Core Level-Menue: players_max 0 -> Mindestspieler-Label",
    spec_labels ~= nil
      and spec_labels.spec:find("mindestens", 1, true) ~= nil,
    tostring(spec_labels and spec_labels.spec:sub(1, 160)))

  -- 9) Gender-Dialog ohne Geschlechtsfeld (Z632)
  local p_g = make_player("gender5", {x=70, y=1, z=70})
  players_by_name["gender5"] = p_g
  local any_true = false
  for _, f in ipairs(registered_on_receive) do
    if f(p_g, "agitator:gender", {}) == true then any_true = true end
  end
  players_by_name["gender5"] = nil
  check("Core Gender-Dialog: ohne Geschlecht frueher Return, kein Meta",
    any_true and p_g:get_meta():get_string("agitator_gender") == "",
    string.format("ret=%s meta=%s", tostring(any_true),
      p_g:get_meta():get_string("agitator_gender")))

  -- 10) Level-Menue Fallthrough bei leeren Feldern (Z878)
  local p_m2 = make_player("menu5c", {x=71, y=1, z=71})
  players_by_name["menu5c"] = p_m2
  local any_true2 = false
  for _, f in ipairs(registered_on_receive) do
    if f(p_m2, "agitator:levels", {}) == true then any_true2 = true end
  end
  players_by_name["menu5c"] = nil
  check("Core Level-Menue: leere Felder -> Fallthrough return true",
    any_true2, tostring(any_true2))

  -- 11) reset_player_anim-Guard (Z564)
  local ok_anim1 = pcall(function() agitator.reset_player_anim(nil) end)
  local ok_anim2 = pcall(function()
    agitator.reset_player_anim({is_player = function() return false end})
  end)
  check("Core reset_player_anim: Guard ohne Spieler", ok_anim1 and ok_anim2,
    string.format("%s/%s", tostring(ok_anim1), tostring(ok_anim2)))

  -- Sicherheitsrestore
  agitator.level.running = saved_running
  agitator.current_level = saved_level
  agitator.level.symbols = saved_symbols
  agitator.level.time_left = saved_time_left
  player_lang["urs"] = saved_lang
  while #players_list > saved_plist_n do
    players_list[#players_list] = nil
  end
end

do
  local saved_levels = agitator_mapgen.LEVELS
  agitator_mapgen.LEVELS = {}
  local empty_ok, empty_msg = agitator.show_level_menu("issue124")
  local empty_cmd_ok, empty_cmd_msg =
    registered_chatcommands["agitator"].func("issue124", "menu")
  agitator_mapgen.LEVELS = saved_levels
  check("Issue #124: leeres Level-Menue meldet erklaerenden Text",
    empty_ok == false and empty_cmd_ok == false
      and type(empty_msg) == "string"
      and empty_msg:find("Keine Level", 1, true) ~= nil
      and empty_cmd_msg == empty_msg,
    string.format("direct=%s/%s cmd=%s/%s", tostring(empty_ok),
      tostring(empty_msg), tostring(empty_cmd_ok), tostring(empty_cmd_msg)))

  local saved_current = agitator.current_level
  local saved_11 = agitator_mapgen.LEVELS[11]
  local saved_forms = shown_formspecs
  agitator_mapgen.LEVELS[11] = {
    time_limit=300.5, required_symbols=1, cops=0, civilians=0,
    players_min=1, players_max=0, tageszeit=0.5,
  }
  agitator.current_level = 11
  shown_formspecs = {}
  local menu_ok, menu_err = pcall(function()
    agitator.show_level_menu("issue124")
  end)
  local menu_spec = shown_formspecs[#shown_formspecs]
  agitator.current_level = saved_current
  agitator_mapgen.LEVELS[11] = saved_11
  shown_formspecs = saved_forms
  check("Issue #124: Menue formatiert Bruchsekunden ohne Fehler",
    menu_ok and menu_spec ~= nil
      and menu_spec.spec:find("Zeit: 5:00", 1, true) ~= nil,
    string.format("ok=%s err=%s spec=%s", tostring(menu_ok),
      tostring(menu_err), tostring(menu_spec and menu_spec.spec)))

  local saved_build = agitator_mapgen.build_level
  local saved_97 = agitator_mapgen.LEVELS[97]
  local saved_cop_spawns = agitator_mapgen.cop_spawns
  local saved_civilians = agitator_npcs.spawn_civilians
  local saved_clear = TagAgitator.graffiti.clear_all
  local saved_reset_chases = TagAgitator.police.reset_chases
  local saved_release = TagAgitator.captured
    and TagAgitator.captured.release_all
  local saved_grass = agitator.reset_grass_alarms
  local saved_players = players_list
  local saved_chat = chat_lines
  local saved_config_spawn = TagAgitator.config.spawn_pos
  local saved_state = {}
  for k, v in pairs(agitator.level) do saved_state[k] = v end

  agitator_mapgen.LEVELS[97] = {
    time_limit=300.5, required_symbols=1, cops=0, civilians=0,
    players_min=0, players_max=0,
  }
  agitator.current_level = nil
  players_list = {}
  chat_lines = {}
  agitator_mapgen.build_level = function(_, on_done)
    on_done(vector.new(0, 1, 0))
  end
  agitator_mapgen.cop_spawns = function() return {} end
  agitator_npcs.spawn_civilians = function() end
  TagAgitator.graffiti.clear_all = function() end
  TagAgitator.police.reset_chases = function() end
  if TagAgitator.captured then
    TagAgitator.captured.release_all = function() end
  end
  agitator.reset_grass_alarms = function() end

  local start_ok, start_err = pcall(agitator.start_level, 97)
  local start_time_left = agitator.level.time_left
  local start_message = ""
  for _, line in ipairs(chat_lines) do
    if line:find("Level 97", 1, true) then start_message = line end
  end

  agitator_mapgen.build_level = saved_build
  agitator_mapgen.cop_spawns = saved_cop_spawns
  agitator_npcs.spawn_civilians = saved_civilians
  TagAgitator.graffiti.clear_all = saved_clear
  TagAgitator.police.reset_chases = saved_reset_chases
  if TagAgitator.captured then
    TagAgitator.captured.release_all = saved_release
  end
  agitator.reset_grass_alarms = saved_grass
  players_list = saved_players
  chat_lines = saved_chat
  TagAgitator.config.spawn_pos = saved_config_spawn
  agitator_mapgen.LEVELS[97] = saved_97
  agitator.current_level = saved_current
  for k in pairs(agitator.level) do agitator.level[k] = nil end
  for k, v in pairs(saved_state) do agitator.level[k] = v end

  check("Issue #124: Levelstart formatiert Bruchsekunden ohne Fehler",
    start_ok == true and start_time_left == 300.5
      and start_message:find("5:00", 1, true) ~= nil,
    string.format("ok=%s err=%s time=%s msg=%s", tostring(start_ok),
      tostring(start_err), tostring(start_time_left), start_message))
end

do
  local target = "issue121_chase"
  local registry
  local index = 1
  while true do
    local upname, value = debug.getupvalue(
      TagAgitator.police.chase_end, index)
    if not upname then break end
    if upname == "chasers" then
      registry = value
      break
    end
    index = index + 1
  end
  local previous = registry and registry[target]
  local one_left, removed, still_chased = false, false, false
  if registry then
    TagAgitator.police.chase_begin(target)
    TagAgitator.police.chase_begin(target)
    TagAgitator.police.chase_end(target)
    one_left = registry[target] == 1
      and TagAgitator.police.is_chased(target)
    TagAgitator.police.chase_end(target)
    removed = registry[target] == nil
    still_chased = TagAgitator.police.is_chased(target)
    registry[target] = previous
  end
  check("Issue #121: chasers loescht die letzte Verfolgung",
    registry ~= nil and one_left and removed and not still_chased,
    string.format("registry=%s one_left=%s removed=%s chased=%s",
      tostring(registry ~= nil), tostring(one_left), tostring(removed),
      tostring(still_chased)))

  local leave_player = make_player("issue121_leave", {x=0, y=1, z=0})
  local leave_name = leave_player:get_player_name()
  local previous_cooldown = TagAgitator.graffiti.cooldowns[leave_name]
  local previous_active = TagAgitator.graffiti.active[leave_name]
  TagAgitator.graffiti.cooldowns[leave_name] = 123.0
  TagAgitator.graffiti.active[leave_name] = nil
  local leaves_ok, leave_err = true, nil
  for _, callback in ipairs(registered_on_leave) do
    local ok, err = pcall(callback, leave_player)
    if not ok then
      leaves_ok = false
      leave_err = err
    end
  end
  local remaining = TagAgitator.graffiti.cooldowns[leave_name]
  TagAgitator.graffiti.cooldowns[leave_name] = previous_cooldown
  TagAgitator.graffiti.active[leave_name] = previous_active
  check("Issue #121: Logout loescht Cooldown ohne aktiven Spruehjob",
    leaves_ok and remaining == nil,
    string.format("ok=%s err=%s remaining=%s", tostring(leaves_ok),
      tostring(leave_err), tostring(remaining)))
end

do
  -- Coverage Batch 5b: captured.lua — Config-Defaults (captured_time/
  -- symbol_radius/wander_speed bei 0), start/release/reapply-Guards,
  -- reapply-Meta-Clear, near_symbol bei Storage nil, Symbol-Frei-
  -- schaltung mit Default-Radius, Wander-Schritt mit Default-Speed
  -- und Cop-KI: Suspicion-Lost-Ruecksetzung (Z506-514), Chase ohne
  -- Ziel (Z538-539), airborne-blockiert-Schritt (Z334).
  -- Eigene VM-Welt weit abseits (x/z 1950..2050), players_list wird
  -- fuer die Dauer des Blocks isoliert; alles wird restauriert.
  -- Nicht abgedeckt (dokumentiert im PR): wander_step dir<0.01 (Z221,
  -- unerreichbar: Ziel <0.6 wird ersetzt, pick_target >= 3 entfernt),
  -- cop_sound ohne Datei (Z269, alle vier Sounddateien vorhanden),
  -- cop_set_target gleicher Name (Z398, alle drei Aufrufstellen
  -- pruefen die Ungleichheit vorab).
  local cap = TagAgitator.captured
  local saved_plist = players_list
  local saved_vm = vm_last
  local saved_ct = TagAgitator.config.captured_time
  local saved_cr = TagAgitator.config.captured_symbol_radius
  local saved_cs = TagAgitator.config.captured_speed
  players_list = {}

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end

  -- Welt mit Boden y=0 und optional zusaetzlichen Zellen {x,y,z}
  local function build_world(x0, z0, x1, z1, cells)
    local vm = minetest.get_voxel_manip({x=x0, y=0, z=z0}, {x=x1, y=5, z=z1})
    local emin, emax = vm:get_emerged_area()
    local data = vm:get_data()
    local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
    local function set_cid(x, y, z, cid)
      data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
    end
    for x = x0, x1 do
      for z = z0, z1 do
        set_cid(x, 0, z, cobble)
      end
    end
    for _, c in ipairs(cells or {}) do
      set_cid(c[1], c[2], c[3], cobble)
    end
    vm:set_data(data)
    vm:write_to_map()
  end

  local function add_player(name, x, y, z)
    local pl = make_player(name, {x=x, y=y, z=z})
    players_by_name[name] = pl
    players_list[#players_list + 1] = pl
    return pl
  end

  local function run_steps(n, dtime)
    for _ = 1, n do
      for _, gs in ipairs(registered_globalsteps) do gs(dtime) end
    end
  end

  build_world(1950, 1950, 2050, 2050)

  -- 1) start-Guards (Z580/584) + release-Guards (Z641)
  local r_nil = cap.start(nil)
  local p5g = add_player("cap5g", 2000, 1, 2000)
  local r_first = cap.start(p5g)
  local r_second = cap.start(p5g)
  local rel_nil = cap.release(nil)
  local rel_ok = cap.release(p5g)
  check("Captured start/release: Guards (nil, doppelt, release nil)",
    r_nil == false and r_first == true and r_second == false
      and rel_nil == false and rel_ok == true,
    string.format("%s/%s/%s/%s/%s", tostring(r_nil), tostring(r_first),
      tostring(r_second), tostring(rel_nil), tostring(rel_ok)))
  players_by_name["cap5g"] = nil
  players_list[#players_list] = nil

  -- 2) captured_time-Default (Z56): Config 0 -> 180 s
  TagAgitator.config.captured_time = 0
  local p5t = add_player("cap5t", 2000, 1, 2000)
  cap.start(p5t)
  local dur5t = cap.debug_state("cap5t")
  TagAgitator.config.captured_time = saved_ct
  check("Captured Config: captured_time 0 -> Default 180 s",
    dur5t ~= nil and dur5t.duration == 180,
    tostring(dur5t and dur5t.duration))
  cap.release(p5t)
  players_by_name["cap5t"] = nil
  players_list[#players_list] = nil

  -- 3) reapply-Guard (Z691) + Meta-Clear (Z727-728)
  local ok_reapply = pcall(function() cap.reapply(nil) end)
  local p5r = add_player("cap5r", 2000, 1, 2000)
  p5r:get_meta():set_string("tag_agitator_captured", "999")
  p5r:get_meta():set_string("tag_agitator_captured_mode", "passant")
  cap.reapply(p5r)
  local meta_raw = p5r:get_meta():get_string("tag_agitator_captured")
  local meta_mode = p5r:get_meta():get_string("tag_agitator_captured_mode")
  check("Captured reapply: Guard nil + Meta-Clear ohne Zustand",
    ok_reapply and meta_raw == "" and meta_mode == "",
    string.format("ok=%s raw=%s mode=%s", tostring(ok_reapply),
      tostring(meta_raw), tostring(meta_mode)))
  players_by_name["cap5r"] = nil
  players_list[#players_list] = nil

  -- 4) near_symbol bei Storage nil (Z141): kein Release, kein Fehler.
  -- Weisse Box: storage ist in Produktion nie nil (graffiti.load()
  -- haelt die Initial-{} auch bei Lesefehlern), der Guard ist
  -- Defensiv. respawn_all iteriert unguarded ueber storage und wuerde
  -- im selben Globalstep-Rundlauf crashen - waehrend des Fensters
  -- gestubbt (im PR dokumentiert).
  local p5n = add_player("cap5n", 2000, 1, 2000)
  cap.start(p5n)
  local saved_storage = TagAgitator.graffiti.storage
  local old_respawn = TagAgitator.graffiti.respawn_all
  TagAgitator.graffiti.respawn_all = function() end
  TagAgitator.graffiti.storage = nil
  local ok_storage = pcall(function() run_steps(8, 0.1) end)
  TagAgitator.graffiti.storage = saved_storage
  TagAgitator.graffiti.respawn_all = old_respawn
  local still5n = cap.is_captured("cap5n")
  check("Captured near_symbol: Storage nil -> kein Release, kein Fehler",
    ok_storage and still5n == true,
    string.format("ok=%s captured=%s", tostring(ok_storage), tostring(still5n)))
  cap.release(p5n)
  players_by_name["cap5n"] = nil
  players_list[#players_list] = nil

  -- 5) symbol_radius-Default (Z64): Config 0 -> 3.0, Symbol bei 2.5
  -- befreit den Passanten
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.storage["k5s"] = {
    pos = {x = 2002.5, y = 0.5, z = 2000},
    dir = {x = 1, y = 0, z = 0},
  }
  TagAgitator.config.captured_symbol_radius = 0
  local p5s = add_player("cap5s", 2000, 1, 2000)
  cap.start(p5s)
  run_steps(10, 0.1)
  TagAgitator.config.captured_symbol_radius = saved_cr
  local freed5s = cap.is_captured("cap5s") == false
  check("Captured Config: symbol_radius 0 -> Default 3.0 (Symbol bei 2.5 befreit)",
    freed5s, tostring(cap.is_captured("cap5s")))
  TagAgitator.graffiti.clear_all()
  players_by_name["cap5s"] = nil
  players_list[#players_list] = nil

  -- 6) wander_speed-Default (Z72): Config 0 -> 1.2, Schritt 0.12
  TagAgitator.config.captured_speed = 0
  local p5w = add_player("cap5w", 2000, 1, 2000)
  cap.start(p5w)
  local st5w = cap.debug_state("cap5w")
  st5w.target = {x = 2005, y = 0.5, z = 2000}
  st5w.target_age = 0
  local wx0 = p5w:get_pos().x
  run_steps(1, 0.1)
  local moved5w = math.abs(p5w:get_pos().x - wx0)
  TagAgitator.config.captured_speed = saved_cs
  check("Captured Config: captured_speed 0 -> Default 1.2 (Schritt 0.12)",
    math.abs(moved5w - 0.12) < 0.001, string.format("moved=%.4f", moved5w))
  cap.release(p5w)
  players_by_name["cap5w"] = nil
  players_list[#players_list] = nil

  -- 7) Cop-KI Suspicion-Lost (Z506-514): Opfer sichtbar -> Verdacht,
  -- dann hinter den Cop teleportiert -> nach 2 s zurueck zu Patrol.
  -- Hermetisch gehärtet (Issue #85): Das Opfer kommt 20 Nodes hinter den
  -- Cop — ausserhalb der Sichtweite (15), egal wohin der Cop sich durch
  -- die deterministische Zufallssequenz danach dreht. Vor der Haertung kippte
  -- der Check, sobald eine Code-Aenderung die Sequenz verschob und der Cop
  -- das nur 4 Nodes entfernte Opfer beim Umdrehen wieder sah.
  local c5s = add_player("cop5s", 2000, 1, 2000)
  local v5s = add_player("vic5s", 2000, 1, 2004)
  v5s:set_hp(20)
  cap.start(c5s, nil, "cop")
  run_steps(6, 0.1)
  local ai5s = cap.debug_state("cop5s").ai
  local state_susp = ai5s and ai5s.state
  v5s:set_pos({x = 2000, y = 0.5, z = 1980})
  run_steps(25, 0.1)
  local ai5s_nach = cap.debug_state("cop5s").ai
  check("Cop-KI: Verdacht verloren -> Patrol, Ziel aufgeloest (Z506-514)",
    state_susp == "suspicious" and ai5s_nach ~= nil
      and ai5s_nach.state == "patrol" and ai5s_nach.target_name == nil,
    string.format("vorher=%s nachher=%s target=%s", tostring(state_susp),
      tostring(ai5s_nach and ai5s_nach.state),
      tostring(ai5s_nach and ai5s_nach.target_name)))
  cap.release(c5s)
  players_by_name["cop5s"] = nil
  players_by_name["vic5s"] = nil
  players_list = {}

  -- 8) Cop-KI Chase ohne Ziel (Z538-539): last_known nil -> end_chase
  local c5c = add_player("cop5c", 2000, 1, 2000)
  cap.start(c5c, nil, "cop")
  local st5c = cap.debug_state("cop5c")
  st5c.ai = {state = "chase", target_name = "ghost5c", last_known = nil,
    lost_timer = 0, suspicion_timer = 0, yaw = 0}
  run_steps(1, 0.1)
  local ai5c = cap.debug_state("cop5c").ai
  check("Cop-KI: Chase ohne Ziel -> end_chase (Z538-539)",
    ai5c ~= nil and ai5c.state == "patrol" and ai5c.target_name == nil,
    string.format("state=%s target=%s", tostring(ai5c and ai5c.state),
      tostring(ai5c and ai5c.target_name)))
  cap.release(c5c)
  players_by_name["cop5c"] = nil
  players_list = {}

  -- 9) Cop-KI airborne + blockiert (Z334): Sprunghoehe y=2.5, Wandzelle
  -- auf y=3 im Zielschritt -> Position bleibt stehen
  build_world(1950, 1950, 2050, 2050, {{2010, 3, 2010}})
  local c5a = add_player("cop5a", 2009.7, 1, 2010)
  cap.start(c5a, nil, "cop")
  c5a:set_pos({x = 2009.7, y = 2.5, z = 2010})
  c5a:set_controls({jump = true})
  local st5a = cap.debug_state("cop5a")
  st5a.ai = {state = "chase", target_name = "ghost5a",
    last_known = {x = 2015, y = 2.5, z = 2010},
    lost_timer = 0, suspicion_timer = 0, yaw = 0}
  run_steps(1, 0.1)
  local px5a = c5a:get_pos().x
  check("Cop-KI: airborne + Wand im Schritt -> Position haelt (Z334)",
    math.abs(px5a - 2009.7) < 0.001, string.format("x=%.4f", px5a))
  cap.release(c5a)
  players_by_name["cop5a"] = nil
  players_list = {}

  -- Restore
  players_list = saved_plist
  vm_last = saved_vm
  TagAgitator.config.captured_time = saved_ct
  TagAgitator.config.captured_symbol_radius = saved_cr
  TagAgitator.config.captured_speed = saved_cs
  TagAgitator.graffiti.clear_all()
end

do
  -- Coverage Batch 5c: hud.lua — Guards der HUD-Funktionen (enable_hud,
  -- Nicht-Spieler, fehlender State/Lookup), Debug-Log in show_progress,
  -- Progress-Callback nach hide_progress (Z277) und hud.clear (ohne
  -- State Z445, entfernt Progress-/Stamina-IDs Z448-466).
  -- Config enable_hud/debug wird restauriert; Testspieler werden aus
  -- players_by_name entfernt, damit spaeter laufende pending-Callbacks
  -- ueber den pl-nil-Guard sicher abbrechen.
  local hud = TagAgitator.hud
  local saved_hud = TagAgitator.config.enable_hud
  local saved_debug = TagAgitator.config.debug

  local function log_contains(needle, from)
    for i = (from or 1), #log_lines do
      if log_lines[i]:find(needle, 1, true) then return true end
    end
    return false
  end

  local fake5 = {is_player = function() return false end}

  -- 1) set_alarm-Guards (Z217/220)
  local p5a = make_player("hud5a", {x=71, y=1, z=71})
  players_by_name["hud5a"] = p5a
  TagAgitator.config.enable_hud = false
  hud.set_alarm(p5a, "sicher")
  local off_ok = p5a.hud_n == nil
  TagAgitator.config.enable_hud = saved_hud
  local ok_fake1 = pcall(function() hud.set_alarm(fake5, "sicher") end)
  check("HUD set_alarm: Guards enable_hud/aus + Nicht-Spieler",
    off_ok and ok_fake1 and p5a.hud_n == nil,
    string.format("off=%s fake=%s hud_n=%s", tostring(off_ok),
      tostring(ok_fake1), tostring(p5a.hud_n)))
  players_by_name["hud5a"] = nil

  -- 2) show_progress-Guards (Z243/246)
  local p5b = make_player("hud5b", {x=71, y=1, z=71})
  players_by_name["hud5b"] = p5b
  TagAgitator.config.enable_hud = false
  hud.show_progress(p5b, 1, "X")
  local off2 = p5b.hud_n == nil
  TagAgitator.config.enable_hud = saved_hud
  local ok_fake2 = pcall(function() hud.show_progress(fake5, 1, "X") end)
  check("HUD show_progress: Guards enable_hud/aus + Nicht-Spieler",
    off2 and ok_fake2 and p5b.hud_n == nil,
    string.format("off=%s fake=%s", tostring(off2), tostring(ok_fake2)))
  players_by_name["hud5b"] = nil

  -- 3) show_progress ohne Spieler-Lookup (Z258): get_player_by_name nil
  local p5c = make_player("hud5c", {x=71, y=1, z=71})
  hud.show_progress(p5c, 1, "X")
  check("HUD show_progress: Spieler-Lookup nil -> kein hud_add (Z258)",
    p5c.hud_n == nil, tostring(p5c.hud_n))

  -- 4) show_progress Debug-Log (Z266-267)
  local p5d = make_player("hud5d", {x=71, y=1, z=71})
  players_by_name["hud5d"] = p5d
  TagAgitator.config.debug = true
  local nlog5d = #log_lines
  hud.show_progress(p5d, 1, "Phase")
  TagAgitator.config.debug = saved_debug
  local log5d = log_contains("HUD-Fortschritt", nlog5d + 1)
  check("HUD show_progress: Debug-Log (Z266-267)", log5d and p5d.hud_n ~= nil,
    string.format("log=%s hud_n=%s", tostring(log5d), tostring(p5d.hud_n)))
  hud.hide_progress(p5d)
  players_by_name["hud5d"] = nil

  -- 5) Progress-Callback mit weggebrochenem Spieler-Lookup (Z277):
  -- hide_progress erhoeht progress_gen (dann faengt Z273 ab), daher
  -- hier der pl-nil-Zweig: Spieler aus players_by_name entfernen,
  -- bevor die geplanten Callbacks laufen. Observable: die Scale des
  -- Fortschrittsbalkens darf sich nicht aendern.
  local p5e = make_player("hud5e", {x=71, y=1, z=71})
  players_by_name["hud5e"] = p5e
  local n0 = #pending
  hud.show_progress(p5e, 1, "C")
  local fg5e = p5e["hud2"]
  local scale_vor = fg5e and fg5e.scale
  players_by_name["hud5e"] = nil
  local ok_cb = pcall(function()
    for i = n0 + 1, #pending do
      pending[i].f()
    end
  end)
  local scale_nach = fg5e and fg5e.scale
  check("HUD Progress-Callback: Lookup weg -> Abbruch, Scale unveraendert (Z277)",
    ok_cb and p5e.hud_n == 3 and scale_nach == scale_vor,
    string.format("ok=%s hud_n=%s scale=%s/%s", tostring(ok_cb),
      tostring(p5e.hud_n), tostring(scale_vor), tostring(scale_nach)))

  -- 6) show_stamina-Guards (Z325/328)
  local p5f = make_player("hud5f", {x=71, y=1, z=71})
  players_by_name["hud5f"] = p5f
  TagAgitator.config.enable_hud = false
  hud.show_stamina(p5f, 0.5, "S")
  local off6 = p5f.hud_n == nil
  TagAgitator.config.enable_hud = saved_hud
  local ok_fake6 = pcall(function() hud.show_stamina(fake5, 0.5, "S") end)
  check("HUD show_stamina: Guards enable_hud/aus + Nicht-Spieler",
    off6 and ok_fake6 and p5f.hud_n == nil,
    string.format("off=%s fake=%s", tostring(off6), tostring(ok_fake6)))
  players_by_name["hud5f"] = nil

  -- 7) hide_stamina-Guard (Z367)
  local ok_fake7 = pcall(function() hud.hide_stamina(fake5) end)
  check("HUD hide_stamina: Nicht-Spieler-Guard (Z367)", ok_fake7,
    tostring(ok_fake7))

  -- 8) show_captured-Guards (Z393/396)
  local p5h = make_player("hud5h", {x=71, y=1, z=71})
  players_by_name["hud5h"] = p5h
  TagAgitator.config.enable_hud = false
  hud.show_captured(p5h, 0.5, "C")
  local off8 = p5h.hud_n == nil
  TagAgitator.config.enable_hud = saved_hud
  local ok_fake8 = pcall(function() hud.show_captured(fake5, 0.5, "C") end)
  check("HUD show_captured: Guards enable_hud/aus + Nicht-Spieler",
    off8 and ok_fake8 and p5h.hud_n == nil,
    string.format("off=%s fake=%s", tostring(off8), tostring(ok_fake8)))
  players_by_name["hud5h"] = nil

  -- 9) hide_captured-Guard (Z417)
  local ok_fake9 = pcall(function() hud.hide_captured(fake5) end)
  check("HUD hide_captured: Nicht-Spieler-Guard (Z417)", ok_fake9,
    tostring(ok_fake9))

  -- 10) hud.clear ohne State (Z445)
  local p5i = make_player("hud5i", {x=71, y=1, z=71})
  local ok_clear = pcall(function() hud.clear(p5i) end)
  check("HUD clear: ohne State frueher Return (Z445)", ok_clear,
    tostring(ok_clear))

  -- 11) hud.clear entfernt Progress-/Stamina-/Alarm-/Captured-IDs
  -- (Z448-466)
  local p5j = make_player("hud5j", {x=71, y=1, z=71})
  players_by_name["hud5j"] = p5j
  hud.show_progress(p5j, 1, "P")
  hud.show_stamina(p5j, 0.5, "S")
  hud.set_alarm(p5j, "sicher")
  hud.show_captured(p5j, 0.5, "C")
  local n_ids = p5j.hud_n or 0
  hud.clear(p5j)
  local all_gone = n_ids > 0
  for i = 1, n_ids do
    if p5j["hud" .. i] ~= nil then all_gone = false end
  end
  check("HUD clear: entfernt alle gesetzten IDs (Z448-466)",
    all_gone, string.format("ids=%d gone=%s", n_ids, tostring(all_gone)))
  hud.hide_progress(p5j)
  hud.hide_stamina(p5j)
  hud.hide_captured(p5j)
  players_by_name["hud5j"] = nil

  -- Restore
  TagAgitator.config.enable_hud = saved_hud
  TagAgitator.config.debug = saved_debug
end

do
  -- Coverage Batch 6a: agitator_mapgen/init.lua — ungueltige Level-Indizes
  -- (minimap_texture Z237, level_size Z247, build_level Z281, patrol_route
  -- Z830, street_points Z950, marker_spawns Z992), patrol_route mit Start
  -- abseits der Strasse (Nearest-Road-Snap Z846-860) und auf straßenloser
  -- Restkarte (grid_char-Fallbacks Z261/Z265, Abbruch Z857-858) sowie ein
  -- kompletter build_level-Lauf mit Spruehwand "S" (Z463-466).
  -- Nicht abgedeckt (Begruendung im PR): Z163 (nur Load-Zeit-Parser),
  -- Z371/Z602 (Tuer-Anbau im Hausbau), Z903/Z938/Z957 (mathematisch
  -- unerreichbar).
  local mg = agitator_mapgen
  local saved_vm = vm_last

  -- 1) Index 42 ist ungueltig (es gibt nur Level 1..5): alle oeffentlichen
  -- Abfragen liefern nil/leer, build_level ruft on_done nicht auf.
  local w42, h42 = mg.level_size(42)
  local called42 = false
  local ret42 = mg.build_level(42, function() called42 = true end)
  local route42 = mg.patrol_route(42, vector.new(0, 1, 0), 1)
  local sp42 = mg.street_points(42)
  local cs42 = mg.cop_spawns(42)
  local cv42 = mg.civilian_spawns(42)
  check("Mapgen: ungueltiger Index liefert ueberall nil/leer",
    mg.minimap_texture(42) == nil and w42 == 0 and h42 == 0
      and ret42 == nil and not called42 and route42 == nil
      and #sp42 == 0 and #cs42 == 0 and #cv42 == 0,
    string.format("tex=%s size=%d/%d ret=%s called=%s route=%s sp=%d cs=%d cv=%d",
      tostring(mg.minimap_texture(42)), w42, h42, tostring(ret42),
      tostring(called42), tostring(route42), #sp42, #cs42, #cv42))

  -- 2) Start abseits der Strasse: patrol_route snappt auf die naechste
  -- Strassenzelle; die Route beginnt auf einer Strassenzelle und hat
  -- mindestens zwei verschiedene Punkte.
  local function map_char(level, x, z)
    local row = mg.LEVELS[level].map.rows[z + 1]
    if not row then return "." end
    local c = row:sub(x + 1, x + 1)
    if c == "" or c == " " then return "." end
    return c
  end
  local function is_road(c)
    return c == "-" or c == "C" or c == "N"
  end
  local o1 = mg.level_origin(1)
  local off_road = not is_road(map_char(1, 2, 1))
  local route = mg.patrol_route(1, vector.new(o1.x + 2, 1, o1.z + 1), 1)
  local first_road = route ~= nil and is_road(map_char(1,
    math.floor(route[1].x - o1.x), math.floor(route[1].z - o1.z)))
  local distinct = route ~= nil and #route >= 2
    and vector.distance(route[1], route[2]) > 0.01
  check("Mapgen: patrol_route snappt abseitigen Start auf Strasse (Z846-860)",
    off_road and route ~= nil and #route >= 2 and first_road and distinct,
    string.format("off=%s route=%s first_road=%s distinct=%s",
      tostring(off_road), tostring(route and #route),
      tostring(first_road), tostring(distinct)))

  -- 3) Straßenlose Restkarte mit ausgefransten Zeilen: grid_char faellt
  -- auf "." zurueck (Z261 Zeile fehlt, Z265 leer), die Nearest-Road-Suche
  -- findet nichts -> Abbruch (Z857-858).
  mg.LEVELS[98] = { map = { w = 10, h = 10, meta = {}, rows = {
    "..........", "..........", "##", "..........", ".........." } } }
  local o98 = mg.level_origin(98)
  local ok98, r98 = pcall(mg.patrol_route, 98,
    vector.new(o98.x + 5, 1, o98.z + 5), 1)
  check("Mapgen: patrol_route ohne Strasse bricht ab (Z261/Z265/Z857-858)",
    ok98 and r98 == nil,
    string.format("ok=%s route=%s", tostring(ok98), tostring(r98 and #r98)))
  mg.LEVELS[98] = nil

  -- 4) Kompletter build_level-Lauf mit Spruehwand "S" an (1,1):
  -- rusticated auf Boden+1, facade in den Hoehen 2..4 (Z463-466).
  mg.LEVELS[99] = { map = { w = 8, h = 8, meta = {}, rows = {
    "........", ".S......", "........", "........",
    "........", "........", "........", "........" } } }
  local spawn99 = nil
  local ret99 = mg.build_level(99, function(sp) spawn99 = sp end)
  local o99 = mg.level_origin(99)
  local sockel = minetest.get_node(vector.new(o99.x + 1, 1, o99.z + 1)).name
  local fassade = minetest.get_node(vector.new(o99.x + 1, 3, o99.z + 1)).name
  check("Mapgen: build_level baut Spruehwand S (Z463-466)",
    ret99 == true and spawn99 ~= nil
      and sockel == "agitator_nodes:rusticated"
      and fassade == "agitator_nodes:facade",
    string.format("ret=%s spawn=%s sockel=%s fassade=%s",
      tostring(ret99), tostring(spawn99 ~= nil), sockel, fassade))
  mg.LEVELS[99] = nil
  vm_last = saved_vm
end

do
  -- Coverage Batch 6b (Teil 1): graffiti.lua — kompletter Sprueh-Lifecycle
  -- (on_use_spray -> Wobble -> Phase 2 -> Finish) mit genau einem Symbol
  -- und Speed-Restore, Doppelaufruf-Guard (Z355), Spieler-Verlust mitten
  -- im Vorgang (Z82-83, Z416-417) und Dreh-Abbruch mit Winkel-
  -- Normalisierung (Z324-326).
  -- Eigener Pending-Runner: der Wobble-Tick plant sich alle 0.1 s selbst
  -- nach. run_from(start, runden) fuehrt die Eintraege ab start+1 pro
  -- Runde mit Laengen-Snapshot aus und wiederholt sie dabei — dank der
  -- finished-/gen-Guards idempotent, so feuern die Phase2-/Finish-Guards
  -- (Z409-410, Z429-430) tatsaechlich (in Check 1 nachweisbar ueber das
  -- Sound-Fenster: spray_hiss genau 2x = Phase2-Wiederholungslauf; kein
  -- "Hier ist schon ein Symbol." = Finish-Guards halten).
  local g = TagAgitator.graffiti
  local saved_fp = force_protected
  force_protected = false
  g.clear_all()

  local function run_from(start, rounds)
    local ok = true
    for _ = 1, rounds do
      local c = #pending
      for i = start + 1, c do
        if not pcall(pending[i].f) then ok = false end
      end
    end
    return ok
  end

  local function add_player(name, x)
    local pl = make_player(name, {x=x, y=1, z=14})
    players_by_name[name] = pl
    return pl
  end

  local function pt(x)
    return { type = "node", under = vector.new(x, 1, 12),
      above = vector.new(x, 1, 13) }
  end

  local function count_storage()
    local n = 0
    for _ in pairs(g.storage) do n = n + 1 end
    return n
  end

  -- 1) Kompletter Lifecycle: genau ein Symbol, Speed 0 -> 1, aufgeraeumt.
  local p1 = add_player("spray6b1", 16)
  p1:set_controls({ LMB = true })
  local s1 = #pending
  local snd1 = #played_sounds
  local chat1 = #chat_lines
  g.on_use_spray(nil, p1, pt(16), "LMB")
  local job1 = g.active["spray6b1"]
  local speed0 = p1:get_physics_override().speed
  local ok1 = run_from(s1, 5)
  local hiss1 = 0
  for i = snd1 + 1, #played_sounds do
    if played_sounds[i].name == "spray_hiss" then hiss1 = hiss1 + 1 end
  end
  local dup1 = false
  for i = chat1 + 1, #chat_lines do
    if chat_lines[i] == "Hier ist schon ein Symbol." then dup1 = true end
  end
  local speed1 = p1:get_physics_override().speed
  check("Graffiti: Lifecycle setzt genau ein Symbol, Speed restauriert",
    job1 ~= nil and speed0 == 0 and ok1 and hiss1 == 2 and not dup1
      and count_storage() == 1 and g.active["spray6b1"] == nil
      and speed1 == 1,
    string.format("job=%s speed0=%s ok=%s hiss=%d dup=%s n=%d speed1=%s",
      tostring(job1 ~= nil), tostring(speed0), tostring(ok1), hiss1,
      tostring(dup1), count_storage(), tostring(speed1)))
  g.clear_all()
  players_by_name["spray6b1"] = nil

  -- 2) Doppelaufruf-Guard (Z353-355): bei laufendem Job ueberschreibt ein
  -- zweiter on_use_spray den Job nicht — auch wenn der Cooldown schon
  -- abgelaufen ist (Server-Lag-Szenario, hier per Nil-Setzen simuliert).
  local p2 = add_player("spray6b2", 30)
  p2:set_controls({ LMB = true })
  local s2 = #pending
  g.on_use_spray(nil, p2, pt(30), "LMB")
  local job2a = g.active["spray6b2"]
  g.cooldowns["spray6b2"] = nil
  g.on_use_spray(nil, p2, pt(30), "LMB")
  local job2b = g.active["spray6b2"]
  local ok2 = run_from(s2, 5)
  check("Graffiti: Doppelaufruf ueberschreibt laufenden Job nicht (Z355)",
    job2a ~= nil and job2a == job2b and ok2 and count_storage() == 1,
    string.format("job2a=%s gleich=%s ok=%s n=%d",
      tostring(job2a ~= nil), tostring(job2a == job2b), tostring(ok2),
      count_storage()))
  g.clear_all()
  players_by_name["spray6b2"] = nil

  -- 3) Spieler mitten im Vorgang weg (Ausloggen): Wobble-Tick stoppt
  -- (Z80-83), Phase 2 bricht per cancel_spray_name ab (Z415-417),
  -- Cooldown wird freigegeben, kein Symbol, kein Fehler.
  local p3 = add_player("spray6b3", 44)
  p3:set_controls({ LMB = true })
  local s3 = #pending
  g.on_use_spray(nil, p3, pt(44), "LMB")
  local job3 = g.active["spray6b3"]
  players_by_name["spray6b3"] = nil
  local ok3 = run_from(s3, 4)
  check("Graffiti: Spieler weg bricht ab, Cooldown frei, kein Symbol",
    job3 ~= nil and ok3 and g.active["spray6b3"] == nil
      and g.cooldowns["spray6b3"] == nil and count_storage() == 0,
    string.format("job=%s ok=%s active=%s cooldown=%s n=%d",
      tostring(job3 ~= nil), tostring(ok3),
      tostring(g.active["spray6b3"] ~= nil),
      tostring(g.cooldowns["spray6b3"] ~= nil), count_storage()))
  g.clear_all()

  -- 4) Dreh-Abbruch ueber den Monitor-Globalstep inkl. Winkel-
  -- Normalisierung (Z322-326): 4.0 rad bricht ab, der Grenzfall 6.0 rad
  -- normalisiert auf 0.28 rad (< 30 Grad) und ueberlebt. Der Monitor wird
  -- funktional identifiziert (einziger Globalstep, der einen Job bei
  -- losgelassener Taste abbricht).
  local function find_monitor()
    local probe = "gsprobe6b"
    local pp = make_player(probe, {x=0, y=1, z=0})
    players_by_name[probe] = pp
    pp:set_controls({})
    local found = nil
    for _, gs in ipairs(registered_globalsteps) do
      g.active[probe] = { finished = false, old_speed = 1,
        button = "LMB", look_yaw = 0, look_pitch = 0 }
      local ok = pcall(gs, 0.1)
      if ok and g.active[probe] == nil then
        found = gs
        break
      end
      g.active[probe] = nil
    end
    g.active[probe] = nil
    g.cooldowns[probe] = nil
    players_by_name[probe] = nil
    return found
  end
  local monitor = find_monitor()

  -- 4a) 4.0 rad -> Abbruch; die geplanten Callbacks laufen danach still
  -- aus (Phase2-Guard Z409-410: kein Spray-Sound mehr).
  local p4a = add_player("spray6b4a", 58)
  p4a:set_controls({ LMB = true })
  local s4a = #pending
  g.on_use_spray(nil, p4a, pt(58), "LMB")
  local job4a = g.active["spray6b4a"]
  local snd4a = #played_sounds
  p4a.look_yaw = 4.0
  if monitor then monitor(0.1) end
  local abort4a = job4a ~= nil and g.active["spray6b4a"] == nil
  local ok4a = run_from(s4a, 3)
  local silent4a = #played_sounds == snd4a

  -- 4b) Grenzfall 6.0 rad -> normalisiert 0.28 rad -> Job ueberlebt.
  local p4b = add_player("spray6b4b", 72)
  p4b:set_controls({ LMB = true })
  local s4b = #pending
  g.on_use_spray(nil, p4b, pt(72), "LMB")
  local job4b = g.active["spray6b4b"]
  p4b.look_yaw = 6.0
  if monitor then monitor(0.1) end
  local survive4b = job4b ~= nil and g.active["spray6b4b"] == job4b
    and not job4b.finished
  p4b:set_controls({})
  if monitor then monitor(0.1) end
  local ok4b = run_from(s4b, 3)
  check("Graffiti: Dreh-Abbruch mit Winkel-Normalisierung (Z324-326)",
    monitor ~= nil and abort4a and silent4a and survive4b and ok4a and ok4b,
    string.format("monitor=%s abort=%s silent=%s survive=%s ok=%s/%s",
      tostring(monitor ~= nil), tostring(abort4a), tostring(silent4a),
      tostring(survive4b), tostring(ok4a), tostring(ok4b)))
  g.clear_all()
  players_by_name["spray6b4a"] = nil
  players_by_name["spray6b4b"] = nil
  force_protected = saved_fp
end

do
  -- Coverage Batch 6b (Teil 2): graffiti.lua — Speed-Restore bei
  -- Gefangenschaft (Z261-266), leerer Sound-Name (Z36-38) und Wobble ohne
  -- Spieler-Lookup (Z70-72).
  local g = TagAgitator.graffiti
  local saved_fp = force_protected
  force_protected = false
  g.clear_all()

  local function run_from(start, rounds)
    local ok = true
    for _ = 1, rounds do
      local c = #pending
      for i = start + 1, c do
        if not pcall(pending[i].f) then ok = false end
      end
    end
    return ok
  end

  local function add_player(name, x)
    local pl = make_player(name, {x=x, y=1, z=14})
    players_by_name[name] = pl
    return pl
  end

  local function pt(x)
    return { type = "node", under = vector.new(x, 1, 12),
      above = vector.new(x, 1, 13) }
  end

  -- 5) Speed-Restore bei Gefangenschaft (Z261-266): cancel_spray_name ueber
  -- den HPChange-Handler; restore_speed darf die Speed 0 des Gefangenen
  -- nicht auf old_speed zuruecksetzen. Der Job wird white-box nachgezogen,
  -- weil on_use_spray Gefangene absichtlich blockt (Z348) und captured.start
  -- laufende Jobs zuerst canceln wuerde.
  local cap = TagAgitator.captured
  local p5 = add_player("spray6b5", 86)
  cap.start(p5)
  local speed_cap = p5:get_physics_override().speed
  g.active["spray6b5"] = { finished = false, old_speed = 1,
    button = "LMB", look_yaw = 0, look_pitch = 0 }
  for _, f in ipairs(registered_hpchange) do f(p5, -5) end
  local speed5 = p5:get_physics_override().speed
  check("Graffiti: Speed-Restore hebelt Gefangenschaft nicht aus (Z264)",
    speed_cap == 0 and speed5 == 0 and g.active["spray6b5"] == nil,
    string.format("cap=%s nach=%s active=%s",
      tostring(speed_cap), tostring(speed5),
      tostring(g.active["spray6b5"] ~= nil)))
  cap.release(p5)
  players_by_name["spray6b5"] = nil

  -- 6) Leerer Sound-Name (Z36-38): sound_file_exists("") bricht frueh ab
  -- -> kein Schuettel-Sound und kein hear_sound; die Kontrolle mit
  -- normalem Namen ist laut. (Z37-38 ist im Stub nicht mutations-
  -- unterscheidbar: auch der Fall-through oeffnet nur sounds/.ogg, das
  -- nicht existiert — defensiver Kurzschluss, im PR dokumentiert.)
  local saved_shake = TagAgitator.config.spray_shake_sound
  local hear_calls = 0
  local orig_hear = TagAgitator.police.hear_sound
  TagAgitator.police.hear_sound = function(pos)
    hear_calls = hear_calls + 1
    return orig_hear(pos)
  end
  local p6a = add_player("spray6b6a", 100)
  p6a:set_controls({ LMB = true })
  local s6 = #pending
  TagAgitator.config.spray_shake_sound = ""
  local snd6a = #played_sounds
  local hear6a = hear_calls
  g.on_use_spray(nil, p6a, pt(100), "LMB")
  local job6a = g.active["spray6b6a"]
  local silent6a = job6a ~= nil and #played_sounds == snd6a
    and hear_calls == hear6a
  TagAgitator.config.spray_shake_sound = saved_shake
  local p6b = add_player("spray6b6b", 114)
  p6b:set_controls({ LMB = true })
  local snd6b = #played_sounds
  local hear6b = hear_calls
  g.on_use_spray(nil, p6b, pt(114), "LMB")
  local job6b = g.active["spray6b6b"]
  local loud6b = job6b ~= nil and #played_sounds > snd6b
    and hear_calls > hear6b
  local ok6 = run_from(s6, 5)
  check("Graffiti: leerer Sound-Name bleibt stumm (Z37-38)",
    silent6a and loud6b and ok6,
    string.format("silent=%s loud=%s ok=%s",
      tostring(silent6a), tostring(loud6b), tostring(ok6)))
  TagAgitator.police.hear_sound = orig_hear
  TagAgitator.config.spray_shake_sound = saved_shake
  g.clear_all()
  players_by_name["spray6b6a"] = nil
  players_by_name["spray6b6b"] = nil

  -- 7) wobble_start ohne Spieler-Lookup (Z70-72): der Spieler ist nicht in
  -- players_by_name -> Probe schlaegt fehl -> kein Wobble, kein Bone-
  -- Override. Die geplanten Callbacks raeumen anschliessend per
  -- Phase2-Cancel auf (Z415-417).
  local p7 = make_player("spray6b7", {x=128, y=1, z=14})
  p7:set_controls({ LMB = true })
  local s7 = #pending
  g.on_use_spray(nil, p7, pt(128), "LMB")
  local job7 = g.active["spray6b7"]
  local no_wobble = job7 ~= nil and job7.wobble_active == nil
    and p7.bone_log == nil
  local ok7 = run_from(s7, 4)
  check("Graffiti: Wobble ohne Spieler-Lookup startet nicht (Z70-72)",
    no_wobble and ok7 and g.active["spray6b7"] == nil,
    string.format("job=%s wobble=%s bone=%s ok=%s active=%s",
      tostring(job7 ~= nil), tostring(job7 and job7.wobble_active),
      tostring(p7.bone_log ~= nil), tostring(ok7),
      tostring(g.active["spray6b7"] ~= nil)))
  g.cooldowns["spray6b7"] = nil
  force_protected = saved_fp
end

do
  -- Coverage Batch 6c: police.lua — cfg-Default (Z102-107) und
  -- play_state_sound ohne verfuegbare Kandidaten (Z168-169).
  -- Luft-Welt (vm_last = nil): ueber Boden waere jede Zelle im Stub
  -- "blocked" (register_node hat keinen liquidtype-Default, siehe
  -- WISSEN.md), die Bewegung kaeme nicht zustande.
  local police_def = registered_entities["tag_agitator:police"]
  local saved_plist = players_list
  local saved_vm = vm_last
  local saved_patrol = TagAgitator.config.police_patrol_speed
  players_list = {}
  vm_last = nil
  TagAgitator.graffiti.clear_all()

  -- 1) cfg("police_patrol_speed", 2.0) in patrol_step: Default bei nil,
  -- Config-Wert sonst — zweistufig, damit beide Zweige belegen, dass die
  -- Config tatsaechlich gelesen wird.
  local function cop_vel_z(speed_cfg)
    TagAgitator.config.police_patrol_speed = speed_cfg
    local o = minetest.add_entity({x=5000, y=1, z=5000}, "tag_agitator:police")
    local e = o and o:get_luaentity()
    if not e then return nil end
    e.waypoints = { vector.new(5000, 1, 5010) }
    e.waypoint_index = 1
    e.state = "PATROL"
    police_def.on_step(e, 0.2)
    local v = o:get_velocity()
    o:remove()
    return v.z
  end
  local vz_default = cop_vel_z(nil)
  local vz_config = cop_vel_z(5.0)
  check("Polizei: patrol_speed-Default und Config greifen (Z105)",
    vz_default ~= nil and math.abs(vz_default - 2.0) < 0.01
      and vz_config ~= nil and math.abs(vz_config - 5.0) < 0.01,
    string.format("default=%s config=%s",
      tostring(vz_default), tostring(vz_config)))
  TagAgitator.config.police_patrol_speed = saved_patrol

  -- 2) play_state_sound ohne Kandidaten (Z168-169): Sichtkontakt loest
  -- SUSPICIOUS aus, aber mit geleerten Sound-Registries wird nichts
  -- gespielt (stiller Return statt Absturz/Fehlgriff).
  local vis = make_player("vis6c", {x=5000, y=1, z=5005})
  players_by_name["vis6c"] = vis
  players_list = { vis }
  local saved_sa = TagAgitator.police.sound_available
  local saved_saf = TagAgitator.police.sound_available_female
  TagAgitator.police.sound_available = {}
  TagAgitator.police.sound_available_female = {}
  local o2 = minetest.add_entity({x=5000, y=1, z=5000}, "tag_agitator:police")
  local e2 = o2 and o2:get_luaentity()
  local ok2, state2, silent2 = false, nil, false
  if e2 then
    e2.waypoints = {}
    e2.state = "PATROL"
    local sounds_before = #played_sounds
    ok2 = pcall(police_def.on_step, e2, 0.2)
    state2 = e2.state
    silent2 = #played_sounds == sounds_before
    o2:remove()
  end
  check("Polizei: State-Sound ohne Kandidaten bleibt stumm (Z168-169)",
    ok2 and state2 == "SUSPICIOUS" and silent2,
    string.format("ok=%s state=%s silent=%s",
      tostring(ok2), tostring(state2), tostring(silent2)))
  TagAgitator.police.sound_available = saved_sa
  TagAgitator.police.sound_available_female = saved_saf
  TagAgitator.hud.clear(vis)
  players_by_name["vis6c"] = nil
  players_list = saved_plist
  vm_last = saved_vm
end

do
  -- Review PR #76 (nicht-blockierende Befunde 1-4): vier Verdrahtungs-
  -- Luecken, die die Suite bisher vakuum-gruen liess. Je Check eine
  -- Mutationsprobe (Produktionscode gebrochen -> erwarteter FAIL ->
  -- restauriert), Details im PR.
  local passant_def = registered_entities["agitator_npcs:passant"]
  local wander = agitator_npcs.wander
  local saved_vm = vm_last

  local function trim_objects(n)
    for i = #objects_list, n + 1, -1 do
      objects_list[i] = nil
    end
  end

  -- 1) on_activate-Animations-Verdrahtung (wander.ANIM_STAND): der
  -- Entity-Stub protokolliert set_animation jetzt (anim_calls), damit
  -- die exportierte Frame-Tabelle assertierbar ist.
  vm_last = nil
  local n_obj = #objects_list
  local oA = minetest.add_entity({x=7100, y=1, z=7100},
    "agitator_npcs:passant", "7100,1,7100")
  local callsA = oA and oA.anim_calls
  local firstA = callsA and callsA[1]
  check("Passant on_activate: Start-Animation ueber wander.ANIM_STAND verdrahtet",
    firstA ~= nil and firstA.frames ~= nil
      and firstA.frames.x == 0 and firstA.frames.y == 24
      and firstA.speed == 15,
    string.format("calls=%s frames=%s speed=%s",
      tostring(callsA and #callsA),
      tostring(firstA and firstA.frames
        and (firstA.frames.x .. "," .. firstA.frames.y)),
      tostring(firstA and firstA.speed)))
  oA:remove()
  trim_objects(n_obj)

  -- 2) Spawn-Fallback: Kandidaten UND Basis blockiert -> kein Spawn.
  -- Bisher nur "Kandidaten blockiert, Basis frei" getestet; die
  -- Basis-Pruefung (wander.is_free_spot(base)) war nicht unterscheidbar.
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  agitator_mapgen.LEVELS[97] = { map = { w = 5, h = 5, meta = {}, rows = {
    ".....", ".....", "..N..", ".....", "....." } } }
  local pts = agitator_mapgen.civilian_spawns(97)
  local base = pts[1]
  local vmB = minetest.get_voxel_manip(
    {x=base.x-7, y=0, z=base.z-7}, {x=base.x+7, y=3, z=base.z+7})
  local eminB, emaxB = vmB:get_emerged_area()
  local dataB = vmB:get_data()
  local WB, HB = emaxB.x-eminB.x+1, emaxB.y-eminB.y+1
  for x = base.x - 7, base.x + 7 do
    for z = base.z - 7, base.z + 7 do
      for y = 1, 2 do
        dataB[(z-eminB.z)*WB*HB + (y-eminB.y)*WB + (x-eminB.x) + 1] = cobble
      end
    end
  end
  vmB:set_data(dataB)
  vmB:write_to_map()
  local n_objB = #objects_list
  local spawnedB = agitator_npcs.spawn_civilians(97, 3)
  check("Passant Spawn: Kandidaten und Basis blockiert -> kein Spawn",
    #pts == 1 and spawnedB == 0 and #objects_list == n_objB,
    string.format("pts=%d spawned=%s objs=%d/%d",
      #pts, tostring(spawnedB), #objects_list, n_objB))
  agitator_mapgen.LEVELS[97] = nil
  trim_objects(n_objB)
  vm_last = saved_vm

  -- 3) Periodisches Retargeting (check_timer, 25-%-Zufall): deterministisch
  -- ueber gestubbten math.random (0.1 < 0.25) feuern lassen und.assertieren,
  -- dass das Ziel wirklich neu aus wander_target kommt (Sentinel vorher).
  vm_last = nil
  local n_objC = #objects_list
  local oC = minetest.add_entity({x=7200, y=1, z=7200},
    "agitator_npcs:passant", "7200,1,7200")
  local eC = oC:get_luaentity()
  eC.happy = false                       -- Happy-Wechsel im Block ueberspringen
  eC.check_timer = 0                     -- Block feuert im naechsten on_step
  eC.target = vector.new(7201, 1, 7201)  -- Sentinel
  local orig_random = math.random
  math.random = function(...) return 0.1 end
  local okC = pcall(passant_def.on_step, eC, 0.1)
  math.random = orig_random
  local retargetedC = okC and eC.target ~= nil
    and (eC.target.x ~= 7201 or eC.target.z ~= 7201)
  check("Passant check_timer: 25-%-Retargeting ueber wander.wander_target verdrahtet",
    retargetedC,
    string.format("ok=%s target=%s", tostring(okC),
      tostring(eC.target and (eC.target.x .. "," .. eC.target.z))))
  oC:remove()
  trim_objects(n_objC)

  -- 4) Log-Throttle-Decay: wander_target-Fallback loggt nur, wenn der
  -- Modul-Timer abgelaufen ist; on_step muss ihn ueber wander.decay
  -- herunterladen. Heimat ummauert (alle Kandidaten blockiert), Passant
  -- steht weit draussen in freier Luft (move_step ohne wander_target).
  local vmD = minetest.get_voxel_manip({x=-25, y=0, z=-25}, {x=25, y=3, z=25})
  local eminD, emaxD = vmD:get_emerged_area()
  local dataD = vmD:get_data()
  local WD, HD = emaxD.x-eminD.x+1, emaxD.y-eminD.y+1
  for x = -25, 25 do
    for z = -25, 25 do
      for y = 1, 2 do
        dataD[(z-eminD.z)*WD*HD + (y-eminD.y)*WD + (x-eminD.x) + 1] = cobble
      end
    end
  end
  vmD:set_data(dataD)
  vmD:write_to_map()
  local n_objD = #objects_list
  local oD = minetest.add_entity({x=100, y=1, z=100},
    "agitator_npcs:passant", "0,1,0")
  local eD = oD:get_luaentity()
  eD.target = vector.new(100, 1, 105)  -- freies Ziel: move_step ohne Fallback
  eD.check_timer = 1000                -- check_timer-Block feuert nicht
  local function fallback_logs()
    local n = 0
    for _, l in ipairs(log_lines) do
      if l:find("kein freies Wanderziel", 1, true) then n = n + 1 end
    end
    return n
  end
  wander.decay(100)                     -- Timer deterministisch drainen
  local n0 = fallback_logs()
  wander.wander_target(eD)              -- Fallback #1: loggt, Timer -> 30
  local n1 = fallback_logs()
  passant_def.on_step(eD, 31)           -- Verdrahtung: wander.decay(31) -> 0
  local n2 = fallback_logs()
  wander.wander_target(eD)              -- Fallback #2: loggt nur bei Decay
  local n3 = fallback_logs()
  check("Passant Wander-Fallback: Log-Throttle-Decay ueber on_step verdrahtet",
    n1 == n0 + 1 and n2 == n1 and n3 == n2 + 1,
    string.format("n0=%d n1=%d n2=%d n3=%d", n0, n1, n2, n3))
  oD:remove()
  trim_objects(n_objD)
  wander.decay(100)                     -- aufgeraeumten Zustand hinterlassen
  vm_last = saved_vm
end

do
  -- Coverage Batch 7: verbleibende gut abdeckbare Restluecken, je Check
  -- mit Mutationsprobe (Details im PR). Nicht abdeckbare Restzeilen
  -- (Load-Zeit-Fallbacks, #15-Soundpfad, defensive Guards) sind im PR
  -- mit Beweis dokumentiert.
  local function trim_objects(n)
    for i = #objects_list, n + 1, -1 do
      objects_list[i] = nil
    end
  end

  -- 1) config: get_int/get_float mit gueltigem Setting-Wert (Z13/Z26).
  --    Muster wie die Batch-3c-Reload-Tests: settings.get white-boxen,
  --    config.reload(), danach mit Original-Get erneut laden.
  local old_get = minetest.settings.get
  minetest.settings.get = function(_, key)
    if key == "tag_agitator.police_sight_range" then return "17.9" end
    if key == "tag_agitator.police_patrol_speed" then return "2.75" end
    return nil
  end
  TagAgitator.config.reload()
  local sight7 = TagAgitator.config.police_sight_range
  local speed7 = TagAgitator.config.police_patrol_speed
  minetest.settings.get = old_get
  TagAgitator.config.reload()
  check("Config: get_int floor(17.9)=17, get_float 2.75 direkt (Z13/Z26)",
    sight7 == 17 and speed7 == 2.75
      and TagAgitator.config.police_sight_range == 15
      and TagAgitator.config.police_patrol_speed == 2.0,
    string.format("sight=%s speed=%s", tostring(sight7), tostring(speed7)))

  -- 2) detection: has_line_of_sight bei Distanz 0 (Z17)
  local p7 = vector.new(5000, 1, 5000)
  local los7 = TagAgitator.detection.has_line_of_sight(p7, p7)
  check("Detection: has_line_of_sight(p, p) -> false (Z17)",
    los7 == false, tostring(los7))

  -- 3) detection: in_fov mit Ziel == Beobachter (Z29)
  local fov7 = TagAgitator.detection.in_fov(p7, 0, p7, 140)
  check("Detection: in_fov(p, 0, p, 140) -> true (Z29)",
    fov7 == true, tostring(fov7))

  -- 4) police_move: face_towards mit Ziel == Position (Z38-39)
  local n4 = #objects_list
  local cop4 = minetest.add_entity({x=5100, y=1, z=5100}, "tag_agitator:police")
  local ent4 = cop4:get_luaentity()
  ent4.state = "PATROL"
  cop4:set_yaw(1.234)
  local ok4 = pcall(TagAgitator.police_move.face_towards, ent4,
    vector.new(5100, 1, 5100), 0.1)
  check("Police_move: face_towards(Ziel==Pos) laesst Yaw unveraendert (Z39)",
    ok4 and cop4:get_yaw() == 1.234,
    string.format("ok=%s yaw=%s", tostring(ok4), tostring(cop4:get_yaw())))
  cop4:remove()
  TagAgitator.police.active[cop4] = nil
  trim_objects(n4)

  -- 5) police_perception: Cache-Invalidierung bei Spieler ohne Position
  --    (Z73-74). dtime 0 -> perceive_acc 0 < PERCEPTION_INTERVAL (0.2),
  --    der Neu-Scan wird uebersprungen, nur der Cache-Pfad laeuft.
  local n5 = #objects_list
  local cop5 = minetest.add_entity({x=5200, y=1, z=5200}, "tag_agitator:police")
  local ent5 = cop5:get_luaentity()
  local dead7 = { get_pos = function() return nil end }
  ent5.perceived_player = dead7
  ent5.perceive_checked = true
  ent5.perceive_acc = 0
  local seen5 = TagAgitator.police_perception.visible_player(ent5, 0)
  check("Police_perception: Cache-Invalidierung bei pos-nil (Z73-74)",
    seen5 == nil and ent5.perceived_player == nil,
    string.format("seen=%s", tostring(seen5)))
  cop5:remove()
  TagAgitator.police.active[cop5] = nil
  trim_objects(n5)

  -- 6) police on_step ohne Position (Z491)
  local n6 = #objects_list
  local cop6 = minetest.add_entity({x=5300, y=1, z=5300}, "tag_agitator:police")
  local ent6 = cop6:get_luaentity()
  ent6.state = "PATROL"
  ent6.waypoints = { vector.new(5300, 1, 5400) }
  ent6.waypoint_index = 1
  cop6.pos = nil
  local ok6 = pcall(registered_entities["tag_agitator:police"].on_step, ent6, 0.1)
  check("Police: on_step ohne Position crash-frei (Z491)", ok6 == true, tostring(ok6))
  cop6:remove()
  TagAgitator.police.active[cop6] = nil
  trim_objects(n6)

  -- 7) npcs on_punch ohne Position -> kein Alarm (Z160)
  local n7 = #objects_list
  local pass7 = minetest.add_entity({x=5400, y=1, z=5400}, "agitator_npcs:passant")
  local ent7 = pass7:get_luaentity()
  pass7.pos = nil
  local old_alarm = TagAgitator.police.alarm_at
  local alarm7 = 0
  TagAgitator.police.alarm_at = function(pos)
    alarm7 = alarm7 + 1
    return old_alarm(pos)
  end
  local puncher7 = { is_player = function() return true end,
    get_player_name = function() return "b7puncher" end }
  local ok7 = pcall(registered_entities["agitator_npcs:passant"].on_punch,
    ent7, puncher7)
  TagAgitator.police.alarm_at = old_alarm
  check("Npcs: on_punch ohne Position loest keinen Alarm aus (Z160)",
    ok7 and alarm7 == 0, string.format("ok=%s alarm=%d", tostring(ok7), alarm7))
  pass7:remove()
  trim_objects(n7)

  -- 8) npcs on_step ohne Position (Z179)
  local n8 = #objects_list
  local pass8 = minetest.add_entity({x=5500, y=1, z=5500}, "agitator_npcs:passant")
  local ent8 = pass8:get_luaentity()
  pass8.pos = nil
  local ok8 = pcall(registered_entities["agitator_npcs:passant"].on_step, ent8, 0.1)
  check("Npcs: on_step ohne Position crash-frei (Z179)", ok8 == true, tostring(ok8))
  pass8:remove()
  trim_objects(n8)

  -- 9) painter on_step ohne Position (Z170)
  local n9 = #objects_list
  local paint9 = minetest.add_entity({x=5600, y=1, z=5600}, "tag_agitator:painter")
  local ent9 = paint9:get_luaentity()
  paint9.pos = nil
  local ok9 = pcall(registered_entities["tag_agitator:painter"].on_step, ent9, 0.1)
  check("Painter: on_step ohne Position crash-frei (Z170)", ok9 == true, tostring(ok9))
  paint9:remove()
  trim_objects(n9)

  -- 10) core: spawn_cops-Fallback-Quadrat (Z239-245). Ein isolierter
  --     Cop-Marker "C" besitzt keine routbare Nachbarzelle. patrol_route
  --     muss die degenerierte Route mit zwei identischen Punkten als nil
  --     verwerfen, damit der vorhandene Quadrat-Fallback greift.
  --     State-Isolierung (Review PR #78 P2 + Re-Review P3): start_level
  --     hat viele Seiteneffekte. Waehrend des Aufrufs: current_level =
  --     nil (dann frueh-return in remove_old_level_entities),
  --     get_connected_players leer (keine Teleport-/HUD-Schleife, kein
  --     hud_state-Eintrag) und reset_chases/clear_all/release_all
  --     gestubbt. Danach werden agitator.level (komplette Tabelle),
  --     current_level, config.spawn_pos und vm_last restauriert.
  local saved_cl10 = agitator.current_level
  local saved_vm10 = vm_last
  local saved_csp10 = TagAgitator.config.spawn_pos
  local saved_level10 = {}
  for k, v in pairs(agitator.level) do saved_level10[k] = v end
  local old_players10 = minetest.get_connected_players
  local old_chases10 = TagAgitator.police.reset_chases
  local old_clear10 = TagAgitator.graffiti.clear_all
  local old_release10 = TagAgitator.captured
    and TagAgitator.captured.release_all
  agitator.current_level = nil
  -- Leerer Spieler-List (Review PR #78 Re-Review P3): dann laufen weder
  -- die Teleport-/HUD-Schleife noch update_hud, und es bleibt kein
  -- hud_state-Eintrag fuer einen Wegwerf-Spieler zurueck.
  minetest.get_connected_players = function() return {} end
  TagAgitator.police.reset_chases = function() end
  TagAgitator.graffiti.clear_all = function() return 0 end
  if TagAgitator.captured then
    TagAgitator.captured.release_all = function() end
  end
  agitator_mapgen.LEVELS[98] = {
    time_limit = 60, required_symbols = 1, cops = 1, civilians = 0,
    symbol_abstand = 0, players_min = 0, players_max = 0,
    map = {w=5, h=5, rows={".....", ".###.", ".#C#.", ".###.", "....."}, meta={}},
  }
  local n10 = #objects_list
  local ok10, err10 = pcall(agitator.start_level, 98)
  local cop10 = nil
  for i = n10 + 1, #objects_list do
    local o = objects_list[i]
    local e = o and o:get_luaentity()
    if e and e.name == "tag_agitator:police" and not o.removed then cop10 = o end
  end
  local wps10 = cop10 and cop10:get_luaentity().waypoints
  local origin98 = agitator_mapgen.level_origin(98)
  local spawn10 = vector.new(origin98.x + 2, 1, origin98.z + 2)
  local fb10 = wps10 and #wps10 == 4
    and vector.distance(wps10[1], vector.offset(spawn10, 12, 0, 0)) < 1e-9
    and vector.distance(wps10[2], vector.offset(spawn10, 12, 0, 12)) < 1e-9
    and vector.distance(wps10[3], vector.offset(spawn10, 0, 0, 12)) < 1e-9
    and vector.distance(wps10[4], spawn10) < 1e-9
  check("Core: spawn_cops-Fallback-Quadrat bei unberechenbarer Route (Z239-245)",
    ok10 and fb10 == true,
    string.format("ok=%s err=%s wps=%s", tostring(ok10), tostring(err10),
      tostring(wps10 and #wps10)))
  if cop10 then
    cop10:remove()
    TagAgitator.police.active[cop10] = nil
  end
  trim_objects(n10)
  minetest.get_connected_players = old_players10
  TagAgitator.police.reset_chases = old_chases10
  TagAgitator.graffiti.clear_all = old_clear10
  if TagAgitator.captured and old_release10 then
    TagAgitator.captured.release_all = old_release10
  end
  for k in pairs(agitator.level) do agitator.level[k] = nil end
  for k, v in pairs(saved_level10) do agitator.level[k] = v end
  agitator.current_level = saved_cl10
  TagAgitator.config.spawn_pos = saved_csp10
  vm_last = saved_vm10
  agitator_mapgen.LEVELS[98] = nil

  -- 11) commands: Spawn-Fehlermeldung (Z35). Der Stub-add_entity liefert
  --     nie nil, daher white-box auf schlagende Entity-Erzeugung.
  local cmd7 = registered_chatcommands["tag_agitator"]
  local old_add7 = minetest.add_entity
  minetest.add_entity = function(...) return nil end
  local ok11, msg11 = cmd7.func("urs", "spawn 100 1 200")
  minetest.add_entity = old_add7
  check("Cmd: spawn meldet Fehler bei fehlgeschlagener Entity-Erzeugung (Z35)",
    ok11 == false and type(msg11) == "string"
      and msg11:find("konnte nicht gespawnt", 1, true) ~= nil,
    string.format("ok=%s msg=%s", tostring(ok11), tostring(msg11)))

  -- 12) minimap: ohne current_level (Z27)
  local saved_cl12 = agitator.current_level
  agitator.current_level = nil
  local ok12, r12 = pcall(agitator.minimap_texture,
    { get_pos = function() return vector.new(0, 1, 0) end })
  agitator.current_level = saved_cl12
  check("Minimap: ohne current_level -> nil (Z27)", ok12 and r12 == nil,
    string.format("ok=%s r=%s", tostring(ok12), tostring(r12)))

  -- 13) minimap: ohne Spielerposition (Z31)
  agitator.current_level = 1
  local ok13, r13 = pcall(agitator.minimap_texture,
    { get_pos = function() return nil end })
  check("Minimap: ohne Spielerposition -> nil (Z31)", ok13 and r13 == nil,
    string.format("ok=%s r=%s", tostring(ok13), tostring(r13)))

  -- 14) minimap: Basis-Textur fehlt (Z47). Level 97 hat eine gueltige
  --     Map, aber kein minimap_level97.png -> mapgen.minimap_texture nil.
  agitator_mapgen.LEVELS[97] = {
    time_limit = 60, required_symbols = 1, cops = 0, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    map = {w=5, h=5, rows={".....", ".....", ".....", ".....", "....."}, meta={}},
  }
  agitator.current_level = 97
  local o97 = agitator_mapgen.level_origin(97)
  local ok14, r14 = pcall(agitator.minimap_texture,
    { get_pos = function() return vector.new(o97.x + 2, 1, o97.z + 2) end })
  agitator.current_level = saved_cl12
  agitator_mapgen.LEVELS[97] = nil
  check("Minimap: ohne Basis-Textur -> nil (Z47)", ok14 and r14 == nil,
    string.format("ok=%s r=%s", tostring(ok14), tostring(r14)))

  -- 15) minimap: Selbstheilung der Polizei-Registry (Z96)
  agitator.current_level = 1
  local o1 = agitator_mapgen.level_origin(1)
  local ghost7 = { get_pos = function() return nil end }
  TagAgitator.police.active[ghost7] = true
  local ok15, r15 = pcall(agitator.minimap_texture,
    { get_pos = function() return vector.new(o1.x + 2, 1, o1.z + 2) end })
  local healed7 = TagAgitator.police.active[ghost7] == nil
  TagAgitator.police.active[ghost7] = nil
  agitator.current_level = saved_cl12
  check("Minimap: Geist-Patrouille wird aus active entfernt (Z96)",
    ok15 and healed7 and r15 ~= nil,
    string.format("ok=%s healed=%s r=%s", tostring(ok15), tostring(healed7),
      tostring(r15)))
end

do
  local saved_get = minetest.settings.get
  local saved_globalsteps = registered_globalsteps
  local saved_join = registered_on_join
  local saved_leave = registered_on_leave
  local saved_mapgen_texture = agitator_mapgen.minimap_texture
  local saved_level97 = agitator_mapgen.LEVELS[97]
  local saved_current_level = agitator.current_level
  local saved_players_list = players_list
  local saved_police_active = TagAgitator.police.active
  local saved_graffiti_storage = TagAgitator.graffiti.storage
  local clamp_player = make_player("minimap_clamp_test", {x=0, y=1, z=0})
  local setting_cases = {
    {name="Default 24/3", setting_range=24, setting_ppn=3, range=24, ppn=3},
    {name="Maximum 64/8", setting_range=64, setting_ppn=8, range=64, ppn=8},
    {name="Settings 100/16 werden auf 64/8 geklemmt",
      setting_range=100, setting_ppn=16, range=64, ppn=8},
    {name="Minimum 8/1", setting_range=8, setting_ppn=1, range=8, ppn=1},
    {name="Settings 0/0 werden auf 8/1 geklemmt",
      setting_range=0, setting_ppn=0, range=8, ppn=1},
  }
  local map_cases = {
    {w=16, h=16}, {w=17, h=17}, {w=16, h=64}, {w=64, h=16},
    {w=48, h=48}, {w=128, h=128}, {w=256, h=256},
  }
  local results = {}
  for i in ipairs(setting_cases) do
    results[i] = {ok=false, detail="nicht ausgefuehrt"}
  end

  local function axis_ok(offset, canvas, base_size, map_size, range)
    if map_size <= 2 * range then
      return offset == math.floor((canvas - base_size) / 2)
        and offset >= 0 and offset + base_size <= canvas
    end
    return offset <= 0 and offset + base_size >= canvas
  end

  local function verify_texture(tex, map, settings)
    local cw, ch, ox, oz = tex:match(
      "^%[combine:(%d+)x(%d+):(-?%d+),(-?%d+)=")
    if not cw then
      return false, "Basis-Header fehlt: " .. tex
    end
    cw, ch, ox, oz = tonumber(cw), tonumber(ch), tonumber(ox), tonumber(oz)
    local window = 2 * settings.range * settings.ppn
    local base_w, base_h = map.w * settings.ppn, map.h * settings.ppn
    local base_ok = cw == window and ch == window
      and axis_ok(ox, cw, base_w, map.w, settings.range)
      and axis_ok(oz, ch, base_h, map.h, settings.range)
    local resize_ok = true
    if settings.ppn == 3 then
      resize_ok = tex:find("resize", 1, true) == nil
    else
      local expected = string.format("fake_base.png\\^[resize\\:%dx%d",
        base_w, base_h)
      resize_ok = tex:find(expected, 1, true) ~= nil
    end
    local sx, sz = tex:match(
      "%^%[combine:%d+x%d+:(-?%d+),(-?%d+)=agitator_core_minimap_dot_self%.png$")
    local self_ok = sx and sz and tonumber(sx) >= 0 and tonumber(sz) >= 0
      and tonumber(sx) + 9 <= cw and tonumber(sz) + 9 <= ch
    if not (base_ok and resize_ok and self_ok) then
      return false, string.format(
        "map=%dx%d canvas=%dx%d offset=%d,%d base=%dx%d self=%s,%s base_ok=%s resize_ok=%s self_ok=%s tex=%s",
        map.w, map.h, cw, ch, ox, oz, base_w, base_h, tostring(sx), tostring(sz),
        tostring(base_ok), tostring(resize_ok), tostring(self_ok), tex)
    end
    return true, ""
  end

  players_list = {clamp_player}
  TagAgitator.police.active = {}
  TagAgitator.graffiti.storage = {}
  agitator.current_level = 97
  agitator_mapgen.minimap_texture = function(level)
    if level == 97 then return "fake_base.png" end
    return saved_mapgen_texture(level)
  end

  local run_ok, run_err = pcall(function()
    for case_index, settings in ipairs(setting_cases) do
      registered_globalsteps = {}
      registered_on_join = {}
      registered_on_leave = {}
      minetest.settings.get = function(_, key)
        if key == "agitator_minimap_range" then
          return tostring(settings.setting_range)
        end
        if key == "agitator_minimap_ppn" then
          return tostring(settings.setting_ppn)
        end
        return nil
      end
      dofile("mods/agitator_core/minimap.lua")
      local case_ok, detail = true, ""
      for _, map in ipairs(map_cases) do
        agitator_mapgen.LEVELS[97] = {
          map={w=map.w, h=map.h, rows={}, meta={}},
        }
        local origin = agitator_mapgen.level_origin(97)
        local positions = {
          {x=map.w / 2, z=map.h / 2}, {x=0, z=0},
          {x=map.w - 1, z=map.h - 1}, {x=map.w - 1, z=0},
          {x=0, z=map.h - 1},
        }
        for _, position in ipairs(positions) do
          clamp_player:set_pos(vector.new(origin.x + position.x, 1,
            origin.z + position.z))
          local ok, tex = pcall(agitator.minimap_texture, clamp_player)
          if not ok or type(tex) ~= "string" then
            case_ok = false
            detail = string.format("map=%dx%d pos=%s,%s ok=%s err=%s",
              map.w, map.h, tostring(position.x), tostring(position.z),
              tostring(ok), tostring(tex))
            break
          end
          local valid, verify_detail = verify_texture(tex, map, settings)
          if not valid then
            case_ok = false
            detail = string.format("pos=%s,%s %s", tostring(position.x),
              tostring(position.z), verify_detail)
            break
          end
        end
        if not case_ok then break end
      end
      results[case_index] = {ok=case_ok, detail=detail}
    end
  end)

  minetest.settings.get = saved_get
  registered_globalsteps = {}
  registered_on_join = {}
  registered_on_leave = {}
  dofile("mods/agitator_core/minimap.lua")
  registered_globalsteps = saved_globalsteps
  registered_on_join = saved_join
  registered_on_leave = saved_leave
  agitator_mapgen.minimap_texture = saved_mapgen_texture
  agitator_mapgen.LEVELS[97] = saved_level97
  agitator.current_level = saved_current_level
  players_list = saved_players_list
  TagAgitator.police.active = saved_police_active
  TagAgitator.graffiti.storage = saved_graffiti_storage

  for i, settings in ipairs(setting_cases) do
    check("Minimap Issue #122: " .. settings.name,
      run_ok and results[i].ok,
      string.format("run_ok=%s err=%s %s", tostring(run_ok),
        tostring(run_err), results[i].detail))
  end
end

do
  -- Cop-KI: Gefangene Spieler zaehlen nicht als Opfer. Waehrend des
  -- cop_ai.lua-Refactorings aufgedeckt (Probe B): die Victim-Bedingung
  -- in cop_visible_victim (frueher "not captured[oname]", jetzt
  -- is_captured-Swap) war ohne diesen Check mutations-unempfindlich.
  -- Zweiteilig wie Batch 6c: Kontrolle mit freiem Opfer (muss gesehen
  -- werden), dann gefangenes Opfer (muss ignoriert werden). Direktaufruf
  -- von cop_ai.ai_step statt Globalstep-Lotterie; 10 x 0.1 s = 1 s,
  -- unter COP_SUSPICION_TIME (1.5 s), damit es nur um Verdacht geht.
  local saved_players = players_list
  local saved_cn = players_by_name["copx17"]
  local saved_vn = players_by_name["victimx17"]
  local copx = make_player("copx17", {x=-288, y=1, z=12})
  local victimx = make_player("victimx17", {x=-288, y=1, z=16})
  players_list = {copx, victimx}
  players_by_name["copx17"] = copx
  players_by_name["victimx17"] = victimx
  copx.look_yaw = 0  -- Blick +Z, Opfer 4 Nodes davor
  TagAgitator.captured.start(copx, 60, "cop")
  local ai_step = TagAgitator.cop_ai.ai_step
  local stx = TagAgitator.captured.debug_state("copx17")
  -- Kontrolle: freies Opfer im Sichtkegel -> Verdacht
  for _ = 1, 10 do ai_step(copx, stx, 0.1) end
  local ctrl_state = stx.ai and stx.ai.state
  -- Test: Opfer gefangen (Passanten-Modus) -> ignoriert
  TagAgitator.captured.start(victimx, 60)
  stx.ai = nil
  copx:set_pos({x=-288, y=1, z=12})
  for _ = 1, 10 do ai_step(copx, stx, 0.1) end
  local cap_state = stx.ai and stx.ai.state
  check("Cop-KI: gefangene Spieler werden nicht als Opfer gesehen",
    ctrl_state ~= nil and ctrl_state ~= "patrol" and cap_state == "patrol",
    string.format("kontrolle=%s gefangen=%s",
      tostring(ctrl_state), tostring(cap_state)))
  TagAgitator.captured.release(copx, "test")
  TagAgitator.captured.release(victimx, "test")
  players_list = saved_players
  players_by_name["copx17"] = saved_cn
  players_by_name["victimx17"] = saved_vn
  TagAgitator.hud.clear(copx)
  TagAgitator.hud.clear(victimx)
end

do
  -- Cop-KI: Der Alarm eines bereits gefangenen Opfers bleibt beim
  -- Chase-Ende erhalten (Review PR #79 P2). Die Guard-Bedingung in
  -- cop_reset_victim_alarm (is_captured-Swap) war ohne diesen Check
  -- mutations-unempfindlich. Zweiteilig: Kontrolle mit freiem Opfer
  -- (Chase-Ende setzt den ROT-Alarm zurueck -> Reset-Pfad laeuft),
  -- dann gefangenes Opfer mit NPC-Alarm (muss unveraendert bleiben).
  local saved_players = players_list
  local saved_cn = players_by_name["copx18"]
  local saved_vn = players_by_name["victimx18"]
  local copx = make_player("copx18", {x=-288, y=1, z=12})
  local victimx = make_player("victimx18", {x=-288, y=1, z=16})
  players_list = {copx, victimx}
  players_by_name["copx18"] = copx
  players_by_name["victimx18"] = victimx
  copx.look_yaw = 0
  TagAgitator.captured.start(copx, 60, "cop")
  local stx = TagAgitator.captured.debug_state("copx18")
  local ai_step = TagAgitator.cop_ai.ai_step

  local function alarm_text(pl)
    for k, v in pairs(pl) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(v) == "table" and v.name == "tag_agitator_alarm" then
        return v.text
      end
    end
    return nil
  end

  -- Kontrolle: freies Opfer -> Verfolgung (ROT), Chase-Ende setzt
  -- den Alarm zurueck (Reset-Pfad laeuft nachweisbar).
  for _ = 1, 20 do ai_step(copx, stx, 0.1) end  -- 2 s: Verdacht -> Chase
  local rot_alarm = alarm_text(victimx)
  TagAgitator.cop_ai.end_chase(stx.ai)
  local ctrl_alarm = alarm_text(victimx)

  -- Test: Opfer verhaftet (NPC-Alarm + gefangen), Chase-Ende darf den
  -- Alarm nicht antasten. AI-Zustand white-box wie in Batch 5b.
  TagAgitator.police.arrest_player(victimx)
  local npc_alarm = alarm_text(victimx)
  stx.ai = { state = "chase", target_name = "victimx18", lost_timer = 0,
    suspicion_timer = 0, wp_index = 1, yaw = 0 }
  TagAgitator.cop_ai.end_chase(stx.ai)
  local cap_alarm = alarm_text(victimx)

  check("Cop-KI: Alarm eines gefangenen Opfers bleibt beim Chase-Ende erhalten",
    rot_alarm ~= nil and rot_alarm:find("Verfolgung", 1, true) ~= nil
      and ctrl_alarm ~= nil and ctrl_alarm ~= rot_alarm
      and npc_alarm ~= nil and npc_alarm:find("Getarnt", 1, true) ~= nil
      and cap_alarm == npc_alarm,
    string.format("rot=%s ctrl=%s npc=%s cap=%s",
      tostring(rot_alarm), tostring(ctrl_alarm),
      tostring(npc_alarm), tostring(cap_alarm)))
  TagAgitator.captured.release(copx, "test")
  TagAgitator.captured.release(victimx, "test")
  players_list = saved_players
  players_by_name["copx18"] = saved_cn
  players_by_name["victimx18"] = saved_vn
  TagAgitator.hud.clear(copx)
  TagAgitator.hud.clear(victimx)
end

-- Bug PR #93 (User-Report mit Screenshot): Gefangener zeigte kurz
-- "Getarnt", dann dauerhaft "Verdacht". Ursache: der Wahrnehmungs-
-- Cache lieferte den gerade Verhafteten noch an Cops, die den
-- Capture-Alarm ueberschrieben -- und niemand bestaetigte den
-- Capture-Alarm erneut. Fixes: Cache validiert is_captured erneut
-- (police_perception.visible_player), Capture-Globalstep bestaetigt
-- den Modus-Alarm periodisch (captured.lua). Der Block prueft beides
-- und den HUD-Wechsel ueber ALLE Spieler-Zustaende.
do
  -- Hermetisch (Block steht am Suite-Ende): eigene Spielerliste, HUD an,
  -- kein laufendes Level; alles danach restaurieren.
  local saved_players = players_list
  players_list = {}
  local saved_eh = TagAgitator.config.enable_hud
  TagAgitator.config.enable_hud = true
  local saved_running = agitator.level.running
  agitator.level.running = false
  local function alarm_label(p)
    for k, h in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(h) == "table" and h.name == "tag_agitator_alarm" then
        return h.text
      end
    end
    return nil
  end
  local function alarm_icon_tex(p)
    for k, h in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(h) == "table" and h.name == "tag_agitator_alarm_icon" then
        return h.text
      end
    end
    return nil
  end

  -- 1) Root Cause: Cache haelt den gerade Verhafteten -- der Cop darf
  -- daraus keinen Verdacht mehr ableiten und den Capture-Alarm nicht
  -- ueberschreiben.
  local vc = make_player("capcache", {x=3300, y=1, z=8})
  players_list[#players_list+1] = vc
  players_by_name["capcache"] = vc
  local copc_o = minetest.add_entity({x=3300, y=1, z=0}, "tag_agitator:police")
  local copc = copc_o:get_luaentity()
  copc.waypoints = nil
  copc.state = "PATROL"
  copc.object:set_yaw(0)
  -- Cache white-box primaeren (Muster wie andere Cop-Tests): der Cop
  -- hat den Spieler kurz VOR der Verhaftung gesehen.
  copc.perceived_player = vc
  copc.perceive_checked = true
  copc.perceive_acc = 0
  TagAgitator.police.arrest_player(vc)
  check("Capture-Bug: Verhaftung setzt Getarnt-Alarm",
    alarm_label(vc) == "Getarnt"
      and alarm_icon_tex(vc) == "agitator_hud_npc.png",
    tostring(alarm_label(vc)))
  -- Cop-Schritt INNERHALB des Cache-Intervalls (0,1 s < 0,2 s):
  police_def.on_step(copc, 0.1)
  check("Capture-Bug: Cache liefert Verhafteten nicht mehr an Cops",
    alarm_label(vc) == "Getarnt" and copc.state == "PATROL",
    string.format("alarm=%s state=%s", tostring(alarm_label(vc)),
      tostring(copc.state)))
  copc_o:remove()

  -- 1b) Frische Wahrnehmung (ohne Cache): der is_captured-Filter in
  -- find_visible_player (NPC-Pfad) muss greifen -- zweiphasig wie PR #79,
  -- aber fuer die NPC-Patrouille: Kontrolle mit freiem Opfer (muss
  -- gesehen werden), dann gefangenes Opfer (muss ignoriert werden).
  -- Assertion sofort nach dem Cop-Schritt, damit der periodische
  -- Re-Assert (Fix B) nicht maskieren kann. Nach der Verhaftung wird
  -- das Opfer wieder vor den Cop gesetzt (arrest_player teleportiert
  -- zum Spawn), damit nur der Filter ueber Sicht entschieden kann.
  local fc = make_player("capfilter", {x=3600, y=1, z=8})
  players_list[#players_list+1] = fc
  players_by_name["capfilter"] = fc
  fc:set_hp(20)
  local fcop_o = minetest.add_entity({x=3600, y=1, z=0}, "tag_agitator:police")
  local fcop = fcop_o:get_luaentity()
  fcop.waypoints = nil
  fcop.state = "PATROL"
  fcop.object:set_yaw(0)
  police_def.on_step(fcop, 0.2)
  local ctrl_state = fcop.state
  local ctrl_alarm = alarm_label(fc)
  TagAgitator.police.arrest_player(fc)
  fc:set_pos({x=3600, y=1, z=8})
  fcop.perceived_player = nil
  fcop.perceive_checked = false
  fcop.perceive_acc = 0
  fcop.state = "PATROL"
  fcop.suspicion_timer = 0
  fcop.lost_timer = 0
  police_def.on_step(fcop, 0.2)
  check("Capture-Bug: frische Wahrnehmung filtert Gefangene (NPC-Pfad)",
    ctrl_state == "SUSPICIOUS" and ctrl_alarm == "Verdacht"
      and fcop.state == "PATROL" and alarm_label(fc) == "Getarnt",
    string.format("kontrolle=%s/%s gefangen=%s/%s",
      tostring(ctrl_state), tostring(ctrl_alarm),
      tostring(fcop.state), tostring(alarm_label(fc))))
  fcop_o:remove()
  TagAgitator.captured.release(fc, "time")
  players_by_name["capfilter"] = nil

  -- 2) Invariante: der Capture-Globalstep bestaetigt den Modus-Alarm --
  -- selbst ein (fehlerhafter) Fremdeintrag wird innerhalb eines
  -- CHECK_INTERVAL korrigiert.
  TagAgitator.hud.set_alarm(vc, "verdacht")  -- simulierter Fremdeintrag
  check("Capture-Bug: Test-Voraussetzung Fremdeintrag steht",
    alarm_label(vc) == "Verdacht", tostring(alarm_label(vc)))
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Capture-Bug: Globalstep stellt Capture-Alarm wieder her",
    alarm_label(vc) == "Getarnt"
      and alarm_icon_tex(vc) == "agitator_hud_npc.png",
    tostring(alarm_label(vc)))
  TagAgitator.captured.release(vc, "time")

  -- 3) HUD-Wechsel ueber alle Spieler-Zustaende (User-Wunsch):
  -- sicher -> verdacht -> verfolgung -> getarnt (stabil) -> sicher,
  -- plus Cop-Modus (stabil) -> sicher.
  local ws = make_player("statewalk", {x=3400, y=1, z=8})
  players_list[#players_list+1] = ws
  players_by_name["statewalk"] = ws
  for _, cb in ipairs(registered_on_join) do cb(ws) end
  check("Zustandswechsel: Join zeigt Sicher",
    alarm_label(ws) == "Sicher"
      and alarm_icon_tex(ws) == "agitator_hud_sicher.png",
    tostring(alarm_label(ws)))
  local wsc_o = minetest.add_entity({x=3400, y=1, z=0}, "tag_agitator:police")
  local wsc = wsc_o:get_luaentity()
  wsc.waypoints = nil
  wsc.state = "PATROL"
  wsc.object:set_yaw(0)
  police_def.on_step(wsc, 0.2)
  check("Zustandswechsel: Sichtkontakt zeigt Verdacht",
    wsc.state == "SUSPICIOUS" and alarm_label(ws) == "Verdacht"
      and alarm_icon_tex(ws) == "agitator_hud_verdacht.png",
    string.format("%s/%s", tostring(wsc.state), tostring(alarm_label(ws))))
  police_def.on_step(wsc, 1.0)
  police_def.on_step(wsc, 1.0)
  check("Zustandswechsel: Eskalation zeigt Verfolgung (pulsierend)",
    wsc.state == "CHASE" and alarm_label(ws) == "Verfolgung!"
      and (alarm_icon_tex(ws) or ""):match("^agitator_hud_verfolgung_[12]%.png$") ~= nil,
    string.format("%s/%s", tostring(wsc.state), tostring(alarm_label(ws))))
  TagAgitator.police.arrest_player(ws)
  check("Zustandswechsel: Verhaftung zeigt Getarnt",
    alarm_label(ws) == "Getarnt"
      and alarm_icon_tex(ws) == "agitator_hud_npc.png",
    tostring(alarm_label(ws)))
  -- Stabilitaet: weitere Cop- und Globalsteps duerfen den
  -- Capture-Alarm nicht mehr veraendern (der User-Bug).
  for _ = 1, 10 do
    police_def.on_step(wsc, 0.2)
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Zustandswechsel: Getarnt bleibt ueber viele Steps stabil",
    alarm_label(ws) == "Getarnt"
      and alarm_icon_tex(ws) == "agitator_hud_npc.png",
    tostring(alarm_label(ws)))
  TagAgitator.captured.release(ws, "time")
  check("Zustandswechsel: Freilassung zeigt wieder Sicher",
    alarm_label(ws) == "Sicher"
      and alarm_icon_tex(ws) == "agitator_hud_sicher.png",
    tostring(alarm_label(ws)))
  wsc_o:remove()

  -- Cop-Modus: Schlag auf eine Patrouille -> "Cop-Modus", stabil,
  -- Dienst-Ende -> "Sicher".
  local wc = make_player("statecop", {x=3500, y=1, z=8})
  players_list[#players_list+1] = wc
  players_by_name["statecop"] = wc
  for _, cb in ipairs(registered_on_join) do cb(wc) end
  local punch_o = minetest.add_entity({x=3500, y=1, z=7}, "tag_agitator:police")
  local punch_cop = punch_o:get_luaentity()
  police_def.on_punch(punch_cop, wc)
  check("Zustandswechsel: Schlag auf Cop zeigt Cop-Modus",
    TagAgitator.captured.is_captured("statecop")
      and alarm_label(wc) == "Cop-Modus"
      and alarm_icon_tex(wc) == "agitator_hud_cop.png",
    tostring(alarm_label(wc)))
  for _ = 1, 10 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Zustandswechsel: Cop-Modus bleibt stabil",
    alarm_label(wc) == "Cop-Modus"
      and alarm_icon_tex(wc) == "agitator_hud_cop.png",
    tostring(alarm_label(wc)))
  TagAgitator.captured.release(wc, "time")
  check("Zustandswechsel: Dienst-Ende zeigt wieder Sicher",
    alarm_label(wc) == "Sicher"
      and alarm_icon_tex(wc) == "agitator_hud_sicher.png",
    tostring(alarm_label(wc)))
  punch_o:remove()

  players_by_name["capcache"] = nil
  players_by_name["statewalk"] = nil
  players_by_name["statecop"] = nil
  players_list = saved_players
  TagAgitator.config.enable_hud = saved_eh
  agitator.level.running = saved_running
end


do
  -- Issue #85: Polizei-Lauflogik — Cop pendelte vor Hindernissen, statt
  -- eine neue Richtung einzuschlagen. Drei Fixes in police_move.lua /
  -- police.lua (Details im Commit):
  --   F1: Ausweich-Suche waehlt die freie Richtung mit dem kleinsten
  --       Ausschlag (90° vor 180°); avoid_side nur noch Tie-Break.
  --   F2: Wandfolgen — endet ein Detour bei weiter blockierter
  --       Direktlinie, laeuft der Cop in bisheriger Richtung weiter.
  --   F3: Bei Festhaengen aktive Richtungswahl (reorient) statt nur
  --       Wegpunkt-Skip; STUCK_SKIP_TIME 1.5 s -> 1.0 s.
  -- Eigene Testwelt (Air wie Batch 2a: liquidtype-Stub-Luecke), lange
  -- Wand bei x=5 (z=-10..10, Fuss+Kopf). Check A emuliert die Engine-
  -- Integration (pos += vel*dtime, Kollision stoppt) — der Stub
  -- integriert nicht von selbst. Kein math.random-Verbrauch in diesem
  -- Block (PATROL-Bewegung ist deterministisch).
  local police_def = registered_entities["tag_agitator:police"]
  local pm = TagAgitator.police_move
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=-20, y=0, z=-20}, {x=20, y=5, z=20})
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
  for z = -10, 10 do
    wall(5, z)   -- lange Wand (Check A/D)
  end
  wall(5, 16)    -- Check C: blockt +Z
  wall(6, 15)    -- Check C: blockt +X (bevorzugte Seite)
  for x = 13, 17 do
    for z = 13, 17 do
      if not (x == 15 and z == 15) then
        wall(x, z)  -- Check F: Ring um (15,15)
      end
    end
  end
  vm:set_data(data)
  vm:write_to_map()

  local saved_players = players_list
  players_list = {}
  TagAgitator.graffiti.clear_all()
  local patrol_speed = TagAgitator.config.police_patrol_speed or 2.0

  local function cell_walkable(x, y, z)
    local d = minetest.registered_nodes[minetest.get_node({x=x, y=y, z=z}).name]
    return d and d.walkable
  end
  local cops_85 = {}
  local function make_cop(x, z)
    local o = minetest.add_entity({x=x, y=1, z=z}, "tag_agitator:police")
    local e = o and o:get_luaentity()
    if e then
      e.state = "PATROL"
      cops_85[#cops_85 + 1] = o
    end
    return o, e
  end

  -- Check A (F1+F2, Regression): Cop umrundet die Wand und erreicht den
  -- Wegpunkt innerhalb 60 s. Alt-Code: 60 s Pendeln (70 Richtungswechsel,
  -- z-Radius ~10 Nodes), Wegpunkt nie erreicht (Gegenprobe im PR).
  local oA, eA = make_cop(2, 0)
  local reachedA, posA = false, "kein Entity"
  if eA then
    eA.waypoints = {vector.new(9, 1, 0)}
    eA.waypoint_index = 1
    for i = 1, 300 do
      police_def.on_step(eA, 0.2)
      local p = oA:get_pos()
      local v = oA:get_velocity()
      local np = {x = p.x + v.x * 0.2, y = p.y + v.y * 0.2, z = p.z + v.z * 0.2}
      if not cell_walkable(math.floor(np.x), 1, math.floor(np.z)) then
        oA:set_pos(np)
      end
      local q = oA:get_pos()
      if vector.distance(q, vector.new(9, 1, 0)) < 1.0 then
        reachedA = true
        break
      end
    end
    local q = oA:get_pos()
    posA = string.format("%.1f,%.1f", q.x, q.z)
  end
  check("Issue #85: Cop umrundet lange Wand und erreicht Wegpunkt (F1+F2)",
    reachedA, "endpos=" .. posA)

  -- Check C (F1): Cop (5,1,15) ziel +Z; +Z und +X (bevorzugte Seite
  -- right) blockiert, -X frei. Neu: -X (90°). Alt: -Z (180° auf der
  -- bevorzugten Seite, bevor die andere Seite dran war).
  local oC, eC = make_cop(5, 15)
  local okC, msgC = false, "kein Entity"
  if eC then
    eC.waypoints = {vector.new(5, 1, 19)}
    eC.waypoint_index = 1
    eC.avoid_side = "right"
    police_def.on_step(eC, 0.2)
    local v = oC:get_velocity()
    okC = math.abs(v.x + patrol_speed) < 0.01 and math.abs(v.z) < 0.01
      and eC.detour ~= nil and eC.detour.x < 5
    msgC = string.format("vel=%.2f,%.2f detour=%s", v.x, v.z,
      tostring(eC.detour and (eC.detour.x .. "," .. eC.detour.z) or "keiner"))
  end
  check("Issue #85: 90-Grad-Ausweichen schlaegt 180-Grad-Umkehren (F1)",
    okC, msgC)

  -- Check D (F2): Detour endet (ddist < 0.8), Direktlinie zum Wegpunkt
  -- weiter blockiert (Wand), detour_dir frei -> Fortsetzung in
  -- detour_dir statt Loeschen. Diskriminierend gegen den Alt-Code:
  -- avoid_side "left" wuerde die F1-Suche nach dem Loeschen in +Z
  -- detouren lassen; die Fortsetzung muss dagegen in der gespeicherten
  -- detour_dir (-Z) weiterlaufen. Alt-Code: detour.z = +4 statt -4.
  local oD, eD = make_cop(4, 0)
  local okD, msgD = false, "kein Entity"
  if eD then
    eD.waypoints = {vector.new(9, 1, 0)}
    eD.waypoint_index = 1
    eD.avoid_side = "left"
    eD.detour = vector.new(4, 1, -0.5)
    eD.detour_dir = vector.new(0, 0, -1)
    eD.detour_time = 0
    police_def.on_step(eD, 0.2)
    okD = eD.detour ~= nil and eD.detour.z < -2
    msgD = tostring(eD.detour and (eD.detour.x .. "," .. eD.detour.z) or "nil")
  end
  check("Issue #85: Wandfolgen setzt Detour fort statt zu loeschen (F2)",
    okD, "detour=" .. msgD)

  -- Check B/E (F3): Festhaengender Cop (Stub integriert nicht, direkte
  -- Linie frei) -> nach 7 Schritten genau ein Skip: der erste Schritt
  -- setzt nur move_anchor, der Stuck-Timer laeuft ab Schritt 2, also
  -- 6 x 0.2 s = 1.2 s > 1.0 s. reorient setzt einen Detour (B) und der
  -- Wegpunkt wird uebersprungen (E). Alt-Code: kein Detour, Skip erst
  -- ab 1.5 s.
  local oB, eB = make_cop(0, 15)
  local okB, okE, msgB = false, false, "kein Entity"
  if eB then
    eB.waypoints = {vector.new(8, 1, 15), vector.new(0, 1, 19)}
    eB.waypoint_index = 1
    for i = 1, 7 do
      police_def.on_step(eB, 0.2)
    end
    okB = eB.detour ~= nil
    okE = eB.waypoint_index == 2
    msgB = string.format("detour=%s index=%d stuck=%.2f",
      tostring(eB.detour ~= nil), eB.waypoint_index, eB.stuck_timer or -1)
  end
  check("Issue #85: Festhaengen loest aktive Richtungswahl aus (F3)",
    okB, msgB)
  check("Issue #85: Wegpunkt-Skip schon nach 1.0 s (F3)", okE, msgB)

  -- Check F (F3, Defensivpfad): allseitig versperrt -> reorient liefert
  -- false und setzt keinen Detour (kein Umherirren im Ring).
  local oF, eF = make_cop(15, 15)
  local okF, msgF = false, "kein Entity"
  if eF then
    local ret = pm.reorient(eF)
    okF = ret == false and eF.detour == nil
    msgF = string.format("ret=%s detour=%s", tostring(ret),
      tostring(eF.detour))
  end
  check("Issue #85: Richtungswahl allseitig versperrt -> false (F3)",
    okF, msgF)

  -- Check G (F3, RETURN-Pfad): Gleiches Festhaengen im RETURN-Zustand ->
  -- reorient setzt einen Detour und enter_patrol stellt PATROL wieder her
  -- (deckt police.lua Z468 ab, den reorient-Aufruf in return_step).
  local oG, eG = make_cop(0, 15)
  local okG, msgG = false, "kein Entity"
  if eG then
    eG.state = "RETURN"
    eG.waypoints = {vector.new(8, 1, 15), vector.new(0, 1, 19)}
    eG.waypoint_index = 1
    for i = 1, 7 do
      police_def.on_step(eG, 0.2)
    end
    okG = eG.detour ~= nil and eG.state == "PATROL"
    msgG = string.format("detour=%s state=%s",
      tostring(eG.detour ~= nil), tostring(eG.state))
  end
  check("Issue #85: RETURN-Festhaengen -> Richtungswahl + Patrol (F3)",
    okG, msgG)

  for _, o in ipairs(cops_85) do
    o:remove()
  end
  players_list = saved_players
end

do
  -- Review PR #94 P2: Anflug-Matrix als Regressionstest. Beide
  -- Ausweichseiten x Startreihen z=-10..10 (42 Laeufe), Cop (2,1,z),
  -- Wegpunkt (9,1,z) hinter der langen Wand x=5, Engine-Integration
  -- emuliert. Auf dem Stand vor dem P2-Fix scheiterten 4 Laeufe
  -- (right/z1, right/z5, left/z-5, left/z-1 — diagonaler Anflug:
  -- die wandparallele Richtung liegt zwischen den 90°-Kandidaten,
  -- der Cop pendelte zwischen Wand und offenem Feld). Der Fix
  -- nimmt die vier Himmelsrichtungen als zusaetzliche Kandidaten
  -- auf (max-dot-Scoring, Details in police_move.lua).
  local police_def = registered_entities["tag_agitator:police"]
  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end
  local vm = minetest.get_voxel_manip({x=-20, y=0, z=-20}, {x=20, y=5, z=20})
  local emin, emax = vm:get_emerged_area()
  local data = vm:get_data()
  local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
  local function set_cid(x, y, z, cid)
    data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
  end
  for z = -10, 10 do
    set_cid(5, 1, z, cobble)
    set_cid(5, 2, z, cobble)
  end
  vm:set_data(data)
  vm:write_to_map()
  local saved_players = players_list
  players_list = {}
  TagAgitator.graffiti.clear_all()
  local function cell_walkable(x, y, z)
    local d = minetest.registered_nodes[minetest.get_node({x=x, y=y, z=z}).name]
    return d and d.walkable
  end
  local runs, failures, fail_msg = 0, 0, ""
  for _, side in ipairs({"right", "left"}) do
    for z = -10, 10 do
      runs = runs + 1
      local o = minetest.add_entity({x=2, y=1, z=z}, "tag_agitator:police")
      local e = o and o:get_luaentity()
      if e then
        e.state = "PATROL"
        e.avoid_side = side
        e.waypoints = {vector.new(9, 1, z)}
        e.waypoint_index = 1
        local reached = false
        for i = 1, 300 do
          police_def.on_step(e, 0.2)
          local p = o:get_pos()
          local v = o:get_velocity()
          local np = {x = p.x + v.x * 0.2, y = p.y + v.y * 0.2, z = p.z + v.z * 0.2}
          if not cell_walkable(math.floor(np.x), 1, math.floor(np.z)) then
            o:set_pos(np)
          end
          if vector.distance(o:get_pos(), vector.new(9, 1, z)) < 1.0 then
            reached = true
            break
          end
        end
        if not reached then
          failures = failures + 1
          local q = o:get_pos()
          fail_msg = fail_msg .. string.format(" %s/z%d=(%.1f,%.1f)",
            side, z, q.x, q.z)
        end
        o:remove()
      else
        failures = failures + 1
        fail_msg = fail_msg .. string.format(" %s/z%d=keinEntity", side, z)
      end
    end
  end
  check("Issue #85 Review P2: Anflug-Matrix erreicht Ziel (42 Laeufe)",
    runs == 42 and failures == 0,
    string.format("runs=%d failures=%d%s", runs, failures, fail_msg))
  players_list = saved_players
end

do
  -- Review PR #95 P2: Rebuild auf persistenter Map muss Legacy-Nodes
  -- im Bau-Volumen entfernen (Issue-#90-Folge: alte Werbetafel-Paneele
  -- in Strassenzellen wuerden mit der neuen Full-Cube-Definition als
  -- schwebende solide Bloecke haengen bleiben). Der Stub-get_voxel_
  -- manip liefert pro Aufruf frische Daten — Persistenz wird durch
  -- ein vorbefuelltes data-Array simuliert: eine alte Billboard-Node
  -- in einer offenen Strassenzelle auf ground_y + 2, die der Build
  -- nicht ueberschreibt. Nach dem Fix muss die Zelle luft sein.
  -- Faellt der Testblock ans Suite-Ende, weil build_level vm_last/
  -- vm_all schreibt (vm_last wird restauriert); build_level nutzt
  -- rng_for (eigener LCG), kein math.random — keine Folgen-Verschiebung.
  local fake = 97
  local saved_level = agitator_mapgen.LEVELS[fake]
  local cfg = {}
  for k, v in pairs(agitator_mapgen.LEVELS[1]) do
    cfg[k] = v
  end
  cfg.map = { w = 8, h = 8, rows = {
    "........", "........", "........", "........",
    "........", "........", "........", "........" } }
  agitator_mapgen.LEVELS[fake] = cfg
  local saved_vm_last = vm_last
  local saved_gvm = minetest.get_voxel_manip
  local legacy_cid = minetest.get_content_id(
    "agitator_nodes:billboard_wall_zn_regierung")
  local origin = agitator_mapgen.level_origin(fake)
  local gy = agitator_mapgen.GROUND_Y
  local lx0, lz0 = origin.x + 4, origin.z + 4
  local seeded = false
  minetest.get_voxel_manip = function(p1, p2)
    local vm = saved_gvm(p1, p2)
    if not seeded then
      seeded = true
      local emin, emax = vm:get_emerged_area()
      local W = emax.x - emin.x + 1
      local H = emax.y - emin.y + 1
      local d = vm:get_data()
      local idx = (lz0 - emin.z) * H * W + (gy + 2 - emin.y) * W
        + (lx0 - emin.x) + 1
      d[idx] = legacy_cid
    end
    return vm
  end
  local built = agitator_mapgen.build_level(fake, function() end, nil)
  minetest.get_voxel_manip = saved_gvm
  agitator_mapgen.LEVELS[fake] = saved_level
  local rec = vm_all[#vm_all]
  local function name_at(x, y, z)
    local W = rec.emax.x - rec.emin.x + 1
    local H = rec.emax.y - rec.emin.y + 1
    local idx = (z - rec.emin.z) * H * W + (y - rec.emin.y) * W
      + (x - rec.emin.x) + 1
    if idx < 1 or idx > #rec.data then
      return nil
    end
    return cid_name[rec.data[idx]] or "air"
  end
  local legacy_now = name_at(lx0, gy + 2, lz0)
  local ground_now = name_at(lx0, gy, lz0)
  vm_last = saved_vm_last
  check("Review #95 P2: Rebuild raeumt Legacy-Nodes aus dem Bau-Volumen",
    built == true and legacy_now == "air" and ground_now ~= nil
      and ground_now ~= "air",
    string.format("built=%s legacy=%s boden=%s", tostring(built),
      tostring(legacy_now), tostring(ground_now)))
end

do
  -- Issue #84: Schlag auf einen Spieler-Polizisten macht den Schlager
  -- ebenfalls zum Polizisten (analog NPC-on_punch in police.lua).
  -- Block ans Suite-Ende: play_state_sound und Passanten-Starts
  -- konsumieren math.random (Skin-Wahl) — keine Folgen-Verschiebung
  -- fuer fruehere checks. Hermetisch: eigene players_list, Epilog
  -- stellt alles wieder her.
  local cap = TagAgitator.captured
  local saved_players_list = players_list
  players_list = {}
  local names_84 = {}
  local function mkplayer(name, x, z)
    local pl = make_player(name, { x = x, y = 1, z = z })
    players_by_name[name] = pl
    players_list[#players_list + 1] = pl
    names_84[#names_84 + 1] = name
    return pl
  end
  local function punch(victim, hitter)
    for _, f in ipairs(registered_on_punchplayer) do
      f(victim, hitter, 1.0, {}, { x = 0, y = 0, z = 1 }, 1)
    end
  end
  local function widerstand_count()
    local n = 0
    for _, s in ipairs(played_sounds) do
      if s.name == "wiederstand_staatsgewalt" then
        n = n + 1
      end
    end
    return n
  end

  -- Referenz-Dauer ohne Extra (fuer den +60-s-Vergleich).
  local ref = mkplayer("r84", 5090, 5090)
  cap.start(ref, 0, "cop")
  local ref_dur = cap.debug_state("r84").duration

  -- T1 (Kernregel): Spieler-Cop als Opfer, normaler Schlager.
  local v1 = mkplayer("v84a", 5100, 5100)
  local h1 = mkplayer("h84a", 5102, 5100)
  cap.start(v1, 0, "cop")
  local v1_until = cap.debug_state("v84a").until_ts
  local snd1 = widerstand_count()
  punch(v1, h1)
  local h1_st = cap.debug_state("h84a")
  check("Issue #84: Schlag auf Spieler-Cop macht Schlager zum Cop",
    h1_st ~= nil and h1_st.mode == "cop" and cap.is_cop("h84a"),
    tostring(h1_st and h1_st.mode))
  check("Issue #84: Dauer wie NPC-Regel (+60 s)",
    h1_st ~= nil and h1_st.duration == ref_dur + 60,
    string.format("dur=%s ref=%s", tostring(h1_st and h1_st.duration),
      tostring(ref_dur)))
  check("Issue #84: Opfer-Cop bleibt unveraendert",
    cap.is_cop("v84a")
      and cap.debug_state("v84a").until_ts == v1_until,
    tostring(cap.debug_state("v84a")
      and cap.debug_state("v84a").until_ts))
  check("Issue #84: Widerstands-Sound ertoent",
    widerstand_count() == snd1 + 1,
    string.format("%d -> %d", snd1, widerstand_count()))

  -- T2: Passanten-Opfer (Verhaftung) loest nichts aus.
  local v2 = mkplayer("v84b", 5110, 5100)
  local h2 = mkplayer("h84b", 5112, 5100)
  cap.start(v2, 0, "passant")
  local snd2 = widerstand_count()
  punch(v2, h2)
  check("Issue #84: Passanten-Opfer loest nichts aus",
    not cap.is_captured("h84b") and widerstand_count() == snd2,
    string.format("hitter_captured=%s snd=%d/%d",
      tostring(cap.is_captured("h84b")), snd2, widerstand_count()))

  -- T3: normales Opfer (nicht captured) loest nichts aus.
  local v3 = mkplayer("v84c", 5120, 5100)
  local h3 = mkplayer("h84c", 5122, 5100)
  local snd3 = widerstand_count()
  punch(v3, h3)
  check("Issue #84: Normalos-Opfer loest nichts aus",
    not cap.is_captured("h84c") and widerstand_count() == snd3,
    string.format("hitter_captured=%s snd=%d/%d",
      tostring(cap.is_captured("h84c")), snd3, widerstand_count()))

  -- T4: bereits gefangener Schlager (Passant) bleibt ausgeschlossen.
  local v4 = mkplayer("v84d", 5130, 5100)
  local h4 = mkplayer("h84d", 5132, 5100)
  cap.start(v4, 0, "cop")
  cap.start(h4, 0, "passant")
  local h4_until = cap.debug_state("h84d").until_ts
  local snd4 = widerstand_count()
  punch(v4, h4)
  local h4_st = cap.debug_state("h84d")
  check("Issue #84: Gefangener Schlager bleibt ausgeschlossen",
    h4_st ~= nil and h4_st.mode == "passant"
      and h4_st.until_ts == h4_until and widerstand_count() == snd4,
    string.format("mode=%s until=%s/%s snd=%d/%d",
      tostring(h4_st and h4_st.mode), tostring(h4_st and h4_st.until_ts),
      tostring(h4_until), snd4, widerstand_count()))

  -- T5: bereits Cop-Schlager wird nicht erneut gestartet (kein Refresh).
  local v5 = mkplayer("v84e", 5140, 5100)
  local h5 = mkplayer("h84e", 5142, 5100)
  cap.start(v5, 0, "cop")
  cap.start(h5, 0, "cop")
  local h5_until = cap.debug_state("h84e").until_ts
  local snd5 = widerstand_count()
  punch(v5, h5)
  check("Issue #84: Cop-Schlager ohne Refresh",
    cap.debug_state("h84e") ~= nil
      and cap.debug_state("h84e").until_ts == h5_until
      and widerstand_count() == snd5,
    string.format("until=%s/%s snd=%d/%d",
      tostring(cap.debug_state("h84e")
        and cap.debug_state("h84e").until_ts),
      tostring(h5_until), snd5, widerstand_count()))

  -- T6: Nicht-Spieler auf einer Seite loest nichts aus (White-box).
  local fake_np = { is_player = function() return false end,
    get_player_name = function() return "npc84" end,
    get_pos = function() return { x = 0, y = 0, z = 0 } end }
  local v6 = mkplayer("v84f", 5150, 5100)
  cap.start(v6, 0, "cop")
  local v6_until = cap.debug_state("v84f").until_ts
  local snd6 = widerstand_count()
  punch(v6, fake_np)
  punch(fake_np, v6)
  check("Issue #84: Nicht-Spieler ignoriert",
    not cap.is_captured("npc84")
      and cap.debug_state("v84f").until_ts == v6_until
      and widerstand_count() == snd6,
    string.format("npc_captured=%s snd=%d/%d",
      tostring(cap.is_captured("npc84")), snd6, widerstand_count()))

  -- T7 (Review PR #96 P3): weibliches Opfer hoert die _w-Variante
  -- des Widerstands-Sounds (wie self.female beim NPC-Pendant).
  local v7 = mkplayer("v84g", 5160, 5100)
  local h7 = mkplayer("h84g", 5162, 5100)
  v7:get_meta():set_string("agitator_gender", "f")
  cap.start(v7, 0, "cop")
  local snd7 = #played_sounds
  punch(v7, h7)
  local last_sound = played_sounds[#played_sounds]
  check("Issue #84 Review P3: Weibliches Opfer hoert _w-Sound",
    #played_sounds == snd7 + 1 and last_sound ~= nil
      and last_sound.name == "wiederstand_staatsgewalt_w"
      and cap.is_cop("h84g"),
    string.format("sound=%s neu=%d hitter_cop=%s",
      tostring(last_sound and last_sound.name),
      #played_sounds - snd7, tostring(cap.is_cop("h84g"))))

  -- Epilog: alle Testspieler freigeben und austragen.
  for _, name in ipairs(names_84) do
    local pl = players_by_name[name]
    if pl and cap.is_captured(name) then
      cap.release(pl)
    end
    players_by_name[name] = nil
  end
  players_list = saved_players_list
end

do
  -- Issue #91: Polizei-Patrouillen-Tempo als Level-Parameter
  -- (! polizei_tempo in der Level-Datei). Kette: Mapgen parst das Meta
  -- nach LEVELS[i].police_speed (nil = kein Override), agitator_core
  -- reicht es in spawn_cops als drittes Argument an police.spawn durch,
  -- das es als luaentity.patrol_speed am Cop setzt; patrol_step,
  -- search_step und return_step lesen ueber current_patrol_speed(self)
  -- (Feld schlaegt globale Config, Config schlaegt Default 2.0).
  -- Bewegung in Luft-Welt (vm_last = nil) wie Batch 6c: ueber Boden
  -- waere jede Zelle im Stub "blocked" (liquidtype-Stub-Luecke).
  local police_def = registered_entities["tag_agitator:police"]
  local saved_plist = players_list
  local saved_vm = vm_last
  local saved_patrol = TagAgitator.config.police_patrol_speed
  players_list = {}
  vm_last = nil
  TagAgitator.graffiti.clear_all()

  -- A) Mapgen: Meta geparst (Level 4 hat ! polizei_tempo: 2.6),
  -- ohne Angabe nil (Level 2) — kein Override.
  check("Issue #91: Level-Meta polizei_tempo geparst (Level 4 = 2.6)",
    agitator_mapgen.LEVELS[4].police_speed == 2.6,
    tostring(agitator_mapgen.LEVELS[4].police_speed))
  check("Issue #91: Level ohne Tempo ohne Override (Level 2 = nil)",
    agitator_mapgen.LEVELS[2].police_speed == nil,
    tostring(agitator_mapgen.LEVELS[2].police_speed))

  -- B) Weiss-Box am Cop (Luft): Feld schlaegt Config, Config schlaegt
  -- Default — dreistufig in PATROL, zusaetzlich der RETURN-Zweig.
  local function cop_vel_z91(state, speed_field, speed_cfg)
    TagAgitator.config.police_patrol_speed = speed_cfg
    local o = minetest.add_entity({x=5100, y=1, z=5100}, "tag_agitator:police")
    local e = o and o:get_luaentity()
    if not e then return nil end
    e.patrol_speed = speed_field
    e.waypoints = { vector.new(5100, 1, 5110) }
    e.waypoint_index = 1
    e.state = state
    police_def.on_step(e, 0.2)
    local v = o:get_velocity()
    o:remove()
    return v.z
  end
  local vz_feld = cop_vel_z91("PATROL", 3.0, 5.0)
  local vz_cfg = cop_vel_z91("PATROL", nil, 5.0)
  local vz_def = cop_vel_z91("PATROL", nil, nil)
  check("Issue #91: Cop-Feld schlaegt Config, Config schlaegt Default",
    vz_feld ~= nil and math.abs(vz_feld - 3.0) < 0.01
      and vz_cfg ~= nil and math.abs(vz_cfg - 5.0) < 0.01
      and vz_def ~= nil and math.abs(vz_def - 2.0) < 0.01,
    string.format("feld=%s config=%s default=%s",
      tostring(vz_feld), tostring(vz_cfg), tostring(vz_def)))
  local vz_ret = cop_vel_z91("RETURN", 3.0, 5.0)
  check("Issue #91: Level-Tempo gilt auch im RETURN-Zweig",
    vz_ret ~= nil and math.abs(vz_ret - 3.0) < 0.01,
    tostring(vz_ret))

  -- C) police.spawn reicht das Tempo als Feld am Cop durch
  -- (direkter Aufruf mit drittem Argument).
  local ok_c, o91 = pcall(TagAgitator.police.spawn, {x=5120, y=1, z=5120},
    { vector.new(5120, 1, 5130) }, 3.0)
  local e91 = ok_c and o91 and o91:get_luaentity() or nil
  check("Issue #91: police.spawn setzt patrol_speed am Cop",
    e91 ~= nil and e91.patrol_speed == 3.0,
    string.format("ok=%s feld=%s", tostring(ok_c),
      tostring(e91 and e91.patrol_speed)))
  if ok_c and o91 then o91:remove() end

  -- D) Integration ueber start_level: fake LEVELS[97] mit der echten
  -- Level-4-Karte, aber police_speed=3.0 und cops=1; die globale Config
  -- steht auf 5.0. Der gespawnte Cop muss das Level-Tempo tragen
  -- (Feld 3.0) und in der Luft-Welt damit laufen (v ~ 3.0, nicht 5.0).
  TagAgitator.config.police_patrol_speed = 5.0
  agitator_mapgen.LEVELS[97] = {
    time_limit = 60, required_symbols = 1, cops = 1, civilians = 0,
    symbol_abstand = 0, players_min = 1, players_max = 0,
    police_speed = 3.0,
    map = agitator_mapgen.LEVELS[4].map,
  }
  agitator.level.running = false
  local ok91, started91 = pcall(agitator.start_level, 97)
  local ent91 = nil
  for _, obj in ipairs(objects_list) do
    local ent = obj:get_luaentity()
    local pos = obj:get_pos()
    if not obj.removed and ent and ent.name == "tag_agitator:police"
        and pos and pos.x >= 28800 and pos.x < 28928 then
      ent91 = ent
      break
    end
  end
  local feld91, vel91 = nil, nil
  if ent91 then
    feld91 = ent91.patrol_speed
    local p91 = ent91.object:get_pos()
    ent91.waypoints = { vector.new(p91.x, p91.y, p91.z + 10) }
    ent91.waypoint_index = 1
    ent91.state = "PATROL"
    vm_last = nil  -- Luft-Welt fuer die Bewegung (liquidtype-Luecke)
    police_def.on_step(ent91, 0.2)
    vel91 = ent91.object:get_velocity().z
  end
  check("Issue #91: Levelstart gibt Tempo an Cop durch (Feld 3.0, v~3.0)",
    ok91 and started91 == true and feld91 == 3.0
      and vel91 ~= nil and math.abs(vel91 - 3.0) < 0.01,
    string.format("ok=%s feld=%s v=%s",
      tostring(started91), tostring(feld91), tostring(vel91)))

  -- Epilog: aufraeumen.
  agitator_mapgen.LEVELS[97] = nil
  agitator.current_level = nil
  agitator.level.running = false
  TagAgitator.config.police_patrol_speed = saved_patrol
  players_list = saved_plist
  vm_last = saved_vm
  if ent91 and ent91.object and not ent91.object.removed then
    ent91.object:remove()
  end
end

do
  -- Issue #104: Level-Skins ("! skin: <name>"). Die Karten-Zeichen
  -- behalten ihre Funktion, nur die Material-Auswahl kommt aus der
  -- Skin-Palette. Default-Skin = bisheriges Mapping, d. h. Bestands-
  -- level und Fake-Level ohne skin-Angabe muessen unveraendert bauen.
  local mg = agitator_mapgen
  local saved_vm_104 = vm_last

  -- 1) resolve_skin: nil/leer -> default, bekannt -> Name,
  --    unbekannt -> Warnung + default.
  check("Issue #104: resolve_skin nil/leer -> default",
    mg.resolve_skin(nil) == "default" and mg.resolve_skin("") == "default",
    string.format("%s/%s", tostring(mg.resolve_skin(nil)),
      tostring(mg.resolve_skin(""))))
  check("Issue #104: resolve_skin industrie bleibt industrie",
    mg.resolve_skin("industrie") == "industrie",
    tostring(mg.resolve_skin("industrie")))
  check("Issue #104: resolve_skin unbekannt -> default",
    mg.resolve_skin("gibtsnicht") == "default",
    tostring(mg.resolve_skin("gibtsnicht")))

  -- 2) "! skin: industrie" wird aus der Level-Datei geparst.
  local p104 = os.tmpname()
  local fh104 = assert(io.open(p104, "w"))
  fh104:write("! skin: industrie\n###\n#.#\n###\n")
  fh104:close()
  local m104 = mg.parse_level_file(p104)
  os.remove(p104)
  check("Issue #104: ! skin: industrie landet im Meta",
    m104 and m104.meta["skin"] == "industrie",
    tostring(m104 and m104.meta["skin"]))

  -- 3) Default-Palette entspricht exakt dem bisherigen Mapping.
  local pal = mg.skin_palette("default")
  check("Issue #104: Default-Palette = Bestands-Mapping",
    pal.ground_default == "sidewalk"
      and pal.ground["-"] == "asphalt" and pal.ground["C"] == "asphalt"
      and pal.ground["N"] == "asphalt" and pal.ground[","] == "cobble"
      and pal.ground["X"] == "cobble_trim" and pal.ground["G"] == "grass"
      and pal.ground["T"] == "grass" and pal.ground["H"] == "courtyard"
      and pal.ground["#"] == "base"
      and pal.spray_base == "rusticated" and pal.spray_wall == "facade"
      and pal.sockel == "rusticated" and pal.cornice == "cornice"
      and pal.roof == "roof" and pal.perimeter == "perimeter"
      and #pal.walls == 6 and pal.walls[1] == "wall_cream",
    string.format("default=%s spray=%s roof=%s walls=%d",
      tostring(pal.ground_default), tostring(pal.spray_wall),
      tostring(pal.roof), #pal.walls))

  -- 4)+5) Integration: identische Mini-Karte, einmal mit Skin
  -- "industrie" (LEVELS[96]), einmal ohne skin (LEVELS[95]).
  -- Testzellen liegen bewusst NICHT neben "-" (Bordstein-Logik
  -- ueberschreibt strassennahe Boden-Zellen, das ist Funktion und
  -- kein Skin-Thema) und die H-Zelle hat keine Strassen-Char-Nachbarn
  -- (kein Tuer-Ausschnitt/Pflasterweg).
  local rows104 = {
    "#########",
    "#.......#",
    "#.-...-.#",
    "#.......#",
    "#H.S....#",
    "#.......#",
    "#..,....#",
    "#.......#",
    "#########",
  }
  local function bau104(idx, skin)
    mg.LEVELS[idx] = { skin = skin,
      map = { w = 9, h = 9, meta = {}, rows = rows104 } }
    local ret = mg.build_level(idx, function() end)
    local o = mg.level_origin(idx)
    local function nm(x, y, z)
      return minetest.get_node(vector.new(o.x + x, y, o.z + z)).name
    end
    local col = {}
    for y = 0, 21 do
      col[nm(1, y, 4)] = true  -- H-Saeule (1,4) ueber alle Hoehen
    end
    local erg = {
      ret = ret,
      punkt = nm(5, 0, 6),     -- '.' Boden (5,6)
      strasse = nm(2, 0, 2),   -- '-' Boden (2,2)
      platz = nm(3, 0, 6),     -- ',' Boden (3,6)
      h_boden = nm(1, 0, 4),   -- 'H' Boden (1,4)
      s_boden = nm(3, 0, 4),   -- 'S' Boden (3,4) = ground_default
      s_sockel = nm(3, 1, 4),  -- 'S' Basis (ground_y+1)
      s_wand = nm(3, 2, 4),    -- 'S' Spruehflaeche (ground_y+2)
      h_saeule = col,
      perimeter = nm(0, 1, 0),
    }
    mg.LEVELS[idx] = nil
    return erg
  end
  local ind = bau104(96, "industrie")
  local def = bau104(95, nil)

  local residential = {
    ["agitator_nodes:wall_cream"] = true, ["agitator_nodes:wall_ochre"] = true,
    ["agitator_nodes:wall_terra"] = true, ["agitator_nodes:wall_slate"] = true,
    ["agitator_nodes:facade"] = true, ["agitator_nodes:facade2"] = true,
  }
  local function colhat(saeule, name)
    return saeule[name] == true
  end
  local function hat_wohnwand(saeule)
    for n in pairs(residential) do
      if saeule[n] then
        return true
      end
    end
    return false
  end

  check("Issue #104: Industrie-Skin baut Fabrik-Materialien",
    ind.ret == true
      and ind.punkt == "agitator_nodes:concrete"
      and ind.strasse == "agitator_nodes:asphalt"
      and ind.platz == "agitator_nodes:gravel"
      and ind.h_boden == "agitator_nodes:concrete"
      and ind.s_boden == "agitator_nodes:concrete"
      and ind.s_sockel == "agitator_nodes:factory_wall"
      and ind.s_wand == "agitator_nodes:gate_metal"
      and colhat(ind.h_saeule, "agitator_nodes:factory_wall")
      and colhat(ind.h_saeule, "agitator_nodes:roof_shed")
      and not hat_wohnwand(ind.h_saeule),
    string.format("ret=%s .=%s ,=%s S=%s/%s H=%s/%s wohnwand=%s",
      tostring(ind.ret), tostring(ind.punkt), tostring(ind.platz),
      tostring(ind.s_sockel), tostring(ind.s_wand),
      tostring(colhat(ind.h_saeule, "agitator_nodes:factory_wall")),
      tostring(colhat(ind.h_saeule, "agitator_nodes:roof_shed")),
      tostring(hat_wohnwand(ind.h_saeule))))

  check("Issue #103: Industrie-Perimeter nutzt Backsteinmauer",
    ind.perimeter == "agitator_nodes:perimeter_brick",
    tostring(ind.perimeter))

  check("Issue #104: Ohne Skin bleibt Bestands-Mapping (Regression)",
    def.ret == true
      and def.perimeter == "agitator_nodes:perimeter"
      and def.punkt == "agitator_nodes:sidewalk"
      and def.strasse == "agitator_nodes:asphalt"
      and def.platz == "agitator_nodes:cobble"
      and def.h_boden == "agitator_nodes:courtyard"
      and def.s_boden == "agitator_nodes:sidewalk"
      and def.s_sockel == "agitator_nodes:rusticated"
      and def.s_wand == "agitator_nodes:facade"
      and hat_wohnwand(def.h_saeule)
      and colhat(def.h_saeule, "agitator_nodes:roof"),
    string.format("ret=%s .=%s ,=%s S=%s/%s wohnwand=%s dach=%s rand=%s",
      tostring(def.ret), tostring(def.punkt), tostring(def.platz),
      tostring(def.s_sockel), tostring(def.s_wand),
      tostring(hat_wohnwand(def.h_saeule)),
      tostring(colhat(def.h_saeule, "agitator_nodes:roof")),
      tostring(def.perimeter)))

  vm_last = saved_vm_104
end

do
  local mg = agitator_mapgen
  local saved_vm_fr = vm_last
  local rows_fr = {}
  for z = 0, 16 do
    local row = {}
    for x = 0, 16 do row[x + 1] = "." end
    rows_fr[z + 1] = table.concat(row)
  end
  local function put_fr(x, z, c)
    local row = rows_fr[z + 1]
    rows_fr[z + 1] = row:sub(1, x) .. c .. row:sub(x + 2)
  end
  for i = 0, 16 do
    put_fr(i, 0, "#")
    put_fr(i, 16, "#")
    put_fr(0, i, "#")
    put_fr(16, i, "#")
  end
  for z = 2, 4 do
    for x = 2, 8 do put_fr(x, z, "F") end
  end
  put_fr(8, 3, "S")
  put_fr(10, 10, "R")

  local function bau_fr(idx, skin)
    mg.LEVELS[idx] = { skin = skin,
      map = { w = 17, h = 17, meta = {}, rows = rows_fr } }
    local ret = mg.build_level(idx, function() end)
    local o = mg.level_origin(idx)
    local function nm(x, y, z)
      return minetest.get_node(vector.new(o.x + x, y, o.z + z)).name
    end
    local erg = {
      ret = ret,
      f_ground = nm(5, 0, 3), f_wall = nm(5, 7, 3),
      f_cornice = nm(6, 8, 2), f_roof = nm(5, 9, 3),
      f_air = nm(5, 10, 3), f_raised = nm(3, 10, 3),
      f_window = nm(6, 6, 2), s_gate = nm(8, 2, 3),
      r_ground = nm(10, 0, 10), r_shaft = nm(10, 16, 10),
      r_edge = nm(13, 1, 10), r_corner = nm(13, 1, 13),
      r_band = nm(10, 17, 10), r_cap = nm(10, 18, 10),
      r_rim = nm(14, 18, 10), r_out = nm(15, 18, 10),
      r_above = nm(10, 19, 10),
    }
    mg.LEVELS[idx] = nil
    return erg
  end
  local ind_fr = bau_fr(94, "industrie")
  local def_fr = bau_fr(93, nil)

  check("Issue #103: F baut Fabrikmaterialien und Sheddach",
    ind_fr.ret == true
      and ind_fr.f_ground == "agitator_nodes:concrete"
      and ind_fr.f_wall == "agitator_nodes:factory_wall"
      and ind_fr.f_cornice == "agitator_nodes:factory_wall"
      and ind_fr.f_roof == "agitator_nodes:roof_shed"
      and ind_fr.f_raised == "agitator_nodes:roof_shed"
      and ind_fr.s_gate == "agitator_nodes:gate_metal",
    string.format("ret=%s boden=%s wand=%s dach=%s tor=%s",
      tostring(ind_fr.ret), tostring(ind_fr.f_ground),
      tostring(ind_fr.f_wall), tostring(ind_fr.f_roof),
      tostring(ind_fr.s_gate)))

  check("Issue #103: F Default bleibt im Bestands-Material",
    def_fr.ret == true
      and def_fr.f_ground == "agitator_nodes:courtyard"
      and def_fr.f_wall == "agitator_nodes:wall_cream"
      and def_fr.f_cornice == "agitator_nodes:cornice"
      and def_fr.f_roof == "agitator_nodes:roof"
      and def_fr.f_raised == "agitator_nodes:roof"
      and def_fr.s_gate == "agitator_nodes:facade",
    string.format("ret=%s boden=%s wand=%s krans=%s dach=%s tor=%s",
      tostring(def_fr.ret), tostring(def_fr.f_ground),
      tostring(def_fr.f_wall), tostring(def_fr.f_cornice),
      tostring(def_fr.f_roof), tostring(def_fr.s_gate)))

  check("Issue #103: F Geometrie mit Fensterband und Dachstaffel",
    ind_fr.f_air == "air" and def_fr.f_air == "air"
      and ind_fr.f_window == "agitator_nodes:window"
      and def_fr.f_window == "agitator_nodes:window"
      and ind_fr.f_raised == "agitator_nodes:roof_shed"
      and def_fr.f_raised == "agitator_nodes:roof",
    string.format("luft=%s/%s fenster=%s/%s staffel=%s/%s",
      tostring(ind_fr.f_air), tostring(def_fr.f_air),
      tostring(ind_fr.f_window), tostring(def_fr.f_window),
      tostring(ind_fr.f_raised), tostring(def_fr.f_raised)))

  check("Issue #103: R baut runden Industrieschornstein",
    ind_fr.r_ground == "agitator_nodes:concrete"
      and ind_fr.r_shaft == "agitator_nodes:factory_wall"
      and ind_fr.r_edge == "agitator_nodes:factory_wall"
      and ind_fr.r_band == "agitator_nodes:asphalt"
      and ind_fr.r_cap == "agitator_nodes:asphalt"
      and ind_fr.r_rim == "agitator_nodes:factory_wall",
    string.format("boden=%s schaft=%s band=%s kappe=%s kranz=%s",
      tostring(ind_fr.r_ground), tostring(ind_fr.r_shaft),
      tostring(ind_fr.r_band), tostring(ind_fr.r_cap),
      tostring(ind_fr.r_rim)))

  check("Issue #103: R Default nutzt Bestands-Material",
    def_fr.r_ground == "agitator_nodes:courtyard"
      and def_fr.r_shaft == "agitator_nodes:rusticated"
      and def_fr.r_edge == "agitator_nodes:rusticated"
      and def_fr.r_band == "agitator_nodes:asphalt"
      and def_fr.r_cap == "agitator_nodes:asphalt"
      and def_fr.r_rim == "agitator_nodes:cornice",
    string.format("boden=%s schaft=%s band=%s kappe=%s kranz=%s",
      tostring(def_fr.r_ground), tostring(def_fr.r_shaft),
      tostring(def_fr.r_band), tostring(def_fr.r_cap),
      tostring(def_fr.r_rim)))

  check("Issue #103: R Kreisform und Hoehenlimit",
    ind_fr.r_corner == "air" and def_fr.r_corner == "air"
      and ind_fr.r_out == "air" and def_fr.r_out == "air"
      and ind_fr.r_above == "air" and def_fr.r_above == "air"
      and ind_fr.r_edge == "agitator_nodes:factory_wall"
      and def_fr.r_edge == "agitator_nodes:rusticated",
    string.format("ecke=%s/%s ausserhalb=%s/%s darueber=%s/%s",
      tostring(ind_fr.r_corner), tostring(def_fr.r_corner),
      tostring(ind_fr.r_out), tostring(def_fr.r_out),
      tostring(ind_fr.r_above), tostring(def_fr.r_above)))

  vm_last = saved_vm_fr
end

do
  local mg = agitator_mapgen
  local saved_vm_actual = vm_last
  local cfg1 = mg.LEVELS[1]
  check("Issue #103: Levelreihenfolge und Tutorial-Meta",
    cfg1.time_limit == 480 and cfg1.required_symbols == 3
      and cfg1.cops == 3 and cfg1.civilians == 6
      and cfg1.skin == "industrie" and cfg1.police_speed == 1.8
      and mg.LEVELS[2].time_limit == 300
      and mg.LEVELS[3].time_limit == 360
      and mg.LEVELS[4].time_limit == 420
      and mg.LEVELS[4].tageszeit == 0.95,
    string.format("L1=%d/%s/%.1f L2=%d L3=%d L4=%d/%.2f",
      cfg1.time_limit, tostring(cfg1.skin), cfg1.police_speed,
      mg.LEVELS[2].time_limit, mg.LEVELS[3].time_limit,
      mg.LEVELS[4].time_limit, mg.LEVELS[4].tageszeit))

  mg.build_level(1, function() end)
  local origin_actual = mg.level_origin(1)
  local function nm_actual(x, y, z)
    return minetest.get_node(vector.new(
      origin_actual.x + x, y, origin_actual.z + z)).name
  end
  local points_actual = mg.street_points(1)
  local first_actual = points_actual[1]
  check("Issue #103: Streetpoint-Fallback und Marker am echten Level",
    #points_actual > 0 and first_actual ~= nil
      and minetest.get_node(vector.new(first_actual.x, 0, first_actual.z)).name
        == "agitator_nodes:asphalt"
      and #mg.cop_spawns(1) == 3 and #mg.civilian_spawns(1) == 6,
    string.format("points=%d first=%s cops=%d passanten=%d",
      #points_actual, tostring(first_actual and minetest.pos_to_string(first_actual)),
      #mg.cop_spawns(1), #mg.civilian_spawns(1)))

  check("Issue #103: Grosse Fabrikhalle ist 10 Nodes hoch und hohl",
    nm_actual(64, 10, 47) == "agitator_nodes:factory_wall"
      and nm_actual(64, 10, 60) == "air"
      and nm_actual(112, 7, 60) == "agitator_nodes:factory_wall"
      and nm_actual(64, 11, 60) == "agitator_nodes:roof_shed"
      and nm_actual(64, 12, 60) == "air",
    string.format("wand=%s innen=%s dach=%s darueber=%s",
      tostring(nm_actual(64, 10, 47)), tostring(nm_actual(64, 10, 60)),
      tostring(nm_actual(64, 11, 60)), tostring(nm_actual(64, 12, 60))))

  check("Issue #103: Schornstein am echten Level bis Node 18",
    nm_actual(64, 16, 20) == "agitator_nodes:factory_wall"
      and nm_actual(64, 17, 20) == "agitator_nodes:asphalt"
      and nm_actual(64, 18, 20) == "agitator_nodes:asphalt"
      and nm_actual(68, 18, 20) == "agitator_nodes:factory_wall"
      and nm_actual(64, 19, 20) == "air",
    string.format("y16=%s y17=%s y18=%s rim=%s y19=%s",
      tostring(nm_actual(64, 16, 20)), tostring(nm_actual(64, 17, 20)),
      tostring(nm_actual(64, 18, 20)), tostring(nm_actual(68, 18, 20)),
      tostring(nm_actual(64, 19, 20))))

  local gates_actual = true
  for _, pos in ipairs({{64, 74, 60, 74}, {22, 60, 22, 64}, {80, 47, 84, 47}}) do
    for y = 1, 4 do
      if nm_actual(pos[1], y, pos[2]) ~= "agitator_nodes:gate_metal"
        or nm_actual(pos[3], y, pos[4]) ~= "agitator_nodes:gate_metal" then
        gates_actual = false
      end
    end
  end
  check("Issue #103: Hallentor-Rahmen beidseitig ab Boden mit finaler Textur",
    gates_actual, tostring(gates_actual))

  vm_last = saved_vm_actual
end

do
  local mg = agitator_mapgen
  local saved_vm_shift = vm_last
  local saved_players_shift = players_list
  local saved_objects_shift = #objects_list
  local saved_painter_speed = TagAgitator.config.painter_speed

  mg.build_level(3, function() end)
  local origin_shift = mg.level_origin(3)
  local function node_shift(x, y, z)
    return minetest.get_node(vector.new(
      origin_shift.x + x, y, origin_shift.z + z)).name
  end
  check("Issue #103: Haus-Tuer und Pflasterweg am Marktviertel",
    node_shift(22, 1, 29) == "air"
      and node_shift(22, 2, 29) == "air"
      and node_shift(22, 0, 30) == "agitator_nodes:cobble"
      and node_shift(22, 0, 31) == "agitator_nodes:cobble",
    string.format("tuer=%s/%s weg=%s/%s",
      node_shift(22, 1, 29), node_shift(22, 2, 29),
      node_shift(22, 0, 30), node_shift(22, 0, 31)))

  local cobble_shift
  for id, name in pairs(cid_name) do
    if name == "agitator_nodes:cobble" then cobble_shift = id end
  end
  local vm_shift = minetest.get_voxel_manip(
    {x=5980, y=0, z=5980}, {x=6120, y=4, z=6120})
  local emin_shift, emax_shift = vm_shift:get_emerged_area()
  local data_shift = vm_shift:get_data()
  local w_shift = emax_shift.x - emin_shift.x + 1
  local h_shift = emax_shift.y - emin_shift.y + 1
  local function set_shift(x, y, z, cid)
    data_shift[(z - emin_shift.z) * w_shift * h_shift
      + (y - emin_shift.y) * w_shift + (x - emin_shift.x) + 1] = cid
  end
  for x = 5980, 6120 do
    for z = 5980, 6120 do
      set_shift(x, 0, z, cobble_shift)
    end
  end
  set_shift(6000, 1, 6001, cobble_shift)
  set_shift(6000, 2, 6001, cobble_shift)
  vm_shift:set_data(data_shift)
  vm_shift:write_to_map()

  TagAgitator.config.painter_speed = 1.6
  local key_shift = minetest.pos_to_string(vector.new(6000, 1, 6001))
  TagAgitator.graffiti.storage[key_shift] = {
    pos = vector.new(6000, 1, 6001), dir = vector.new(0, 0, 1),
  }
  local painter_object_shift = minetest.add_entity(
    {x=6000, y=1, z=6000}, "tag_agitator:painter", key_shift)
  local painter_shift = painter_object_shift:get_luaentity()
  registered_entities["tag_agitator:painter"].on_step(painter_shift, 0.5)
  local painter_pos_shift = painter_object_shift:get_pos()
  check("Issue #103: Maler weicht seitlich aus",
    math.abs(painter_pos_shift.x - 5999.2) < 0.001
      and math.abs(painter_pos_shift.z - 6000) < 0.001,
    string.format("pos=%.3f,%.3f", painter_pos_shift.x, painter_pos_shift.z))
  TagAgitator.graffiti.storage[key_shift] = nil
  TagAgitator.painter.clear_summon(key_shift)

  players_list = {}
  local cop_shift = make_player("copshift", {x=6100, y=1, z=6100})
  local state_shift = {ai = {
    state = "patrol", yaw = 0, wp_index = 1,
    waypoints = {vector.new(6100, 1, 6100), vector.new(6100, 1, 6110)},
    lost_timer = 0, suspicion_timer = 0, target_name = nil,
    last_known = nil, target = nil, target_age = 0,
  }}
  TagAgitator.cop_ai.ai_step(cop_shift, state_shift, 0.1)
  local cop_pos_shift = cop_shift:get_pos()
  check("Issue #103: Cop-Wegpunktwechsel bei Nulldistanz",
    state_shift.ai.wp_index == 2
      and math.abs(cop_pos_shift.x - 6100) < 0.001
      and math.abs(cop_pos_shift.z - 6100) < 0.001,
    string.format("index=%d pos=%.3f,%.3f", state_shift.ai.wp_index,
      cop_pos_shift.x, cop_pos_shift.z))

  for i = #objects_list, saved_objects_shift + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  players_list = saved_players_shift
  TagAgitator.config.painter_speed = saved_painter_speed
  vm_last = saved_vm_shift
end

do
  local mg = agitator_mapgen
  local saved_vm_seed = vm_last
  local function geometry_hash_seed(level)
    mg.build_level(level, function() end)
    local origin = mg.level_origin(level)
    local hash, modulus = 12345, 2147483647
    for z = 0, 127 do
      for y = -1, 21 do
        for x = 0, 127 do
          local cid = node_at(origin.x + x, y, origin.z + z)
          local name = cid_name[cid] or "air"
          for i = 1, #name do
            hash = (hash * 65599 + name:byte(i)) % modulus
          end
          hash = (hash * 65599 + 45) % modulus
        end
      end
    end
    return hash
  end
  local function route_hash_seed(level)
    local origin = mg.level_origin(level)
    local route = mg.patrol_route(level,
      vector.new(origin.x + 2, 1, origin.z + 1), 1)
    local text = tostring(route and #route or -1) .. ";"
    if route then
      for _, waypoint in ipairs(route) do
        text = text .. string.format("%.0f,%.0f;",
          waypoint.x - origin.x, waypoint.z - origin.z)
      end
    end
    local hash, modulus = 12345, 2147483647
    for i = 1, #text do
      hash = (hash * 65599 + text:byte(i)) % modulus
    end
    return hash
  end
  check("Review PR #106 P2: Kartenseeds fuer Bestandslevel",
    mg.LEVELS[1].seed == 1 and mg.LEVELS[2].seed == 1
      and mg.LEVELS[3].seed == 2 and mg.LEVELS[4].seed == 3,
    string.format("seeds=%s/%s/%s/%s", tostring(mg.LEVELS[1].seed),
      tostring(mg.LEVELS[2].seed), tostring(mg.LEVELS[3].seed),
      tostring(mg.LEVELS[4].seed)))
  local geometry2, geometry3, geometry4 = geometry_hash_seed(2),
    geometry_hash_seed(3), geometry_hash_seed(4)
  local route2, route3, route4 = route_hash_seed(2),
    route_hash_seed(3), route_hash_seed(4)
  check("Review PR #106 P2: Shift erhaelt Voxel-Geometrie und Routen",
    geometry2 == 2052678371 and geometry3 == 526787882
      and geometry4 == 1865919884 and route2 == 598861076
      and route3 == 1894994976 and route4 == 470504527,
    string.format("geo=%d/%d/%d route=%d/%d/%d",
      geometry2, geometry3, geometry4, route2, route3, route4))
  vm_last = saved_vm_seed
end

do
  local mg = agitator_mapgen
  local saved_vm_gates = vm_last
  mg.build_level(1, function() end)
  local origin_gates = mg.level_origin(1)
  local function nm_gate(x, y, z)
    return minetest.get_node(vector.new(
      origin_gates.x + x, y, origin_gates.z + z)).name
  end
  local cases = {
    { name = "Sued", sx = 64, sz = 74, ox = 0, oz = 1,
      cells = { { 63, 74 }, { 62, 74 }, { 61, 74 } },
      inward = { { 63, 73 }, { 62, 73 }, { 61, 73 } },
      deep = { { 63, 72 }, { 62, 72 }, { 61, 72 } },
      beyond = { 60, 74 } },
    { name = "West", sx = 22, sz = 60, ox = 1, oz = 0,
      cells = { { 22, 61 }, { 22, 62 }, { 22, 63 } },
      inward = { { 21, 61 }, { 21, 62 }, { 21, 63 } },
      deep = { { 20, 61 }, { 20, 62 }, { 20, 63 } },
      beyond = { 22, 64 } },
    { name = "Nord", sx = 80, sz = 47, ox = 0, oz = -1,
      cells = { { 81, 47 }, { 82, 47 }, { 83, 47 } },
      inward = { { 81, 48 }, { 82, 48 }, { 83, 48 } },
      deep = { { 81, 49 }, { 82, 49 }, { 83, 49 } },
      beyond = { 84, 47 } },
  }
  for _, case in ipairs(cases) do
    local open = nm_gate(case.sx + case.ox, 1, case.sz + case.oz) == "air"
      and nm_gate(case.sx + case.ox, 2, case.sz + case.oz) == "air"
    for y = 1, 4 do
      open = open and nm_gate(case.sx, y, case.sz) == "agitator_nodes:gate_metal"
        and nm_gate(case.beyond[1], y, case.beyond[2]) == "agitator_nodes:gate_metal"
    end
    open = open and nm_gate(case.sx, 5, case.sz) ~= "agitator_nodes:gate_metal"
      and nm_gate(case.beyond[1], 5, case.beyond[2]) ~= "agitator_nodes:gate_metal"
    for index, cell in ipairs(case.cells) do
      local inside = case.inward[index]
      local deep = case.deep[index]
      for y = 1, 4 do
        open = open and nm_gate(cell[1], y, cell[2]) == "air"
          and nm_gate(inside[1], y, inside[2]) == "air"
          and nm_gate(deep[1], y, deep[2]) == "air"
      end
      open = open and nm_gate(cell[1], 0, cell[2]) == "agitator_nodes:concrete"
        and nm_gate(cell[1], 5, cell[2]) ~= "air"
    end
    check("Review PR #106 P2: Hallentor " .. case.name .. " ist 3x4 begehbar und beidseitig 4 hoch",
      open, case.name)
  end

  local hills_ok = true
  for _, center in ipairs({{14, 18}, {114, 18}, {14, 110}, {114, 110}}) do
    for y = 0, 6 do
      hills_ok = hills_ok and nm_gate(center[1], y, center[2])
        == "agitator_nodes:gravel"
    end
    hills_ok = hills_ok and nm_gate(center[1], 7, center[2]) == "air"
      and nm_gate(center[1] + 6, 1, center[2]) == "agitator_nodes:gravel"
      and nm_gate(center[1] + 6, 2, center[2]) == "air"
      and nm_gate(center[1] + 7, 1, center[2]) == "air"
  end
  check("Industrie: Vier Schotterhuegel maximal sechs Nodes hoch",
    hills_ok, tostring(hills_ok))

  local small_hills_ok = true
  for _, center in ipairs({{46, 95}, {82, 95}}) do
    for y = 0, 4 do
      small_hills_ok = small_hills_ok and nm_gate(center[1], y, center[2])
        == "agitator_nodes:gravel"
    end
    small_hills_ok = small_hills_ok and nm_gate(center[1], 5, center[2]) == "air"
      and nm_gate(center[1] + 4, 1, center[2]) == "agitator_nodes:gravel"
      and nm_gate(center[1] + 4, 2, center[2]) == "air"
      and nm_gate(center[1] + 5, 1, center[2]) == "air"
  end
  check("Industrie: Zwei kleine Schotterhuegel maximal vier Nodes hoch",
    small_hills_ok, tostring(small_hills_ok))
  vm_last = saved_vm_gates
end

do
  local mg = agitator_mapgen
  local cfg5 = mg.LEVELS[5]
  check("Level 5 Stadtpark: produktiv geladen",
    cfg5 ~= nil and cfg5.time_limit == 420
      and cfg5.required_symbols == 8 and cfg5.cops == 7
      and cfg5.civilians == 18 and cfg5.symbol_abstand == 24
      and cfg5.players_min == 2 and cfg5.players_max == 6
      and cfg5.seed == 5 and cfg5.tageszeit == 0.5
      and cfg5.police_speed == 2.0 and cfg5.skin == "default"
      and cfg5.map.w == 128 and cfg5.map.h == 128,
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg5 ~= nil)))

  local cops5, civilians5 = mg.cop_spawns(5), mg.civilian_spawns(5)
  local points5 = mg.street_points(5)
  local first5 = cops5[1]
  local route5 = first5 and mg.patrol_route(5, first5, 1) or nil
  check("Level 5 Stadtpark: Marker und Patrouillenroute",
    #cops5 == 7 and #civilians5 == 18 and #points5 > 0
      and route5 ~= nil and #route5 >= 2,
    string.format("cops=%d civilians=%d points=%d route=%d",
      #cops5, #civilians5, #points5, route5 and #route5 or -1))

  local saved_vm5 = vm_last
  local spawn5 = nil
  mg.build_level(5, function(spawn) spawn5 = spawn end)
  local origin5 = mg.level_origin(5)
  local function nm5(x, y, z)
    return minetest.get_node(vector.new(origin5.x + x, y, origin5.z + z)).name
  end
  local walls5 = spawn5 ~= nil and vector.distance(spawn5,
    vector.new(origin5.x + 64, 1, origin5.z + 88)) < 0.01
  for _, pos in ipairs({{44, 31}, {84, 31}, {54, 54}, {74, 74},
      {24, 48}, {104, 48}, {24, 80}, {104, 80}}) do
    walls5 = walls5 and nm5(pos[1], 1, pos[2]) == "agitator_nodes:rusticated"
    for y = 2, 4 do
      walls5 = walls5 and nm5(pos[1], y, pos[2]) == "agitator_nodes:facade"
    end
    walls5 = walls5 and nm5(pos[1], 5, pos[2]) == "air"
  end
  check("Level 5 Stadtpark: Spawn und acht Spruehwaende gebaut", walls5,
    string.format("spawn=%s", tostring(spawn5)))
  local buildings5 = true
  for _, pos in ipairs({{38, 20}, {78, 20}, {38, 93}, {50, 103}}) do
    buildings5 = buildings5 and nm5(pos[1], 1, pos[2]) == "agitator_nodes:rusticated"
  end
  buildings5 = buildings5 and nm5(45, 0, 109) == "agitator_nodes:cobble"
  check("Level 5 Stadtpark: drei Gebaeude und Gartenhausweg", buildings5,
    string.format("gartenhaus=%s weg=%s", nm5(38, 1, 93), nm5(45, 0, 109)))

  local function voxel_key5(x, z) return z * 128 + x end
  local function free_cell5(x, z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then return false end
    return nm5(x, 0, z) ~= "air" and nm5(x, 1, z) == "air"
      and nm5(x, 2, z) == "air"
  end
  local free_voxels5 = {}
  for z = 0, 127 do
    for x = 0, 127 do
      if free_cell5(x, z) then free_voxels5[voxel_key5(x, z)] = true end
    end
  end
  local reached_voxels5 = {}
  local queue5 = {}
  local start_key5 = voxel_key5(64, 88)
  if free_voxels5[start_key5] then
    reached_voxels5[start_key5] = true
    queue5[1] = {64, 88}
  end
  local head5 = 1
  while queue5[head5] do
    local cur = queue5[head5]
    head5 = head5 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key5(nx, nz)
      if nx >= 0 and nx < 128 and nz >= 0 and nz < 128
        and free_voxels5[key] and not reached_voxels5[key] then
        reached_voxels5[key] = true
        queue5[#queue5 + 1] = {nx, nz}
      end
    end
  end
  local doors5 = nm5(44, 1, 28) == "air" and nm5(44, 2, 28) == "air"
    and nm5(84, 1, 28) == "air" and nm5(84, 2, 28) == "air"
    and nm5(44, 1, 103) == "air" and nm5(44, 2, 103) == "air"
    and reached_voxels5[voxel_key5(44, 27)] == true
    and reached_voxels5[voxel_key5(84, 27)] == true
    and reached_voxels5[voxel_key5(44, 102)] == true
  check("Level 5 Stadtpark: Tueren und Innenraeume im Voxelgitter erreichbar", doors5,
    string.format("cafe=%s/%s pavillon=%s/%s gartenhaus=%s/%s",
      tostring(nm5(44, 1, 28)), tostring(reached_voxels5[voxel_key5(44, 27)]),
      tostring(nm5(84, 1, 28)), tostring(reached_voxels5[voxel_key5(84, 27)]),
      tostring(nm5(44, 1, 103)), tostring(reached_voxels5[voxel_key5(44, 102)])))
  local free_count5, reached_count5 = 0, 0
  for key in pairs(free_voxels5) do
    free_count5 = free_count5 + 1
    if reached_voxels5[key] then reached_count5 = reached_count5 + 1 end
  end
  check("Level 5 Stadtpark: Gesamtes freies Voxelgitter zusammenhaengend",
    free_count5 == 15527 and reached_count5 == free_count5,
    string.format("free=%d reached=%d unreachable=%d",
      free_count5, reached_count5, free_count5 - reached_count5))
  vm_last = saved_vm5

  local menu5 = make_player("stadtpark_menu", {x=0, y=20, z=0})
  players_by_name["stadtpark_menu"] = menu5
  local saved_shown5 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu5, "agitator:levels", { level_sel = "Level 5" })
  end
  local last5 = shown_formspecs[#shown_formspecs]
  check("Level 5 Stadtpark: Menue mit Meta und Minimap",
    last5 ~= nil and last5.spec:find("agitator_mapgen_minimap_level5.png", 1, true) ~= nil
      and last5.spec:find("Zeit: 7:00", 1, true) ~= nil
      and last5.spec:find("Symbole: 8", 1, true) ~= nil
      and last5.spec:find("Cops: 7", 1, true) ~= nil
      and last5.spec:find("Passanten: 18", 1, true) ~= nil
      and last5.spec:find("Karte fuer 2 bis 6 Spieler ausgelegt.", 1, true) ~= nil
      and last5.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last5 and last5.spec:sub(1, 240)))
  shown_formspecs = saved_shown5
  players_by_name["stadtpark_menu"] = nil

  local saved_players5, saved_pending5 = players_list, pending
  local saved_random5 = math.random
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(4)
  agitator.level.running = true
  agitator.win_level()
  local planned5 = #pending > 0 and agitator.current_level == 4
  for _, p in ipairs(pending) do p.f() end
  local advanced5 = agitator.current_level == 5 and agitator.level.running == true
  check("Level 5 Stadtpark: Auto-Advance von Level 4", planned5 and advanced5,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned5), tostring(advanced5), tostring(agitator.current_level)))
  math.random = saved_random5
  players_list, pending = saved_players5, saved_pending5
end

do
  local mg = agitator_mapgen
  local cfg6 = mg.LEVELS[6]
  check("Level 6 Altstadt: produktiv geladen",
    #mg.LEVELS == 10 and cfg6 ~= nil and cfg6.time_limit == 420
      and cfg6.required_symbols == 7 and cfg6.cops == 8
      and cfg6.civilians == 25 and cfg6.symbol_abstand == 20
      and cfg6.players_min == 3 and cfg6.players_max == 8
      and cfg6.seed == 6 and cfg6.tageszeit == 0.75
      and cfg6.police_speed == 3.0 and cfg6.skin == "altstadt"
      and cfg6.house_floors == 2 and mg.LEVELS[5].house_floors == nil
      and cfg6.house_doors == "closed" and mg.LEVELS[5].house_doors == "open"
      and cfg6.map.w == 128 and cfg6.map.h == 128,
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg6 ~= nil)))

  local cops6, civilians6 = mg.cop_spawns(6), mg.civilian_spawns(6)
  local points6 = mg.street_points(6)
  local routes6 = #cops6 == 8 and #civilians6 == 25 and #points6 > 0
  for index, pos in ipairs(cops6) do
    local route = mg.patrol_route(6, pos, index)
    routes6 = routes6 and route ~= nil and #route >= 2
  end
  check("Level 6 Altstadt: Marker und alle Patrouillenrouten", routes6,
    string.format("cops=%d civilians=%d points=%d routes=%s",
      #cops6, #civilians6, #points6, tostring(routes6)))

  local saved_vm6 = vm_last
  local spawn6 = nil
  mg.build_level(6, function(spawn) spawn6 = spawn end)
  local origin6 = mg.level_origin(6)
  local function nm6(x, y, z)
    return minetest.get_node(vector.new(origin6.x + x, y, origin6.z + z)).name
  end
  local walls6 = spawn6 ~= nil and vector.distance(spawn6,
    vector.new(origin6.x + 66, 1, origin6.z + 64)) < 0.01
  local lanterns6 = true
  local spray_count6, lantern_count6 = 0, 0
  local wall_bad6 = "none"
  for z = 0, 127 do
    local row = cfg6.map.rows[z + 1]
    for x = 0, 127 do
      local c = row:sub(x + 1, x + 1)
      if c == "S" then
        spray_count6 = spray_count6 + 1
        local wall_ok = nm6(x, 1, z) == "agitator_nodes:rusticated"
        for y = 2, 4 do
          wall_ok = wall_ok and nm6(x, y, z) == "agitator_nodes:fachwerk"
        end
        wall_ok = wall_ok and nm6(x, 5, z) == "air"
        if not wall_ok and wall_bad6 == "none" then
          wall_bad6 = string.format("%d,%d nodes=%s/%s/%s/%s/%s",
            x, z, nm6(x, 1, z), nm6(x, 2, z), nm6(x, 3, z),
            nm6(x, 4, z), nm6(x, 5, z))
        end
        walls6 = walls6 and wall_ok
      elseif c == "L" then
        lantern_count6 = lantern_count6 + 1
        for y = 1, 3 do
          lanterns6 = lanterns6 and nm6(x, y, z) == "agitator_nodes:lantern_post"
        end
        lanterns6 = lanterns6 and nm6(x, 4, z) == "agitator_nodes:lantern_on"
          and nm6(x, 5, z) == "air"
      end
    end
  end
  check("Level 6 Altstadt: Spawn und 28 Spruehwaende gebaut",
    walls6 and spray_count6 == 28,
    string.format("spawn=%s local=%d,%d,%d walls=%d bad=%s", tostring(spawn6),
      spawn6 and spawn6.x - origin6.x or -1,
      spawn6 and spawn6.y or -1, spawn6 and spawn6.z - origin6.z or -1,
      spray_count6, wall_bad6))

  local function map_char6(x, z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then return "#" end
    return cfg6.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  local house_cells6, narrow6, trees6 = 0, 0, 0
  local ground_bad6 = "none"
  for z = 0, 127 do
    for x = 0, 127 do
      local c = map_char6(x, z)
      if c == "H" then
        house_cells6 = house_cells6 + 1
        if nm6(x, 0, z) == "air" and ground_bad6 == "none" then
          ground_bad6 = string.format("%d,%d", x, z)
        end
      elseif c == "," then
        local horizontal = map_char6(x - 1, z) == "H"
          and map_char6(x + 1, z) == "H"
        local vertical = map_char6(x, z - 1) == "H"
          and map_char6(x, z + 1) == "H"
        if horizontal or vertical then narrow6 = narrow6 + 1 end
      end
      if nm6(x, 1, z) == "agitator_nodes:tree_trunk" then
        trees6 = trees6 + 1
      end
    end
  end
  check("Level 6 Altstadt: 10060 H-Zellen ohne Ein-Zellen-Luecken",
    house_cells6 == 10060 and narrow6 == 0 and ground_bad6 == "none",
    string.format("H=%d enge=%d boden=%s", house_cells6, narrow6, ground_bad6))
  check("Level 6 Altstadt: 11 Hofbaeume in sicheren H-Regionen",
    trees6 == 11, tostring(trees6))
  check("Level 6 Altstadt: 14 Laternen gebaut",
    lanterns6 and lantern_count6 == 14,
    string.format("lanterns=%d ok=%s", lantern_count6, tostring(lanterns6)))

  local function exterior_wall6(x, z)
    return map_char6(x, z) == "H" and (map_char6(x - 1, z) ~= "H"
      or map_char6(x + 1, z) ~= "H" or map_char6(x, z - 1) ~= "H"
      or map_char6(x, z + 1) ~= "H")
  end
  local exterior6, height_bad6 = 0, "none"
  for z = 0, 127 do
    for x = 0, 127 do
      if exterior_wall6(x, z) then
        exterior6 = exterior6 + 1
        if (nm6(x, 5, z) ~= "agitator_nodes:fachwerk"
          or nm6(x, 8, z) ~= "agitator_nodes:cornice"
          or nm6(x, 9, z) ~= "agitator_nodes:roof"
          or nm6(x, 11, z) ~= "air") and height_bad6 == "none" then
          height_bad6 = string.format("%d,%d nodes=%s/%s/%s/%s", x, z,
            nm6(x, 5, z), nm6(x, 8, z), nm6(x, 9, z), nm6(x, 11, z))
        end
      end
    end
  end
  check("Level 6 Altstadt: genau zwei Fachwerk-Geschosse",
    exterior6 == 1828 and height_bad6 == "none",
    string.format("exterior=%d height=%s", exterior6, height_bad6))

  local window_names6 = {
    "agitator_nodes:window_altstadt",
    "agitator_nodes:window_altstadt_curtain",
    "agitator_nodes:window_altstadt_dark",
    "agitator_nodes:window_altstadt_lit",
  }
  local window_counts6, old_windows6 = {}, 0
  for _, y in ipairs({3, 7}) do
    for z = 0, 127 do
      for x = 0, 127 do
        if exterior_wall6(x, z) then
          local name = nm6(x, y, z)
          if name == "agitator_nodes:window"
            or name == "agitator_nodes:window_lit" then
            old_windows6 = old_windows6 + 1
          end
          if name:find("window_altstadt", 1, true) then
            local k = name .. "@" .. y
            window_counts6[k] = (window_counts6[k] or 0) + 1
          end
        end
      end
    end
  end
  local windows_ok6 = old_windows6 == 0
    and registered_nodes["agitator_nodes:window_altstadt_lit"].light_source == 6
  local window_detail6 = {}
  for _, name in ipairs(window_names6) do
    local lower = window_counts6[name .. "@3"] or 0
    local upper = window_counts6[name .. "@7"] or 0
    windows_ok6 = windows_ok6 and lower > 0 and upper > 0
    window_detail6[#window_detail6 + 1] = string.format("%s=%d/%d",
      name:match("([^:]+)$"), lower, upper)
  end
  check("Level 6 Altstadt: vier Fensterarten in beiden Geschossen",
    windows_ok6, table.concat(window_detail6, ",")
      .. string.format(" old=%d", old_windows6))

  local function voxel_key6(x, z) return z * 128 + x end
  local function free_cell6(x, z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then return false end
    return nm6(x, 0, z) ~= "air" and nm6(x, 1, z) == "air"
      and nm6(x, 2, z) == "air"
  end
  local free_voxels6 = {}
  for z = 0, 127 do
    for x = 0, 127 do
      if free_cell6(x, z) then free_voxels6[voxel_key6(x, z)] = true end
    end
  end
  local reached_voxels6 = {}
  local queue6 = {}
  local start_key6 = voxel_key6(66, 64)
  if free_voxels6[start_key6] then
    reached_voxels6[start_key6] = true
    queue6[1] = {66, 64}
  end
  local head6 = 1
  while queue6[head6] do
    local cur = queue6[head6]
    head6 = head6 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key6(nx, nz)
      if nx >= 0 and nx < 128 and nz >= 0 and nz < 128
        and free_voxels6[key] and not reached_voxels6[key] then
        reached_voxels6[key] = true
        queue6[#queue6 + 1] = {nx, nz}
      end
    end
  end
  local doors6, door_count6 = true, 0
  local door_bad6 = "none"
  for _, pos in ipairs({
      {5, 8, 5, 9}, {10, 54, 10, 55}, {10, 104, 10, 105},
      {5, 112, 5, 111}, {42, 20, 42, 21}, {44, 64, 44, 65},
      {44, 104, 44, 105}, {52, 100, 52, 99}, {78, 20, 78, 21},
      {87, 48, 87, 49}, {92, 106, 92, 107}, {84, 100, 84, 99},
      {115, 58, 115, 59}, {115, 106, 115, 107}, {120, 8, 120, 9},
      {120, 114, 120, 113}}) do
    local dx, dz, ox, oz = pos[1], pos[2], pos[3], pos[4]
    local ix, iz = dx - (ox - dx), dz - (oz - dz)
    local inside_key = voxel_key6(ix, iz)
    local closed = nm6(dx, 1, dz) == "agitator_nodes:door_lower"
      and nm6(dx, 2, dz) == "agitator_nodes:door_upper"
    local outside = nm6(ox, 1, oz) == "air" and nm6(ox, 2, oz) == "air"
      and reached_voxels6[voxel_key6(ox, oz)] == true
    local sealed = not free_voxels6[inside_key] or not reached_voxels6[inside_key]
    local ok = closed and outside and sealed
    if not ok and door_bad6 == "none" then
      door_bad6 = string.format(
        "%d,%d -> %d,%d nodes=%s/%s outside=%s inside=%s",
        dx, dz, ox, oz, nm6(dx, 1, dz), nm6(dx, 2, dz),
        tostring(outside), tostring(reached_voxels6[inside_key]))
    end
    doors6 = doors6 and ok
    door_count6 = door_count6 + 1
  end
  check("Level 6 Altstadt: 16 geschlossene Tueren mit Textur",
    doors6 and door_count6 == 16, door_bad6)

  local interiors6, interior_bad6 = true, "none"
  for z = 0, 127 do
    for x = 0, 127 do
      local key = voxel_key6(x, z)
      if map_char6(x, z) == "H" and free_voxels6[key]
        and reached_voxels6[key] then
        interiors6 = false
        if interior_bad6 == "none" then
          interior_bad6 = string.format("%d,%d erreicht", x, z)
        end
      end
    end
  end
  check("Level 6 Altstadt: H-Innenraeume sind geschlossen",
    interiors6, interior_bad6)

  local free_count6, reached_count6, sealed_count6 = 0, 0, 0
  local outside_samples6 = {}
  for z = 0, 127 do
    for x = 0, 127 do
      local key = voxel_key6(x, z)
      if free_voxels6[key] then
        free_count6 = free_count6 + 1
        if reached_voxels6[key] then
          reached_count6 = reached_count6 + 1
        else
          sealed_count6 = sealed_count6 + 1
          if map_char6(x, z) ~= "H" and #outside_samples6 < 12 then
            outside_samples6[#outside_samples6 + 1] = string.format(
              "%d,%d:%s", x, z, map_char6(x, z))
          end
        end
      end
    end
  end
  check("Level 6 Altstadt: Aussenwege zusammenhaengend und Innenraeume zu",
    free_count6 == 13953 and reached_count6 == 5774
      and sealed_count6 == 8179 and #outside_samples6 == 0,
    string.format("free=%d reached=%d sealed=%d outside=%s",
      free_count6, reached_count6, sealed_count6,
      table.concat(outside_samples6, ",")))

  local wander6 = agitator_npcs.wander
  local home6 = civilians6[1]
  local sealed6 = vector.new(origin6.x + 4, 1, origin6.z + 29)
  wander6.reset_navigation(6)
  check("Level 6 Passanten: Aussen- und Innenzellen werden unterschieden",
    home6 ~= nil and wander6.is_reachable_spot(home6, 6, home6)
      and free_voxels6[voxel_key6(4, 29)]
      and not reached_voxels6[voxel_key6(4, 29)]
      and not wander6.is_reachable_spot(sealed6, 6, home6),
    string.format("home=%s sealed_free=%s sealed_reached=%s",
      tostring(home6 ~= nil and wander6.is_reachable_spot(home6, 6, home6)),
      tostring(free_voxels6[voxel_key6(4, 29)]),
      tostring(reached_voxels6[voxel_key6(4, 29)])))
  local saved_civilians6b = agitator_mapgen.civilian_spawns
  local saved_random6b = math.random
  local saved_objects6b = #objects_list
  agitator_mapgen.civilian_spawns = function() return {sealed6} end
  math.random = function(a, b)
    if a == -6 and b == 6 then return -6 end
    if a ~= nil and b == nil then return 1 end
    return 0.5
  end
  local sealed_spawned6b = agitator_npcs.spawn_civilians(6, 1)
  agitator_mapgen.civilian_spawns = saved_civilians6b
  math.random = saved_random6b
  for i = #objects_list, saved_objects6b + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  check("Level 6 Passanten: Versiegelte Basis wird nicht als Fallback gespawnt",
    sealed_spawned6b == 0 and #objects_list == saved_objects6b,
    string.format("spawned=%d objects=%d/%d", sealed_spawned6b,
      #objects_list, saved_objects6b))

  local vm_ground6 = vm_last
  local ground_index6 = (home6.z - vm_ground6.emin.z) * vm_ground6.W
    * vm_ground6.H + (0 - vm_ground6.emin.y) * vm_ground6.W
    + (home6.x - vm_ground6.emin.x) + 1
  local saved_ground6 = vm_ground6.data[ground_index6]
  local outside6 = vector.new(origin6.x + 129, 1, origin6.z + 11)
  local outside_ground_index6 = (outside6.z - vm_ground6.emin.z)
    * vm_ground6.W * vm_ground6.H + (0 - vm_ground6.emin.y) * vm_ground6.W
    + (outside6.x - vm_ground6.emin.x) + 1
  local saved_outside_ground6 = vm_ground6.data[outside_ground_index6]
  vm_ground6.data[outside_ground_index6] = saved_ground6
  wander6.reset_navigation(6)
  local outside_rejected6 = not wander6.is_reachable_spot(outside6, 6, home6)
  vm_ground6.data[outside_ground_index6] = saved_outside_ground6
  wander6.reset_navigation(6)
  local collision_key6 = voxel_key6(129, 11)
  local invalid_level_rejected6 = not wander6.is_reachable_spot(home6, 999, home6)
  local wrong_height_rejected6 = not wander6.is_reachable_spot(
    vector.new(home6.x, 2, home6.z), 6, home6)
  local outside_home_rejected6 = not wander6.is_reachable_spot(home6, 6,
    vector.new(origin6.x - 1, 1, home6.z))
  check("Level 6 Passanten: Kartenrand wird abgelehnt",
    outside_rejected6 and invalid_level_rejected6 and wrong_height_rejected6
      and outside_home_rejected6 and collision_key6 == voxel_key6(1, 12)
      and reached_voxels6[collision_key6]
      and vm_ground6.data[outside_ground_index6] == saved_outside_ground6,
    string.format("rejected=%s level=%s height=%s home=%s collision=%s reached=%s restored=%s",
      tostring(outside_rejected6), tostring(invalid_level_rejected6),
      tostring(wrong_height_rejected6), tostring(outside_home_rejected6),
      tostring(collision_key6 == voxel_key6(1, 12)),
      tostring(reached_voxels6[collision_key6]),
      tostring(vm_ground6.data[outside_ground_index6] == saved_outside_ground6)))

  vm_ground6.data[ground_index6] = 0
  wander6.reset_navigation(6)
  local ground_rejected6 = not wander6.is_reachable_spot(home6, 6, home6)
  vm_ground6.data[ground_index6] = saved_ground6
  wander6.reset_navigation(6)
  local spawn_ground_index6 = (spawn6.z - vm_ground6.emin.z) * vm_ground6.W
    * vm_ground6.H + (0 - vm_ground6.emin.y) * vm_ground6.W
    + (spawn6.x - vm_ground6.emin.x) + 1
  local saved_spawn_ground6 = vm_ground6.data[spawn_ground_index6]
  vm_ground6.data[spawn_ground_index6] = 0
  wander6.reset_navigation(6)
  local spawn_ground_rejected6 = not wander6.is_reachable_spot(home6, 6, home6)
  vm_ground6.data[spawn_ground_index6] = saved_spawn_ground6
  wander6.reset_navigation(6)
  check("Level 6 Passanten: Fehlender Boden wird abgelehnt",
    ground_rejected6 and spawn_ground_rejected6
      and vm_ground6.data[ground_index6] == saved_ground6
      and vm_ground6.data[spawn_ground_index6] == saved_spawn_ground6,
    string.format("rejected=%s spawn=%s restored=%s/%s",
      tostring(ground_rejected6), tostring(spawn_ground_rejected6),
      tostring(vm_ground6.data[ground_index6] == saved_ground6),
      tostring(vm_ground6.data[spawn_ground_index6] == saved_spawn_ground6)))

  local saved_random6n = math.random
  local random_state6n = 1
  local function random6n(a, b)
    random_state6n = (random_state6n * 74 + 39) % 2147483647
    local value = random_state6n / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then
      return 1 + math.floor(value * a)
    end
    return value
  end
  local function npc_cell_bad6(pos)
    local x = math.floor(pos.x - origin6.x)
    local z = math.floor(pos.z - origin6.z)
    if x < 0 or x >= 128 or z < 0 or z >= 128 then
      return true
    end
    return not reached_voxels6[voxel_key6(x, z)]
  end
  local function side_case6(want_valid)
    for z = 0, 127 do
      for x = 0, 127 do
        if reached_voxels6[voxel_key6(x, z)] then
          for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
            local fx, fz = x + d[1], z + d[2]
            local feet = registered_nodes[nm6(fx, 1, fz)]
            local head = registered_nodes[nm6(fx, 2, fz)]
            if (feet and feet.walkable) or (head and head.walkable) then
              local sx, sz = d[2], -d[1]
              local side = registered_nodes[nm6(x + sx, 1, z + sz)]
              if not (side and side.walkable) then
                local tx, tz = x + sx * 6, z + sz * 6
                local valid = tx >= 0 and tx < 128 and tz >= 0 and tz < 128
                  and reached_voxels6[voxel_key6(tx, tz)] == true
                if valid == want_valid then
                  return {x = x, z = z, dx = d[1], dz = d[2], tx = tx, tz = tz}
                end
              end
            end
          end
        end
      end
    end
    return nil
  end
  local function run_side_case6(case)
    local pos = vector.new(origin6.x + case.x, 1, origin6.z + case.z)
    local entity = {
      home_origin = home6,
      level_index = 6,
      block_log_timer = 999,
      happy = false,
      target = vector.new(pos.x + case.dx * 2, 1, pos.z + case.dz * 2),
      object = {get_pos = function() return pos end},
    }
    wander6.move_step(entity, pos)
    return entity.target
  end
  local valid_side6 = side_case6(true)
  local invalid_side6 = side_case6(false)
  local saved_random6s = math.random
  random_state6n = 777
  math.random = random6n
  wander6.reset_navigation(6)
  local valid_target6 = valid_side6 and run_side_case6(valid_side6) or nil
  local invalid_target6 = invalid_side6 and run_side_case6(invalid_side6) or nil
  math.random = saved_random6s
  local valid_side_ok6 = valid_side6 and valid_target6
    and valid_target6.x == origin6.x + valid_side6.tx
    and valid_target6.z == origin6.z + valid_side6.tz
  local invalid_side_ok6 = invalid_side6 and invalid_target6
    and (invalid_target6.x ~= origin6.x + invalid_side6.tx
      or invalid_target6.z ~= origin6.z + invalid_side6.tz)
    and not npc_cell_bad6(invalid_target6)
  check("Level 6 Passanten: Ausweichziele verwenden die Reachability",
    valid_side_ok6 and invalid_side_ok6,
    string.format("valid=%s invalid=%s target=%s",
      tostring(valid_side_ok6), tostring(invalid_side_ok6),
      invalid_target6 and minetest.pos_to_string(invalid_target6) or "nil"))

  local spawn_total6n, spawn_bad6n = 0, 0
  math.random = random6n
  for seed = 1, 10 do
    random_state6n = seed
    local before = #objects_list
    local spawned = agitator_npcs.spawn_civilians(6, 25)
    if spawned ~= 25 then
      spawn_bad6n = spawn_bad6n + 1
    end
    for i = before + 1, #objects_list do
      local obj = objects_list[i]
      local ent = obj and obj:get_luaentity()
      if ent and ent.name == "agitator_npcs:passant" then
        spawn_total6n = spawn_total6n + 1
        if npc_cell_bad6(obj:get_pos()) then
          spawn_bad6n = spawn_bad6n + 1
        end
      end
    end
    for i = #objects_list, before + 1, -1 do
      objects_list[i]:remove()
      objects_list[i] = nil
    end
  end
  check("Level 6 Passanten: 250 deterministische Spawns erreichen die Aussenflaeche",
    spawn_total6n == 250 and spawn_bad6n == 0,
    string.format("total=%d bad=%d", spawn_total6n, spawn_bad6n))

  local wander_total6n, wander_bad6n, wander_moved6n = 0, 0, 0
  random_state6n = 991
  for _, base in ipairs(civilians6) do
    local entity = {home_origin = base,
      object = {get_pos = function() return base end}}
    for _ = 1, 40 do
      local target = wander6.wander_target(entity)
      wander_total6n = wander_total6n + 1
      if npc_cell_bad6(target) then
        wander_bad6n = wander_bad6n + 1
      end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved6n = wander_moved6n + 1
      end
    end
  end
  math.random = saved_random6n
  check("Level 6 Passanten: 1000 Wanderziele bleiben auf der Aussenflaeche",
    wander_total6n == 1000 and wander_bad6n == 0 and wander_moved6n > 100,
    string.format("total=%d bad=%d moved=%d",
      wander_total6n, wander_bad6n, wander_moved6n))
  wander6.reset_navigation()

  local painter_key6 = "altstadt-review-route"
  local saved_storage6p = TagAgitator.graffiti.storage
  local saved_persisted6p = storage_data["graffiti"]
  local saved_objects6p = #objects_list
  local saved_random6p = math.random
  local painter_entry6 = {
    pos = vector.new(origin6.x + 1, 1, origin6.z + 9),
    dir = {x = 1, y = 0, z = 0},
  }
  TagAgitator.graffiti.storage = {[painter_key6] = painter_entry6}
  local painter_target6 = vector.new(origin6.x + 2, 1, origin6.z + 9)
  local random_values6 = {0.224444609188, 0.495901120946, 0, 0.5}
  local random_calls6 = 0
  math.random = function()
    random_calls6 = random_calls6 + 1
    return random_values6[random_calls6] or 0.5
  end
  local bad_spawn6 = TagAgitator.painter_path.find_spawn_pos(
    painter_entry6, painter_target6)
  local default_calls6 = random_calls6
  local bad_route6
  if bad_spawn6 then
    bad_route6 = TagAgitator.painter.find_path(bad_spawn6, painter_target6)
  end
  local bad_free6 = bad_spawn6
    and TagAgitator.painter_path.free_spot(bad_spawn6) or false
  local bad_cell_x6 = bad_spawn6
    and math.floor(bad_spawn6.x - origin6.x + 0.5) or -1
  local bad_cell_z6 = bad_spawn6
    and math.floor(bad_spawn6.z - origin6.z + 0.5) or -1
  local bad_char6 = map_char6(bad_cell_x6, bad_cell_z6)
  check("Level 6 Maler: Review-Spawn ist freier H-Innenraum ohne Lokalroute",
    bad_cell_x6 == 4 and bad_cell_z6 == 29 and bad_char6 == "H"
      and default_calls6 == 2 and bad_spawn6 ~= nil
      and math.abs(bad_spawn6.x - (origin6.x + 4.194982)) < 0.000001
      and math.abs(bad_spawn6.z - (origin6.z + 28.726544)) < 0.000001
      and bad_free6 and bad_route6 == nil,
    string.format("char=%s cell=%d,%d calls=%d spawn=%s free=%s route=%s",
      bad_char6, bad_cell_x6, bad_cell_z6, default_calls6,
      bad_spawn6 and string.format("%.3f,%.3f",
        bad_spawn6.x - origin6.x, bad_spawn6.z - origin6.z) or "nil",
      tostring(bad_free6), tostring(bad_route6 ~= nil)))

  random_calls6 = 0
  local called6p = TagAgitator.painter.summon_near(painter_target6)
  math.random = saved_random6p
  local painter_object6 = objects_list[#objects_list]
  local painter_entity6 = painter_object6 and painter_object6:get_luaentity()
  local painter_spawn6 = painter_object6 and painter_object6:get_pos()
  local route_retry6 = called6p and painter_entity6 ~= nil
    and painter_entity6.route ~= nil and #painter_entity6.route >= 1
    and random_calls6 == 4 and painter_spawn6 ~= nil
    and math.abs(painter_spawn6.x - (origin6.x + 21)) < 0.001
    and math.abs(painter_spawn6.z - (origin6.z + 9)) < 0.001
  check("Level 6 Maler: summon_near wechselt nach fehlender Route den Spawn",
    route_retry6,
    string.format("called=%s calls=%d spawn=%s route=%s",
      tostring(called6p), random_calls6,
      painter_spawn6 and string.format("%.3f,%.3f",
        painter_spawn6.x - origin6.x, painter_spawn6.z - origin6.z) or "nil",
      tostring(painter_entity6 and painter_entity6.route ~= nil)))

  local removed6p, removal_dist6p, removal_age6p = false, nil, nil
  if painter_entity6 then
    local painter_def6 = registered_entities["tag_agitator:painter"]
    for _ = 1, 400 do
      painter_def6.on_step(painter_entity6, 0.2)
      local pos = painter_entity6.object:get_pos()
      local dist = vector.distance(vector.new(pos.x, 0, pos.z),
        vector.new(painter_target6.x, 0, painter_target6.z))
      if not TagAgitator.graffiti.storage[painter_key6] then
        removed6p, removal_dist6p, removal_age6p = true, dist, painter_entity6.age
        break
      end
    end
  end
  check("Level 6 Maler: Anfahrt uebertuencht nah am Symbol statt per Timeout",
    removed6p and removal_dist6p < 0.8 and removal_age6p < 60,
    string.format("removed=%s dist=%s age=%s", tostring(removed6p),
      tostring(removal_dist6p), tostring(removal_age6p)))

  TagAgitator.painter.clear_summon(painter_key6)
  TagAgitator.graffiti.storage = saved_storage6p
  storage_data["graffiti"] = saved_persisted6p
  math.random = saved_random6p
  for i = #objects_list, saved_objects6p + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end

  vm_last = saved_vm6

  local menu6 = make_player("altstadt_menu", {x=0, y=20, z=0})
  players_by_name["altstadt_menu"] = menu6
  local saved_shown6 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu6, "agitator:levels", { level_sel = "Level 6" })
  end
  local last6 = shown_formspecs[#shown_formspecs]
  check("Level 6 Altstadt: Menue mit Meta und Minimap",
    last6 ~= nil and last6.spec:find("agitator_mapgen_minimap_level6.png", 1, true) ~= nil
      and last6.spec:find("Zeit: 7:00", 1, true) ~= nil
      and last6.spec:find("Symbole: 7", 1, true) ~= nil
      and last6.spec:find("Cops: 8", 1, true) ~= nil
      and last6.spec:find("Passanten: 25", 1, true) ~= nil
      and last6.spec:find("Karte fuer 3 bis 8 Spieler ausgelegt.", 1, true) ~= nil
      and last6.spec:find("Tageszeit: Daemmerung", 1, true) ~= nil,
    tostring(last6 and last6.spec:sub(1, 240)))
  shown_formspecs = saved_shown6
  players_by_name["altstadt_menu"] = nil

  local saved_players6, saved_pending6 = players_list, pending
  local saved_random6 = math.random
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(5)
  agitator.level.running = true
  agitator.win_level()
  local planned6 = #pending > 0 and agitator.current_level == 5
  for _, p in ipairs(pending) do p.f() end
  local advanced6 = agitator.current_level == 6 and agitator.level.running == true
  check("Level 6 Altstadt: Auto-Advance von Level 5", planned6 and advanced6,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned6), tostring(advanced6), tostring(agitator.current_level)))

  players_list, pending = {}, {}
  agitator.start_level(6)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  agitator.level.running = true
  agitator.win_level()
  local planned6_final = #pending > 0 and agitator.current_level == 6
  for _, p in ipairs(pending) do p.f() end
  local advanced6_final = agitator.current_level == 7
    and agitator.level.running == true
  check("Level 6 Altstadt: Auto-Advance zu Level 7",
    planned6_final and advanced6_final,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned6_final), tostring(advanced6_final),
      tostring(agitator.current_level)))
  pending = {}
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random6
  players_list, pending = saved_players6, saved_pending6
end

do
  local mg = agitator_mapgen
  local cfg7 = mg.LEVELS[7]
  check("Level 7 Plattenbau: produktiv geladen",
    #mg.LEVELS == 10 and cfg7 ~= nil and cfg7.time_limit == 540
      and cfg7.required_symbols == 9 and cfg7.cops == 12
      and cfg7.civilians == 35 and cfg7.symbol_abstand == 15
      and cfg7.players_min == 4 and cfg7.players_max == 10
      and cfg7.seed == 7 and cfg7.skin == "plattenbau"
      and cfg7.map.w == 192 and cfg7.map.h == 192
      and mg.LEVELS[6].map.w == 128 and mg.LEVELS[6].skin == "altstadt",
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg7 ~= nil)))

  local cops7, civilians7 = mg.cop_spawns(7), mg.civilian_spawns(7)
  local routes7 = #cops7 == 12 and #civilians7 == 35
  for index, pos in ipairs(cops7) do
    local route = mg.patrol_route(7, pos, index)
    routes7 = routes7 and route ~= nil and #route >= 2
  end
  check("Level 7 Plattenbau: Marker und alle Patrouillenrouten", routes7,
    string.format("cops=%d civilians=%d routes=%s",
      #cops7, #civilians7, tostring(routes7)))

  local saved_vm7 = vm_last
  local spawn7 = nil
  mg.build_level(7, function(spawn) spawn7 = spawn end)
  local origin7 = mg.level_origin(7)
  local function nm7(x, y, z)
    return minetest.get_node(vector.new(origin7.x + x, y, origin7.z + z)).name
  end
  local function map_char7(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return "#" end
    return cfg7.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  local geometry7 = spawn7 ~= nil and vector.distance(spawn7,
    vector.new(origin7.x + 80, 1, origin7.z + 80)) < 0.01
  local house_cells7, facade_cells7, open_doors7 = 0, 0, 0
  local spray_count7, lantern_count7 = 0, 0
  local geometry_bad7 = "none"
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char7(x, z)
      if c == "H" then
        house_cells7 = house_cells7 + 1
        local exterior = map_char7(x - 1, z) ~= "H"
          or map_char7(x + 1, z) ~= "H" or map_char7(x, z - 1) ~= "H"
          or map_char7(x, z + 1) ~= "H"
        if exterior then
          facade_cells7 = facade_cells7 + 1
          local base = nm7(x, 1, z)
          local face = nm7(x, 2, z)
          local open_door = base == "air" and face == "air"
          if open_door then open_doors7 = open_doors7 + 1 end
          local valid_face = face == "agitator_nodes:plattenbau"
            or face:find("agitator_nodes:billboard_wall_", 1, true) == 1
          if not open_door
            and (base ~= "agitator_nodes:rusticated" or not valid_face)
            and geometry_bad7 == "none" then
            geometry_bad7 = string.format("%d,%d nodes=%s/%s",
              x, z, base, face)
          end
        end
        if nm7(x, 0, z) == "air" and geometry_bad7 == "none" then
          geometry_bad7 = string.format("%d,%d fehlender Boden", x, z)
        end
      elseif c == "S" then
        spray_count7 = spray_count7 + 1
        local valid = nm7(x, 1, z) == "agitator_nodes:rusticated"
          and nm7(x, 5, z) == "air"
        for y = 2, 4 do
          valid = valid and nm7(x, y, z) == "agitator_nodes:plattenbau"
        end
        if not valid and geometry_bad7 == "none" then
          geometry_bad7 = string.format("S %d,%d", x, z)
        end
      elseif c == "L" then
        lantern_count7 = lantern_count7 + 1
        local valid = nm7(x, 4, z) == "agitator_nodes:lantern_on"
          and nm7(x, 5, z) == "air"
        for y = 1, 3 do
          valid = valid and nm7(x, y, z) == "agitator_nodes:lantern_post"
        end
        if not valid and geometry_bad7 == "none" then
          geometry_bad7 = string.format("L %d,%d", x, z)
        end
      end
    end
  end
  check("Level 7 Plattenbau: 25 Bloecke, Fassade, 32 S und 20 L",
    geometry7 and house_cells7 == 12009 and facade_cells7 == 2088
      and open_doors7 == 25 and nm7(23, 1, 180) == "air"
      and nm7(23, 2, 180) == "air" and spray_count7 == 32
      and lantern_count7 == 20 and geometry_bad7 == "none",
    string.format("spawn=%s H=%d facade=%d doors=%d S=%d L=%d bad=%s",
      tostring(spawn7), house_cells7, facade_cells7, open_doors7,
      spray_count7, lantern_count7, geometry_bad7))

  local function voxel_key7(x, z) return z * 192 + x end
  local function free_cell7(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return false end
    return nm7(x, 0, z) ~= "air" and nm7(x, 1, z) == "air"
      and nm7(x, 2, z) == "air"
  end
  local free_voxels7 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      if free_cell7(x, z) then free_voxels7[voxel_key7(x, z)] = true end
    end
  end
  local reached_voxels7 = {}
  local queue7 = {{80, 80}}
  reached_voxels7[voxel_key7(80, 80)] = true
  local head7 = 1
  while queue7[head7] do
    local cur = queue7[head7]
    head7 = head7 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key7(nx, nz)
      if nx >= 0 and nx < 192 and nz >= 0 and nz < 192
        and free_voxels7[key] and not reached_voxels7[key] then
        reached_voxels7[key] = true
        queue7[#queue7 + 1] = {nx, nz}
      end
    end
  end
  local free_count7, reached_count7, sealed_count7 = 0, 0, 0
  local outside_samples7 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      local key = voxel_key7(x, z)
      if free_voxels7[key] then
        free_count7 = free_count7 + 1
        if reached_voxels7[key] then
          reached_count7 = reached_count7 + 1
        else
          sealed_count7 = sealed_count7 + 1
          if map_char7(x, z) ~= "H" and #outside_samples7 < 12 then
            outside_samples7[#outside_samples7 + 1] = string.format(
              "%d,%d:%s", x, z, map_char7(x, z))
          end
        end
      end
    end
  end
  check("Level 7 Plattenbau: offene Tueren und zusammenhaengende Fluchtwege",
    free_count7 == 33800 and reached_count7 == 33800 and sealed_count7 == 0
      and #outside_samples7 == 0,
    string.format("free=%d reached=%d sealed=%d outside=%s",
      free_count7, reached_count7, sealed_count7,
      table.concat(outside_samples7, ",")))

  local saved_random7 = math.random
  local random_state7 = 1
  local function random7(a, b)
    random_state7 = (random_state7 * 74 + 39) % 2147483647
    local value = random_state7 / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then
      return 1 + math.floor(value * a)
    end
    return value
  end
  local function npc_bad7(pos)
    local x = math.floor(pos.x - origin7.x)
    local z = math.floor(pos.z - origin7.z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return true end
    return not reached_voxels7[voxel_key7(x, z)]
  end
  local saved_objects7 = #objects_list
  math.random = random7
  local spawned7 = agitator_npcs.spawn_civilians(7, 35)
  local spawn_total7, spawn_bad7 = 0, 0
  for i = saved_objects7 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total7 = spawn_total7 + 1
      if npc_bad7(obj:get_pos()) then spawn_bad7 = spawn_bad7 + 1 end
    end
  end
  check("Level 7 Plattenbau: 35 NPC-Spawns auf erreichbaren Zellen",
    spawned7 == 35 and spawn_total7 == 35 and spawn_bad7 == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned7, spawn_total7, spawn_bad7))
  for i = #objects_list, saved_objects7 + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  local wander_total7, wander_bad7, wander_moved7 = 0, 0, 0
  random_state7 = 991
  for _, base in ipairs(civilians7) do
    local entity = {home_origin = base,
      object = {get_pos = function() return base end}}
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total7 = wander_total7 + 1
      if npc_bad7(target) then wander_bad7 = wander_bad7 + 1 end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved7 = wander_moved7 + 1
      end
    end
  end
  math.random = saved_random7
  agitator_npcs.wander.reset_navigation()
  check("Level 7 Plattenbau: 700 Wanderziele bleiben im 192er-Level",
    wander_total7 == 700 and wander_bad7 == 0 and wander_moved7 > 50,
    string.format("total=%d bad=%d moved=%d",
      wander_total7, wander_bad7, wander_moved7))

  local saved_current7 = agitator.current_level
  agitator.current_level = 7
  local edge_player7 = make_player("plattenbau_edge",
    vector.new(origin7.x + 191, 1, origin7.z + 191))
  local edge_texture7 = agitator.minimap_texture(edge_player7)
  check("Level 7 Plattenbau: Bereich und HUD nutzen 192er-Grenzen",
    agitator.in_level_area(vector.new(origin7.x + 191, 1, origin7.z + 191))
      and not agitator.in_level_area(vector.new(origin7.x + 192, 1, origin7.z))
      and not agitator.in_level_area(vector.new(origin7.x, 1, origin7.z + 192))
      and edge_texture7 ~= nil and edge_texture7:find(
        "144x144:-432,-432=agitator_mapgen_minimap_level7.png", 1, true) ~= nil,
    tostring(edge_texture7 and edge_texture7:sub(1, 180)))
  agitator.current_level = saved_current7
  vm_last = saved_vm7

  local menu7 = make_player("plattenbau_menu", {x=0, y=20, z=0})
  players_by_name["plattenbau_menu"] = menu7
  local saved_shown7 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu7, "agitator:levels", { level_sel = "Level 7" })
  end
  local last7 = shown_formspecs[#shown_formspecs]
  check("Level 7 Plattenbau: Menue mit Meta und 576er-Minimap",
    last7 ~= nil and last7.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level7.png]", 1, true) ~= nil
      and last7.spec:find("Zeit: 9:00", 1, true) ~= nil
      and last7.spec:find("Symbole: 9", 1, true) ~= nil
      and last7.spec:find("Cops: 12", 1, true) ~= nil
      and last7.spec:find("Passanten: 35", 1, true) ~= nil
      and last7.spec:find("Karte fuer 4 bis 10 Spieler ausgelegt.", 1, true) ~= nil
      and last7.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last7 and last7.spec:sub(1, 240)))
  shown_formspecs = saved_shown7
  players_by_name["plattenbau_menu"] = nil

  local saved_players7, saved_pending7 = players_list, pending
  local saved_random7_final = math.random
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(7)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  local far7 = minetest.add_entity(
    vector.new(origin7.x + 191, 1, origin7.z + 191),
    "agitator_npcs:passant", "1800,1,191")
  agitator.level.running = true
  agitator.level.symbols = cfg7.required_symbols
  agitator.win_level()
  local planned7_advance = #pending > 0 and agitator.current_level == 7
    and agitator.level.running == false
  local cleanup7 = far7 ~= nil and far7.removed == true
  for _, p in ipairs(pending) do p.f() end
  local advanced7 = agitator.current_level == 8 and agitator.level.running == true
  check("Level 7 Plattenbau: Auto-Advance zu Level 8",
    planned7_advance and advanced7,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned7_advance), tostring(advanced7),
      tostring(agitator.current_level)))
  check("Level 7 Plattenbau: Cleanup erreicht die 192er-Ecke", cleanup7,
    tostring(far7 and far7.removed))
  pending = {}
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random7_final
  players_list, pending = saved_players7, saved_pending7
end

do
  local mg = agitator_mapgen
  local cfg8 = mg.LEVELS[8]
  check("Level 8 Stadion: produktiv geladen",
    #mg.LEVELS == 10 and cfg8 ~= nil and cfg8.time_limit == 600
      and cfg8.required_symbols == 10 and cfg8.cops == 15
      and cfg8.civilians == 50 and cfg8.symbol_abstand == 25
      and cfg8.players_min == 5 and cfg8.players_max == 12
      and cfg8.seed == 8 and cfg8.skin == "stadion"
      and cfg8.house_solid == nil and cfg8.map.w == 192 and cfg8.map.h == 192
      and mg.LEVELS[7].map.w == 192 and mg.LEVELS[7].skin == "plattenbau",
    string.format("levels=%d cfg=%s", #mg.LEVELS, tostring(cfg8 ~= nil)))

  local origin8 = mg.level_origin(8)
  local cops8, civilians8 = mg.cop_spawns(8), mg.civilian_spawns(8)
  local routes8 = #cops8 == 15 and #civilians8 == 50
  local min_spawn8, min_pair8, min_route8 = math.huge, math.huge, math.huge
  local bad_routes8 = {}
  for index, pos in ipairs(cops8) do
    local x, z = pos.x - origin8.x, pos.z - origin8.z
    local dx, dz = (x - 95.5) / 88, (z - 95.5) / 70
    local outside = dx * dx + dz * dz > 1
    local spawn_distance = (x - 96) ^ 2 + (z - 12) ^ 2
    min_spawn8 = math.min(min_spawn8, spawn_distance)
    for other = index + 1, #cops8 do
      local other_pos = cops8[other]
      local pair_distance = (x - other_pos.x + origin8.x) ^ 2
        + (z - other_pos.z + origin8.z) ^ 2
      min_pair8 = math.min(min_pair8, pair_distance)
    end
    local route = mg.patrol_route(8, pos, index * 131 + 7)
    local unique8, length8 = {}, 0
    if route then
      for wp = 1, #route do
        local point = route[wp]
        unique8[string.format("%.0f,%.0f", point.x, point.z)] = true
        if wp > 1 then
          length8 = length8 + vector.distance(route[wp - 1], point)
        end
      end
    end
    local unique_count8 = 0
    for _ in pairs(unique8) do unique_count8 = unique_count8 + 1 end
    local valid8 = route ~= nil and #route >= 2
      and unique_count8 >= 2 and length8 > 0
    routes8 = routes8 and outside and valid8
    if not valid8 then bad_routes8[#bad_routes8 + 1] = index end
    min_route8 = math.min(min_route8, length8)
  end
  routes8 = routes8 and min_spawn8 > 2500 and min_pair8 > 400
  check("Level 8 Stadion: 15 Cops außen verteilt, 50 Passanten und positive Routen", routes8,
    string.format("cops=%d civilians=%d routes=%s min_spawn=%.1f min_pair=%.1f min_route=%.1f bad=%s",
      #cops8, #civilians8, tostring(routes8), math.sqrt(min_spawn8),
      math.sqrt(min_pair8), min_route8, table.concat(bad_routes8, ",")))

  local saved_vm8 = vm_last
  local spawn8 = nil
  mg.build_level(8, function(spawn) spawn8 = spawn end)
  local function nm8(x, y, z)
    return minetest.get_node(vector.new(origin8.x + x, y, origin8.z + z)).name
  end
  local function map_char8(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return "#" end
    return cfg8.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  local function ellipse8(x, z, rx, rz)
    local dx, dz = (x - 95.5) / rx, (z - 95.5) / rz
    return dx * dx + dz * dz <= 1
  end
  local function tunnel_path8(x, z)
    return ellipse8(x, z, 76, 58) and not ellipse8(x, z, 72, 54)
  end
  local spawn_dx8 = (96 - 95.5) / 88
  local spawn_dz8 = (12 - 95.5) / 70
  local geometry8 = spawn8 ~= nil and vector.distance(spawn8,
    vector.new(origin8.x + 96, 1, origin8.z + 12)) < 0.01
    and spawn_dx8 * spawn_dx8 + spawn_dz8 * spawn_dz8 > 1
  local step_heights8 = {
    ["1"] = 1, ["2"] = 2, ["3"] = 3, ["4"] = 4,
    ["5"] = 5, ["6"] = 6, ["7"] = 7, ["8"] = 8,
    ["9"] = 9, ["a"] = 10, ["b"] = 11, ["c"] = 12,
    ["Q"] = 12,
  }
  local tunnel_heights8 = {
    ["d"] = 7, ["e"] = 8, ["f"] = 9,
    ["g"] = 10, ["i"] = 11, ["j"] = 12, ["q"] = 12,
  }
  local step_cells8, grass_cells8, fence_cells8 = 0, 0, 0
  local tunnel_cells8, covered_cells8, path_cells8 = 0, 0, 0
  local guard_cells8, tunnel_lantern_count8 = 0, 0
  local spray_count8, lantern_count8 = 0, 0
  local civilian_count8, civilian_outside8, civilian_inside8 = 0, 0, 0
  local civilian_path_count8 = 0
  local geometry_bad8, forbidden8, tunnel_bad8 = "none", "none", "none"
  local guard_bad8 = "none"
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char8(x, z)
      if tunnel_path8(x, z) then path_cells8 = path_cells8 + 1 end
      local height = step_heights8[c]
      if height then
        step_cells8 = step_cells8 + 1
        for y = 1, height do
          local expected = y == height and "agitator_nodes:concrete"
            or "agitator_nodes:plattenbau"
          if nm8(x, y, z) ~= expected and geometry_bad8 == "none" then
            geometry_bad8 = string.format("Stufe %s %d,%d y=%d %s",
              c, x, z, y, nm8(x, y, z))
          end
        end
        if c == "Q" then
          guard_cells8 = guard_cells8 + 1
          for y = height + 1, height + 2 do
            if nm8(x, y, z) ~= "agitator_nodes:fence" and guard_bad8 == "none" then
              guard_bad8 = string.format("Q %d,%d y=%d %s", x, z, y, nm8(x, y, z))
            end
          end
          if nm8(x, height + 3, z) ~= "air" and guard_bad8 == "none" then
            guard_bad8 = string.format("Q %d,%d oben %s", x, z, nm8(x, height + 3, z))
          end
        elseif nm8(x, height + 1, z) ~= "air" and geometry_bad8 == "none" then
          geometry_bad8 = string.format("Stufe %s %d,%d Decke", c, x, z)
        end
      elseif c == "U" then
        tunnel_cells8 = tunnel_cells8 + 1
        for y = 1, 5 do
          if nm8(x, y, z) ~= "air" and tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("U %d,%d y=%d %s", x, z, y, nm8(x, y, z))
          end
        end
        if nm8(x, 6, z) ~= "agitator_nodes:concrete"
          or nm8(x, 7, z) ~= "air" then
          if tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("U %d,%d Decke %s/%s",
              x, z, nm8(x, 6, z), nm8(x, 7, z))
          end
        end
      elseif tunnel_heights8[c] then
        local tunnel_height = tunnel_heights8[c]
        covered_cells8 = covered_cells8 + 1
        for y = 1, 5 do
          if nm8(x, y, z) ~= "air" and tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("%s %d,%d y=%d %s",
              c, x, z, y, nm8(x, y, z))
          end
        end
        if nm8(x, 6, z) ~= "agitator_nodes:concrete"
          and tunnel_bad8 == "none" then
          tunnel_bad8 = string.format("%s %d,%d Decke %s",
            c, x, z, nm8(x, 6, z))
        end
        for y = 7, tunnel_height do
          local expected = y == tunnel_height and "agitator_nodes:concrete"
            or "agitator_nodes:plattenbau"
          if nm8(x, y, z) ~= expected and tunnel_bad8 == "none" then
            tunnel_bad8 = string.format("%s %d,%d y=%d %s",
              c, x, z, y, nm8(x, y, z))
          end
        end
        if c == "q" then
          guard_cells8 = guard_cells8 + 1
          for y = tunnel_height + 1, tunnel_height + 2 do
            if nm8(x, y, z) ~= "agitator_nodes:fence" and guard_bad8 == "none" then
              guard_bad8 = string.format("q %d,%d y=%d %s", x, z, y, nm8(x, y, z))
            end
          end
          if nm8(x, tunnel_height + 3, z) ~= "air" and guard_bad8 == "none" then
            guard_bad8 = string.format("q %d,%d oben %s",
              x, z, nm8(x, tunnel_height + 3, z))
          end
        elseif nm8(x, tunnel_height + 1, z) ~= "air"
          and tunnel_bad8 == "none" then
          tunnel_bad8 = string.format("%s %d,%d oben", c, x, z)
        end
      elseif c == "Z" then
        fence_cells8 = fence_cells8 + 1
        for y = 1, 12 do
          if nm8(x, y, z) ~= "agitator_nodes:fence"
            and geometry_bad8 == "none" then
            geometry_bad8 = string.format("Zaun %d,%d y=%d %s",
              x, z, y, nm8(x, y, z))
          end
        end
        if nm8(x, 13, z) ~= "air" and geometry_bad8 == "none" then
          geometry_bad8 = string.format("Zaun %d,%d Decke", x, z)
        end
      elseif c == "G" then
        grass_cells8 = grass_cells8 + 1
        local ground = nm8(x, 0, z)
        if ((ground ~= "agitator_nodes:grass" and ground ~= "agitator_nodes:curb")
          or nm8(x, 1, z) ~= "air" or nm8(x, 2, z) ~= "air")
          and geometry_bad8 == "none" then
          geometry_bad8 = string.format("G %d,%d %s/%s/%s",
            x, z, ground, nm8(x, 1, z), nm8(x, 2, z))
        end
      elseif c == "S" then
        spray_count8 = spray_count8 + 1
        local valid = nm8(x, 1, z) == "agitator_nodes:plattenbau"
          and nm8(x, 5, z) == "air"
        for y = 2, 4 do
          valid = valid and nm8(x, y, z) == "agitator_nodes:concrete"
        end
        if not valid and geometry_bad8 == "none" then
          geometry_bad8 = string.format("S %d,%d", x, z)
        end
      elseif c == "L" or c == "l" then
        lantern_count8 = lantern_count8 + 1
        local tunnel_lantern = c == "l"
        if tunnel_lantern then tunnel_lantern_count8 = tunnel_lantern_count8 + 1 end
        local wall_adjacent = not tunnel_lantern
        if tunnel_lantern then
          wall_adjacent = false
          for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
            local neighbor = map_char8(x + d[1], z + d[2])
            if step_heights8[neighbor] or tunnel_heights8[neighbor] then
              local def = registered_nodes[nm8(x + d[1], 4, z + d[2])]
              if def and def.walkable then wall_adjacent = true end
            end
          end
        end
        local valid = wall_adjacent
          and nm8(x, 4, z) == "agitator_nodes:lantern_on"
          and nm8(x, 5, z) == "air"
        if tunnel_lantern then
          for y = 1, 3 do
            valid = valid and nm8(x, y, z) == "air"
          end
          valid = valid and nm8(x, 6, z) == "agitator_nodes:concrete"
            and nm8(x, 7, z) == "air"
        else
          for y = 1, 3 do
            valid = valid and nm8(x, y, z) == "agitator_nodes:lantern_post"
          end
        end
        if not valid and tunnel_lantern and tunnel_bad8 == "none" then
          tunnel_bad8 = string.format("l %d,%d wand=%s",
            x, z, tostring(wall_adjacent))
        elseif not valid and not tunnel_lantern and geometry_bad8 == "none" then
          geometry_bad8 = string.format("L %d,%d", x, z)
        end
      elseif c == "N" or c == "n" then
        civilian_count8 = civilian_count8 + 1
        if ellipse8(x, z, 88, 70) then
          civilian_inside8 = civilian_inside8 + 1
        else
          civilian_outside8 = civilian_outside8 + 1
        end
        if c == "n" then civilian_path_count8 = civilian_path_count8 + 1 end
        local valid = nm8(x, 1, z) == "air" and nm8(x, 2, z) == "air"
        for y = 3, 5 do
          valid = valid and nm8(x, y, z) == "air"
        end
        if c == "n" then
          valid = valid and nm8(x, 6, z) == "agitator_nodes:concrete"
            and nm8(x, 7, z) == "air"
        end
        if not valid and geometry_bad8 == "none" then
          geometry_bad8 = string.format("%s %d,%d", c, x, z)
        end
      end
      for y = 1, 14 do
        local node = nm8(x, y, z)
        if (node:find("agitator_nodes:window", 1, true) == 1
          or node:find("agitator_nodes:door_", 1, true) == 1
          or node:find("agitator_nodes:billboard_", 1, true) == 1)
          and forbidden8 == "none" then
          forbidden8 = string.format("%d,%d y=%d %s", x, z, y, node)
        end
      end
    end
  end
  check("Level 8 Stadion: Stufen 1-6/7-12 aus Plattenbau/Beton ohne Fenster/Tueren",
    geometry8 and step_cells8 == 9384 and grass_cells8 == 7300
      and fence_cells8 == 624 and spray_count8 == 32 and lantern_count8 == 40
      and civilian_count8 == 50 and civilian_outside8 == 30
      and civilian_inside8 == 20 and civilian_path_count8 == 12
      and geometry_bad8 == "none" and forbidden8 == "none",
    string.format("spawn=%s Stufen=%d G=%d Z=%d S=%d L=%d N=%d/%d/%d/%d bad=%s verboten=%s",
      tostring(spawn8), step_cells8, grass_cells8, fence_cells8,
      spray_count8, lantern_count8, civilian_count8, civilian_outside8,
      civilian_inside8, civilian_path_count8, geometry_bad8, forbidden8))

  check("Level 8 Stadion: Aeusserer Rang mit 628 Gitter-Zellen gesichert",
    guard_cells8 == 628 and guard_bad8 == "none",
    string.format("guard=%d bad=%s", guard_cells8, guard_bad8))

  check("Level 8 Stadion: Tunnel begehbar, ueberdacht und mit 16 Laternen",
    path_cells8 == 1640 and tunnel_cells8 == 1612 and covered_cells8 == 200
      and tunnel_lantern_count8 == 16 and tunnel_bad8 == "none",
    string.format("path=%d U=%d zugaenge=%d L=%d bad=%s",
      path_cells8, tunnel_cells8, covered_cells8,
      tunnel_lantern_count8, tunnel_bad8))

  local fence_def8 = registered_nodes["agitator_nodes:fence"]
  local fence_box8 = fence_def8 and fence_def8.collision_box
  local fence_fixed8 = fence_box8 and fence_box8.fixed and fence_box8.fixed[1]
  local fence_texture8 = io.open(minetest.get_modpath("agitator_nodes")
    .. "/textures/agitator_fence.png", "rb")
  if fence_texture8 then fence_texture8:close() end
  check("Level 8 Stadion: Zaun ist voll kollisionsaktiv und nicht kletterbar",
    fence_def8 ~= nil and fence_def8.walkable == true
      and fence_def8.climbable == false and fence_def8.drawtype == "glasslike"
      and fence_box8 ~= nil and fence_box8.type == "fixed"
      and fence_fixed8 ~= nil and fence_fixed8[1] == -0.5
      and fence_fixed8[2] == -0.5 and fence_fixed8[3] == -0.5
      and fence_fixed8[4] == 0.5 and fence_fixed8[5] == 0.5
      and fence_fixed8[6] == 0.5 and fence_texture8 ~= nil,
    tostring(fence_def8 ~= nil))

  local origins_ok8 = origin8.x == 2100
  for index, cfg in ipairs(mg.LEVELS) do
    local current_origin = mg.level_origin(index)
    local next_origin = mg.level_origin(index + 1)
    origins_ok8 = origins_ok8
      and current_origin.x + cfg.map.w <= next_origin.x
  end
  check("Level 8 Stadion: Origins ohne Ueberlappung", origins_ok8,
    string.format("origin8=%d", origin8.x))

  local function voxel_key8(x, z) return z * 192 + x end
  local function free_cell8(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return false end
    return nm8(x, 0, z) ~= "air" and nm8(x, 1, z) == "air"
      and nm8(x, 2, z) == "air"
  end
  local free_voxels8 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      if free_cell8(x, z) then free_voxels8[voxel_key8(x, z)] = true end
    end
  end
  local reached_voxels8 = {}
  local queue8 = {{96, 12}}
  reached_voxels8[voxel_key8(96, 12)] = true
  local head8 = 1
  while queue8[head8] do
    local cur = queue8[head8]
    head8 = head8 + 1
    for _, d in ipairs({{1, 0}, {-1, 0}, {0, 1}, {0, -1}}) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      local key = voxel_key8(nx, nz)
      if nx >= 0 and nx < 192 and nz >= 0 and nz < 192
        and free_voxels8[key] and not reached_voxels8[key] then
        reached_voxels8[key] = true
        queue8[#queue8 + 1] = {nx, nz}
      end
    end
  end
  local free_count8, reached_count8, sealed_count8 = 0, 0, 0
  local sealed_grass8, sealed_other8 = 0, 0
  local outside_samples8 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      local key = voxel_key8(x, z)
      if free_voxels8[key] then
        free_count8 = free_count8 + 1
        if reached_voxels8[key] then
          reached_count8 = reached_count8 + 1
        else
          sealed_count8 = sealed_count8 + 1
          if map_char8(x, z) == "G" then
            sealed_grass8 = sealed_grass8 + 1
          else
            sealed_other8 = sealed_other8 + 1
            if #outside_samples8 < 12 then
              outside_samples8[#outside_samples8 + 1] = string.format(
                "%d,%d:%s", x, z, map_char8(x, z))
            end
          end
        end
      end
    end
  end
  check("Level 8 Stadion: Aussen- und Tunnelwege frei, Rasen unerreichbar",
    free_count8 == 26036 and reached_count8 == 18736
      and sealed_count8 == 7300 and sealed_grass8 == 7300
      and sealed_other8 == 0 and #outside_samples8 == 0,
    string.format("free=%d reached=%d sealed=%d grass=%d other=%d outside=%s",
      free_count8, reached_count8, sealed_count8, sealed_grass8,
      sealed_other8, table.concat(outside_samples8, ",")))

  local saved_objects8 = #objects_list
  local saved_logs8 = #log_lines
  local spawned8 = agitator_npcs.spawn_civilians(8, 0)
  local spawn_total8 = 0
  for i = saved_objects8 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total8 = spawn_total8 + 1
    end
  end
  local no_spawn_warning8 = true
  for i = saved_logs8 + 1, #log_lines do
    if log_lines[i]:find("keine Strassenpunkte", 1, true) then
      no_spawn_warning8 = false
    end
  end
  check("Level 8 Stadion: Nullspawn ohne Fallback bei 50 Passanten",
    spawned8 == 0 and spawn_total8 == 0 and #civilians8 == 50
      and cfg8.civilians == 50 and no_spawn_warning8,
    string.format("spawned=%d total=%d points=%d warning=%s",
      spawned8, spawn_total8, #civilians8, tostring(no_spawn_warning8)))

  local saved_random8_npc = math.random
  local random_state8_npc = 1
  local function random8_npc(a, b)
    random_state8_npc = (random_state8_npc * 74 + 39) % 2147483647
    local value = random_state8_npc / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then return 1 + math.floor(value * a) end
    return value
  end
  local function npc_bad8(pos)
    local x = math.floor(pos.x - origin8.x)
    local z = math.floor(pos.z - origin8.z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return true end
    return not reached_voxels8[voxel_key8(x, z)]
  end
  local saved_objects8_npc = #objects_list
  math.random = random8_npc
  local spawned8_npc = agitator_npcs.spawn_civilians(8, 50)
  local spawn_total8_npc, spawn_bad8_npc = 0, 0
  for i = saved_objects8_npc + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total8_npc = spawn_total8_npc + 1
      if npc_bad8(obj:get_pos()) then spawn_bad8_npc = spawn_bad8_npc + 1 end
    end
  end
  check("Level 8 Stadion: 50 NPC-Spawns auf erreichbaren Zellen",
    spawned8_npc == 50 and spawn_total8_npc == 50 and spawn_bad8_npc == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned8_npc, spawn_total8_npc, spawn_bad8_npc))
  for i = #objects_list, saved_objects8_npc + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  local wander_total8, wander_bad8, wander_moved8 = 0, 0, 0
  random_state8_npc = 991
  for _, base in ipairs(civilians8) do
    local entity = {home_origin = base,
      object = {get_pos = function() return base end}}
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total8 = wander_total8 + 1
      if npc_bad8(target) then wander_bad8 = wander_bad8 + 1 end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved8 = wander_moved8 + 1
      end
    end
  end
  math.random = saved_random8_npc
  agitator_npcs.wander.reset_navigation()
  check("Level 8 Stadion: 1000 Wanderziele bleiben auf Stadion-Wegen",
    wander_total8 == 1000 and wander_bad8 == 0 and wander_moved8 > 50,
    string.format("total=%d bad=%d moved=%d",
      wander_total8, wander_bad8, wander_moved8))

  local saved_current8 = agitator.current_level
  agitator.current_level = 8
  local edge_player8 = make_player("stadion_edge",
    vector.new(origin8.x + 191, 1, origin8.z + 191))
  local edge_texture8 = agitator.minimap_texture(edge_player8)
  check("Level 8 Stadion: Bereich und HUD nutzen 192er-Grenzen",
    agitator.in_level_area(vector.new(origin8.x + 191, 1, origin8.z + 191))
      and not agitator.in_level_area(vector.new(origin8.x + 192, 1, origin8.z))
      and not agitator.in_level_area(vector.new(origin8.x, 1, origin8.z + 192))
      and edge_texture8 ~= nil and edge_texture8:find(
        "144x144:-432,-432=agitator_mapgen_minimap_level8.png", 1, true) ~= nil,
    tostring(edge_texture8 and edge_texture8:sub(1, 180)))
  agitator.current_level = saved_current8
  vm_last = saved_vm8

  local menu8 = make_player("stadion_menu", {x=0, y=20, z=0})
  players_by_name["stadion_menu"] = menu8
  local saved_shown8 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu8, "agitator:levels", { level_sel = "Level 8" })
  end
  local last8 = shown_formspecs[#shown_formspecs]
  check("Level 8 Stadion: Menue mit Meta und 576er-Minimap",
    last8 ~= nil and last8.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level8.png]", 1, true) ~= nil
      and last8.spec:find("Zeit: 10:00", 1, true) ~= nil
      and last8.spec:find("Symbole: 10", 1, true) ~= nil
      and last8.spec:find("Cops: 15", 1, true) ~= nil
      and last8.spec:find("Passanten: 50", 1, true) ~= nil
      and last8.spec:find("Karte fuer 5 bis 12 Spieler ausgelegt.", 1, true) ~= nil
      and last8.spec:find("Tageszeit: Tag", 1, true) ~= nil,
    tostring(last8 and last8.spec:sub(1, 240)))
  shown_formspecs = saved_shown8
  players_by_name["stadion_menu"] = nil

  local saved_level8 = agitator.current_level
  local saved_running8 = agitator.level.running
  local saved_symbols8 = agitator.level.symbols
  local saved_counted8 = agitator.counted_symbols
  TagAgitator.graffiti.clear_all()
  agitator.current_level = 8
  agitator.level.running = true
  local base_symbol8 = vector.new(origin8.x + 2, 1, origin8.z + 2)
  local exact_symbol8 = vector.new(origin8.x + 27, 1, origin8.z + 2)
  local beyond_symbol8 = vector.new(origin8.x + 28, 1, origin8.z + 2)
  TagAgitator.graffiti.place_graffiti(base_symbol8, {x=0, y=0, z=1}, nil)
  TagAgitator.graffiti.place_graffiti(exact_symbol8, {x=0, y=0, z=1}, nil)
  local exact_count8 = agitator.level.symbols
  TagAgitator.graffiti.place_graffiti(beyond_symbol8, {x=0, y=0, z=1}, nil)
  check("Level 8 Stadion: Symbolabstand 25, genau 25 nicht und 26 gezaehlt",
    exact_count8 == 1 and agitator.level.symbols == 2
      and agitator.counted_symbols[minetest.pos_to_string(exact_symbol8)] == nil
      and agitator.counted_symbols[minetest.pos_to_string(beyond_symbol8)] ~= nil,
    string.format("exact=%d beyond=%d", exact_count8, agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  agitator.current_level = saved_level8
  agitator.level.running = saved_running8
  agitator.level.symbols = saved_symbols8
  agitator.counted_symbols = saved_counted8

  local saved_players8, saved_pending8 = players_list, pending
  local saved_random8_final = math.random
  local saved_objects_final8 = #objects_list
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(8)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  local started_civilians8 = 0
  for i = saved_objects_final8 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      started_civilians8 = started_civilians8 + 1
    end
  end
  local far8 = minetest.add_entity(
    vector.new(origin8.x + 191, 1, origin8.z + 191),
    "agitator_npcs:passant", "2100,1,191")
  agitator.level.running = true
  agitator.level.symbols = cfg8.required_symbols
  agitator.win_level()
  local planned8_advance = #pending > 0 and agitator.current_level == 8
    and agitator.level.running == false and started_civilians8 == 50
  for _, p in ipairs(pending) do p.f() end
  local advanced8 = agitator.current_level == 9 and agitator.level.running == true
  check("Level 8 Stadion: Auto-Advance zu Level 9",
    planned8_advance and advanced8,
    string.format("planned=%s advanced=%s current=%s civilians=%d",
      tostring(planned8_advance), tostring(advanced8),
      tostring(agitator.current_level), started_civilians8))
  pending = {}
  local cleaned_civilians8 = 0
  for i = saved_objects_final8 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" and obj.removed then
      cleaned_civilians8 = cleaned_civilians8 + 1
    end
  end
  check("Level 8 Stadion: Cleanup erreicht Ecke und alle 50 Passanten",
    far8 ~= nil and far8.removed == true
      and cleaned_civilians8 == started_civilians8 + 1,
    string.format("far=%s cleaned=%d started=%d",
      tostring(far8 and far8.removed), cleaned_civilians8, started_civilians8))
  pending = {}
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random8_final
  players_list, pending = saved_players8, saved_pending8
end

do
  local mg = agitator_mapgen
  local cfg9 = mg.LEVELS[9]
  local origin9 = mg.level_origin(9)
  check("Level 9 Mall: produktiv geladen",
    #mg.LEVELS == 10 and cfg9 ~= nil and cfg9.time_limit == 480
      and cfg9.required_symbols == 8 and cfg9.cops == 10
      and cfg9.civilians == 60 and cfg9.symbol_abstand == 25
      and cfg9.players_min == 4 and cfg9.players_max == 10
      and cfg9.seed == 9 and cfg9.skin == "mall"
      and cfg9.map.w == 192 and cfg9.map.h == 192
      and mg.LEVELS[8].skin == "stadion" and origin9.x == 2400
      and mg.level_origin(8).x + 192 < origin9.x,
    string.format("levels=%d cfg=%s origin=%s",
      #mg.LEVELS, tostring(cfg9 ~= nil), tostring(origin9.x)))

  local function map_char9(x, z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return "#" end
    return cfg9.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  local function mall_road9(c)
    return c == "-" or c == "C" or c == "N" or c == "u"
  end
  local function mall_walk9(c)
    return mall_road9(c) or c == "P"
  end

  local cops9, civilians9 = mg.cop_spawns(9), mg.civilian_spawns(9)
  local routes9 = #cops9 == 10 and #civilians9 == 60
  local right_cops9 = 0
  local min_spawn9, min_pair9, min_route9 = math.huge, math.huge, math.huge
  local bad_routes9 = {}
  for index, pos in ipairs(cops9) do
    local x, z = pos.x - origin9.x, pos.z - origin9.z
    if x > 101 then right_cops9 = right_cops9 + 1 end
    local spawn_distance = (x - 75) ^ 2 + (z - 1) ^ 2
    min_spawn9 = math.min(min_spawn9, spawn_distance)
    for other = index + 1, #cops9 do
      local other_pos = cops9[other]
      local pair_distance = (pos.x - other_pos.x) ^ 2
        + (pos.z - other_pos.z) ^ 2
      min_pair9 = math.min(min_pair9, pair_distance)
    end
    local route = mg.patrol_route(9, pos, index * 131 + 7)
    local unique9, length9 = {}, 0
    local route_cells9 = true
    if route then
      for wp = 1, #route do
        local point = route[wp]
        unique9[string.format("%.0f,%.0f", point.x, point.z)] = true
        local rx = math.floor(point.x - origin9.x)
        local rz = math.floor(point.z - origin9.z)
        if not mall_road9(map_char9(rx, rz)) then route_cells9 = false end
        if wp > 1 then
          length9 = length9 + vector.distance(route[wp - 1], point)
        end
      end
    end
    local unique_count9 = 0
    for _ in pairs(unique9) do unique_count9 = unique_count9 + 1 end
    local valid9 = route ~= nil and #route >= 2 and route_cells9
      and unique_count9 >= 2 and length9 > 0
    routes9 = routes9 and valid9
    if not valid9 then bad_routes9[#bad_routes9 + 1] = index end
    min_route9 = math.min(min_route9, length9)
  end
  routes9 = routes9 and right_cops9 > 0 and min_spawn9 > 625 and min_pair9 > 225
  check("Level 9 Mall: 10 Cops, 60 Passanten und Routen auf beiden Wasserseiten", routes9,
    string.format("cops=%d civilians=%d right=%d routes=%s min_spawn=%.1f min_pair=%.1f min_route=%.1f bad=%s",
      #cops9, #civilians9, right_cops9, tostring(routes9), math.sqrt(min_spawn9),
      math.sqrt(min_pair9), min_route9, table.concat(bad_routes9, ",")))

  local counts9 = {}
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      counts9[c] = (counts9[c] or 0) + 1
    end
  end
  local counts_ok9 = counts9["#"] == 764 and counts9["-"] == 13069
    and counts9.A == 1750 and counts9.E == 350 and counts9.G == 72
    and counts9.B == 30 and counts9.C == 10 and counts9.M == 18152
    and counts9.N == 60 and counts9.O == 1644 and counts9.P == 1
    and counts9.S == 32 and counts9.V == 548 and counts9.W == 274
    and counts9.u == 108
  local shop_rows9 = { { 1, 59 }, { 132, 190 } }
  local shop_segments9 = {
    { 1, 14 }, { 15, 29 }, { 35, 53 }, { 54, 71 }, { 72, 89 },
    { 95, 113 }, { 114, 132 }, { 133, 149 }, { 155, 172 }, { 173, 190 },
  }
  local shops_ok9 = true
  for _, row in ipairs(shop_rows9) do
    for _, segment in ipairs(shop_segments9) do
      for z = segment[1], segment[2] do
        for x = row[1], row[2] do
          local c = map_char9(x, z)
          if c ~= "M" and c ~= "W" and c ~= "V" and c ~= "O" and c ~= "S" then
            shops_ok9 = false
          end
        end
      end
    end
  end
  local bridge_walk9 = counts9.u or 0
  local bridges9 = bridge_walk9 + (counts9.G or 0)
  local fences9 = (counts9.E or 0) + (counts9.G or 0)
  check("Level 9 Mall: 20 Shops, 822 Glasfronten, 32 S, 422 Zaun- und 180 Brueckenzellen",
    counts_ok9 and shops_ok9 and #shop_rows9 * #shop_segments9 == 20
      and counts9.W + counts9.V == 822 and counts9.O == 1644
      and counts9.S == 32 and counts9.A + counts9.E == 2100
      and bridge_walk9 == 108 and bridges9 == 180 and fences9 == 422,
    string.format("counts=%s shops=%s glass=%d products=%d water=%d walk=%d bridges=%d fences=%d",
      tostring(counts_ok9), tostring(shops_ok9),
      (counts9.W or 0) + (counts9.V or 0), counts9.O or 0,
      (counts9.A or 0) + (counts9.E or 0), bridge_walk9, bridges9, fences9))

  local saved_vm9 = vm_last
  local spawn9 = nil
  mg.build_level(9, function(spawn) spawn9 = spawn end)
  local function nm9(x, y, z)
    return minetest.get_node(vector.new(origin9.x + x, y, origin9.z + z)).name
  end
  local sign_defs9 = dofile("mods/agitator_nodes/mall_schilder.lua")
  local display_defs9 = dofile("mods/agitator_nodes/mall_auslagen.lua")
  local sign_at9 = {}
  local sign_base_count9 = 0
  for _, sign in ipairs(sign_defs9) do
    for tile = 0, sign.tiles - 1 do
      local column = tile % sign.width
      local row = math.floor(tile / sign.width)
      local z = sign.z0 + column
      if sign.side == "xn" then
        z = sign.z0 + sign.width - 1 - column
      end
      local y = (sign.y0 or 6) - row
      sign_at9[sign.x .. "," .. y .. "," .. z] = sign.name .. "_" .. tile .. "_base"
      sign_base_count9 = sign_base_count9 + 1
    end
  end
  local function mall_wall9(x, y, z)
    return sign_at9[x .. "," .. y .. "," .. z] or "agitator_nodes:mall_wall"
  end
  local geometry9 = spawn9 ~= nil and vector.distance(spawn9,
    vector.new(origin9.x + 75, 1, origin9.z + 1)) < 0.01
  local geometry_bad9 = "none"
  local function geometry_expect9(ok, detail)
    if not ok and geometry_bad9 == "none" then geometry_bad9 = detail end
    geometry9 = geometry9 and ok
  end
  local function mall_light_name9(x, z, c)
    if (c == "-" or c == "P" or c == "C" or c == "N" or c == "u")
        and x % 2 == 0 and z % 2 == 0 then
      local flicker = (math.floor(x / 2) * 3 + math.floor(z / 2) * 5) % 8 == 1
      return flicker and "agitator_nodes:mall_light_flicker" or "agitator_nodes:mall_light"
    end
    return "air"
  end
  local function mall_product_name9(x, y, z)
    local index = (x * 7 + z * 11 + y * 3) % 6
    if index == 0 then return "agitator_nodes:mall_product" end
    return display_defs9.products[index].name
  end
  local poster_at9 = {
    ["58,43"] = "agitator_nodes:mall_poster_rabe_xp",
    ["58,103"] = "agitator_nodes:mall_poster_baeckerei_xp",
    ["133,43"] = "agitator_nodes:mall_poster_lampen_xn",
    ["133,163"] = "agitator_nodes:mall_poster_lotterie_xn",
  }
  local function mall_display_name9(x, y, z)
    local poster = poster_at9[x .. "," .. z]
    if poster and y == 2 then return poster end
    return mall_product_name9(x, y, z)
  end
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      if c == "M" then
        for y = 1, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z),
            string.format("M %d,%d y=%d %s", x, z, y, nm9(x, y, z)))
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "M-Decke")
      elseif c == "W" or c == "V" then
        local expected = c == "V" and "agitator_nodes:mall_glass_lit"
          or "agitator_nodes:mall_glass"
        geometry_expect9(nm9(x, 1, z) == "agitator_nodes:mall_wall", "Glas-Sockel")
        for y = 2, 4 do
          geometry_expect9(nm9(x, y, z) == expected,
            string.format("Glas %d,%d y=%d %s", x, z, y, nm9(x, y, z)))
        end
        for y = 5, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z), "Glas-Sturz")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Glas-Decke")
      elseif c == "O" then
        for y = 1, 4 do
          geometry_expect9(nm9(x, y, z) == mall_display_name9(x, y, z), "Auslage")
        end
        for y = 5, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z), "Produkt-Sturz")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Produkt-Decke")
      elseif c == "S" then
        for y = 1, 10 do
          geometry_expect9(nm9(x, y, z) == mall_wall9(x, y, z), "Spruehwand")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Spruehwand-Decke")
      elseif c == "B" then
        geometry_expect9(nm9(x, 1, z) == "agitator_nodes:mall_bench", "Bank")
        for y = 2, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Bank-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Bank-Decke")
      elseif c == "A" then
        geometry_expect9(nm9(x, -1, z) == "agitator_nodes:mall_water", "Wasser-Tiefe")
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_water", "Wasser-Oberflaeche")
        for y = 1, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Wasser-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Wasser-Decke")
      elseif c == "E" then
        geometry_expect9(nm9(x, -1, z) == "agitator_nodes:mall_water", "Zaun-Wasser-Tiefe")
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_water", "Zaun-Wasser-Oberflaeche")
        for y = 1, 2 do
          geometry_expect9(nm9(x, y, z) == "agitator_nodes:fence", "Wasser-Zaun")
        end
        for y = 3, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Wasser-Zaun-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Wasser-Zaun-Decke")
      elseif c == "G" then
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_bridge", "Gelaender-Boden")
        for y = 1, 2 do
          geometry_expect9(nm9(x, y, z) == "agitator_nodes:fence", "Bruecken-Gelaender")
        end
        for y = 3, 10 do
          geometry_expect9(nm9(x, y, z) == "air", "Gelaender-Luft")
        end
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Gelaender-Decke")
      elseif c == "u" then
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_bridge", "Bruecken-Boden")
        for y = 1, 9 do
          geometry_expect9(nm9(x, y, z) == "air", "Bruecken-Luft")
        end
        geometry_expect9(nm9(x, 10, z) == mall_light_name9(x, z, c), "Bruecken-Licht")
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Bruecken-Decke")
      elseif c == "-" or c == "P" or c == "C" or c == "N" then
        geometry_expect9(nm9(x, 0, z) == "agitator_nodes:mall_floor", "Gang-Boden")
        for y = 1, 9 do
          geometry_expect9(nm9(x, y, z) == "air", "Gang-Luft")
        end
        geometry_expect9(nm9(x, 10, z) == mall_light_name9(x, z, c), "Gang-Licht")
        geometry_expect9(nm9(x, 11, z) == "agitator_nodes:mall_ceiling", "Gang-Decke")
      end
      if c == "W" or c == "V" or c == "S" then
        local aisle9, product9 = false, false
        for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
          local nc = map_char9(x + d[1], z + d[2])
          if mall_walk9(nc) then aisle9 = true end
          if nc == "O" then product9 = true end
        end
        geometry_expect9(aisle9, string.format("Front-Zugang %d,%d", x, z))
        if c ~= "S" then
          geometry_expect9(product9, string.format("Produkt hinter %d,%d", x, z))
        end
      end
    end
  end
  check("Level 9 Mall: Shops, Wasser, Bruecken, Zaune und Lights zellgenau",
    geometry9, geometry_bad9)

  do
    local product_expected9 = {
      ["agitator_nodes:mall_product"] = 1104,
      ["agitator_nodes:mall_product_kleidung"] = 1088,
      ["agitator_nodes:mall_product_spielzeug"] = 1094,
      ["agitator_nodes:mall_product_flaschen"] = 1104,
      ["agitator_nodes:mall_product_schuhe"] = 1088,
      ["agitator_nodes:mall_product_huete"] = 1094,
    }
    local poster_expected9 = {
      baeckerei = 1, rabe = 1, drogerie = 0, lampen = 1, lotterie = 1,
    }
    local side_expected9 = { xp = 2, xn = 2, zp = 0, zn = 0 }
    local product_counts9, poster_counts9, side_counts9 = {}, {}, {}
    local display_total9, poster_total9 = 0, 0
    local displays_ok9 = true
    local display_bad9 = "none"
    local function display_expect9(ok, detail)
      if not ok then
        displays_ok9 = false
        if display_bad9 == "none" then display_bad9 = detail end
      end
    end
    for z = 0, 191 do
      for x = 0, 191 do
        if map_char9(x, z) == "O" then
          for y = 1, 4 do
            local name = nm9(x, y, z)
            display_total9 = display_total9 + 1
            local key, side = name:match("^agitator_nodes:mall_poster_([a-z]+)_([a-z][a-z])$")
            if key then
              poster_total9 = poster_total9 + 1
              poster_counts9[key] = (poster_counts9[key] or 0) + 1
              side_counts9[side] = (side_counts9[side] or 0) + 1
              display_expect9(y == 2,
                string.format("Plakat-Hoehe x=%d z=%d y=%d %s", x, z, y, name))
            else
              product_counts9[name] = (product_counts9[name] or 0) + 1
            end
          end
        end
      end
    end
    display_expect9(display_total9 == 6576 and poster_total9 == 4,
      string.format("total=%d posters=%d", display_total9, poster_total9))
    for name, expected in pairs(product_expected9) do
      display_expect9(product_counts9[name] == expected,
        string.format("%s=%s expected=%d", name, tostring(product_counts9[name]), expected))
    end
    for key, expected in pairs(poster_expected9) do
      display_expect9((poster_counts9[key] or 0) == expected,
        string.format("poster %s=%s expected=%d", key, tostring(poster_counts9[key]), expected))
    end
    for side, expected in pairs(side_expected9) do
      display_expect9((side_counts9[side] or 0) == expected,
        string.format("side %s=%s expected=%d", side, tostring(side_counts9[side]), expected))
    end
    local poster_faces9 = { xp = 3, xn = 4, zp = 5, zn = 6 }
    for _, product in ipairs(display_defs9.products) do
      local def = registered_nodes[product.name]
      display_expect9(def ~= nil and def.tiles[1] == product.texture
        and def.walkable == true and def.groups ~= nil
        and def.groups.unbreakable == 1 and not def.groups.shop_window,
        "Produkt-Node " .. product.key)
    end
    for _, poster in ipairs(display_defs9.posters) do
      for side, face in pairs(poster_faces9) do
        local name = poster.name .. "_" .. side
        local def = registered_nodes[name]
        display_expect9(def ~= nil and def.light_source == 6
          and def.paramtype == "light" and def.walkable == true
          and def.groups ~= nil and def.groups.unbreakable == 1
          and not def.groups.shop_window, "Plakat-Node " .. name)
        if def then
          for index = 1, 6 do
            local expected = index == face and poster.texture or "agitator_mall_product.png"
            display_expect9(def.tiles[index] == expected,
              string.format("Plakat-Tile %s %d", name, index))
          end
        end
      end
    end
    check("Level 9 Mall: 6576 Auslagen, 4 zugeordnete Plakate unten auf y=2, L04 ohne Plakat und sechs Produktsorten",
      displays_ok9, display_bad9)
  end

  do
    local signs_ok9 = #sign_defs9 == 21 and sign_base_count9 == 492
    local sign_bad9 = "none"
    for _, sign in ipairs(sign_defs9) do
      for tile = 0, sign.tiles - 1 do
        local column = tile % sign.width
        local row = math.floor(tile / sign.width)
        local z = sign.z0 + column
        if sign.side == "xn" then
          z = sign.z0 + sign.width - 1 - column
        end
        local y = (sign.y0 or 6) - row
        local expected = sign.name .. "_" .. tile .. "_base"
        local actual = nm9(sign.x, y, z)
        if actual ~= expected and sign_bad9 == "none" then
          sign_bad9 = string.format("%s %d,%d,%d expected=%s actual=%s",
            sign.id, sign.x, y, z, expected, actual)
        end
        signs_ok9 = signs_ok9 and actual == expected
      end
    end
    check("Level 9 Mall: 21 Leuchtreklamen mit 492 korrekt orientierten Basis-Nodes",
      signs_ok9, string.format("count=%d bad=%s", sign_base_count9, sign_bad9))
  end

  do
    local left01, right01 = sign_defs9[1], sign_defs9[11]
    local uv_ok9 = left01 ~= nil and right01 ~= nil
      and nm9(left01.x, 6, left01.z0) == left01.name .. "_0_base"
      and nm9(left01.x, 6, left01.z0 + left01.width - 1)
        == left01.name .. "_" .. (left01.width - 1) .. "_base"
      and nm9(left01.x, 5, left01.z0)
        == left01.name .. "_" .. left01.width .. "_base"
      and nm9(right01.x, 6, right01.z0)
        == right01.name .. "_" .. (right01.width - 1) .. "_base"
      and nm9(right01.x, 6, right01.z0 + right01.width - 1)
        == right01.name .. "_0_base"
      and nm9(right01.x, 5, right01.z0 + right01.width - 1)
        == right01.name .. "_" .. right01.width .. "_base"
    check("Level 9 Mall: Schilder-UV folgt +X mit z und -X entgegen z", uv_ok9,
      string.format("L01=%s R01=%s",
        nm9(left01.x, 6, left01.z0), nm9(right01.x, 6, right01.z0)))
  end

  do
    local variant_count9 = 0
    local variants_ok9 = true
    local variant_bad9 = "none"
    local function variant_expect9(ok, detail)
      if not ok then
        variants_ok9 = false
        if variant_bad9 == "none" then variant_bad9 = detail end
      end
    end
    for _, sign in ipairs(sign_defs9) do
      for _, state in ipairs(sign.states) do
        local atlas = sign.texture .. "_" .. state.suffix .. ".png"
        local file = io.open(minetest.get_modpath("agitator_nodes")
          .. "/textures/" .. atlas, "rb")
        variant_expect9(file ~= nil, "Atlas fehlt " .. atlas)
        if file then file:close() end
        for tile = 0, sign.tiles - 1 do
          local name = sign.name .. "_" .. tile .. "_" .. state.suffix
          variant_count9 = variant_count9 + 1
          local def = registered_nodes[name]
          variant_expect9(def ~= nil, "Node fehlt " .. name)
          if def then
            variant_expect9(def.light_source == state.light
              and def.walkable == true and def.groups ~= nil
              and def.groups.unbreakable == 1,
              "Node-Eigenschaften " .. name)
            local face = sign.side == "xp" and 3 or 4
            local column = tile % sign.width
            local row = math.floor(tile / sign.width)
            local sign_texture = sign.texture .. "_" .. state.suffix
              .. ".png^[sheet:" .. sign.width .. "x2:" .. column .. "," .. row
            for index = 1, 6 do
              local expected = index == face and sign_texture
                or "agitator_mall_wall.png"
              variant_expect9(def.tiles[index] == expected,
                string.format("Tile %s %d expected=%s actual=%s",
                  name, index, expected, tostring(def.tiles[index])))
            end
          end
        end
      end
    end
    check("Level 9 Mall: 582 Schilder-Varianten mit Atlas, Licht und Kollision",
      variant_count9 == 582 and variants_ok9,
      string.format("count=%d bad=%s", variant_count9, variant_bad9))
  end

  do
    local sign_abms9 = {}
    for _, def in ipairs(registered_abms) do
      local id = def.label and def.label:match(
        "^Mall%-Leuchtreklame (%u%d%d) deterministisch$")
      if id then sign_abms9[id] = def end
    end
    local abm_count9 = 0
    for _ in pairs(sign_abms9) do abm_count9 = abm_count9 + 1 end
    local animations_ok9 = abm_count9 == 4
    local animation_bad9 = "none"
    local saved_time9_signs = minetest.get_us_time
    local saved_swap9_signs = minetest.swap_node
    local saved_random9_signs = math.random
    local swaps9_signs = {}
    minetest.swap_node = function(_, node)
      swaps9_signs[#swaps9_signs + 1] = node.name
    end
    math.random = function() error("Unerwarteter Zufall im Schilder-ABM") end
    for _, sign in ipairs(sign_defs9) do
      if sign.effect ~= "static" then
        local def = sign_abms9[sign.id]
        local valid = def ~= nil and def.interval == 1 and def.chance == 1
          and #def.nodenames == sign.tiles * #sign.states
        animations_ok9 = animations_ok9 and valid
        if not valid and animation_bad9 == "none" then
          animation_bad9 = "ABM " .. sign.id
        end
        if def then
          local base_us = ((sign.switch - sign.phase - 0.5) % sign.period) * 1000000
          local alternate_us = ((sign.switch - sign.phase) % sign.period) * 1000000
          local base_name = sign.name .. "_0_" .. sign.states[1].suffix
          local alternate_name = sign.name .. "_0_" .. sign.states[2].suffix
          local before = #swaps9_signs
          minetest.get_us_time = function() return base_us end
          def.action({ x = 0, y = 5, z = 0 }, { name = alternate_name })
          minetest.get_us_time = function() return alternate_us end
          def.action({ x = 0, y = 5, z = 0 }, { name = base_name })
          def.action({ x = 0, y = 5, z = 0 }, { name = alternate_name })
          if sign.id == "L01" then
            def.action({ x = 0, y = 5, z = 0 }, { name = "invalid" })
          end
          local switches_ok = #swaps9_signs == before + 2
            and swaps9_signs[before + 1] == base_name
            and swaps9_signs[before + 2] == alternate_name
          animations_ok9 = animations_ok9 and switches_ok
          if not switches_ok and animation_bad9 == "none" then
            animation_bad9 = "Schedule " .. sign.id
          end
        end
      end
    end
    minetest.get_us_time = saved_time9_signs
    minetest.swap_node = saved_swap9_signs
    math.random = saved_random9_signs
    check("Level 9 Mall: Vier Schilder-ABMs schalten deterministisch ohne Zufall",
      animations_ok9, string.format("abms=%d bad=%s", abm_count9, animation_bad9))
  end

  local fences_ok9 = true
  local fence_bad9 = "none"
  local function fence_expect9(ok, detail)
    if not ok and fence_bad9 == "none" then fence_bad9 = detail end
    fences_ok9 = fences_ok9 and ok
  end
  local function mall_cross9(z)
    return (z >= 30 and z <= 34) or (z >= 90 and z <= 94)
      or (z >= 150 and z <= 154)
  end
  for z = 1, 190 do
    if not mall_cross9(z) then
      for _, x in ipairs({ 90, 101 }) do
        fence_expect9(map_char9(x, z) == "E",
          string.format("Wasser-Zaun fehlt %d,%d", x, z))
        for y = 1, 2 do
          fence_expect9(nm9(x, y, z) == "agitator_nodes:fence",
            string.format("Wasser-Zaun %d,%d y=%d", x, z, y))
        end
        for y = 3, 10 do
          fence_expect9(nm9(x, y, z) == "air",
            string.format("Wasser-Zaun-Luft %d,%d y=%d", x, z, y))
        end
      end
    end
  end
  for _, z in ipairs({ 30, 34, 90, 94, 150, 154 }) do
    for x = 90, 101 do
      fence_expect9(map_char9(x, z) == "G",
        string.format("Gelaender fehlt %d,%d", x, z))
      for y = 1, 2 do
        fence_expect9(nm9(x, y, z) == "agitator_nodes:fence",
          string.format("Gelaender %d,%d y=%d", x, z, y))
      end
      for y = 3, 10 do
        fence_expect9(nm9(x, y, z) == "air",
          string.format("Gelaender-Luft %d,%d y=%d", x, z, y))
      end
    end
  end
  check("Level 9 Mall: Durchgehende Wasser-Zaune und Bruecken-Gelaender auf y=1..2",
    fences_ok9, fence_bad9)

  local glass_def9 = registered_nodes["agitator_nodes:mall_glass"]
  local lit_glass_def9 = registered_nodes["agitator_nodes:mall_glass_lit"]
  local water_def9 = registered_nodes["agitator_nodes:mall_water"]
  local bridge_def9 = registered_nodes["agitator_nodes:mall_bridge"]
  local fence_def9 = registered_nodes["agitator_nodes:fence"]
  local fence_box9 = fence_def9 and fence_def9.collision_box
    and fence_def9.collision_box.fixed and fence_def9.collision_box.fixed[1]
  check("Level 9 Mall: Glas, Wasser, Bruecken und Stadionzaun mit korrekten Node-Eigenschaften",
    glass_def9 ~= nil and lit_glass_def9 ~= nil
      and glass_def9.drawtype == "glasslike" and lit_glass_def9.drawtype == "glasslike"
      and glass_def9.walkable == true and lit_glass_def9.walkable == true
      and glass_def9.use_texture_alpha == true and lit_glass_def9.use_texture_alpha == true
      and glass_def9.groups ~= nil and glass_def9.groups.shop_window == 1
      and lit_glass_def9.groups ~= nil and lit_glass_def9.groups.shop_window == 1
      and glass_def9.light_source == 3 and lit_glass_def9.light_source == 10
      and water_def9 ~= nil and water_def9.drawtype == "liquid"
      and water_def9.walkable == false and water_def9.liquidtype == "source"
      and water_def9.drowning == 1 and water_def9.liquid_renewable == false
      and water_def9.pointable == false and water_def9.diggable == false
      and bridge_def9 ~= nil and bridge_def9.walkable == true
      and bridge_def9.groups ~= nil and bridge_def9.groups.unbreakable == 1
      and fence_def9 ~= nil and fence_def9.drawtype == "glasslike"
      and fence_def9.walkable == true and fence_def9.climbable == false
      and fence_def9.groups ~= nil and fence_def9.groups.unbreakable == 1
      and fence_def9.groups.not_sprayable == 1
      and fence_box9 ~= nil and fence_box9[1] == -0.5 and fence_box9[2] == -0.5
      and fence_box9[3] == -0.5 and fence_box9[4] == 0.5
      and fence_box9[5] == 0.5 and fence_box9[6] == 0.5,
    string.format("glass=%s water=%s bridge=%s fence=%s box=%s",
      tostring(glass_def9 ~= nil), tostring(water_def9 ~= nil),
      tostring(bridge_def9 ~= nil), tostring(fence_def9 ~= nil),
      tostring(fence_box9 ~= nil)))

  local light_def9 = registered_nodes["agitator_nodes:mall_light"]
  local flicker_def9 = registered_nodes["agitator_nodes:mall_light_flicker"]
  local dim_def9 = registered_nodes["agitator_nodes:mall_light_dim"]
  check("Level 9 Mall: Wasser und Restlicht auf 6, helle Deckenlampen maximal 14",
    water_def9 ~= nil and water_def9.paramtype == "light"
      and water_def9.light_source == 6
      and light_def9 ~= nil and light_def9.light_source == 14
      and flicker_def9 ~= nil and flicker_def9.light_source == 14
      and dim_def9 ~= nil and dim_def9.light_source == 6,
    string.format("water=%s dim=%s bright=%s flicker=%s",
      tostring(water_def9 and water_def9.light_source),
      tostring(dim_def9 and dim_def9.light_source),
      tostring(light_def9 and light_def9.light_source),
      tostring(flicker_def9 and flicker_def9.light_source)))

  local free_map9 = {}
  local free_count9 = 0
  for z = 0, 191 do
    for x = 0, 191 do
      local ground_def = registered_nodes[nm9(x, 0, z)]
      local feet_def = registered_nodes[nm9(x, 1, z)]
      local head_def = registered_nodes[nm9(x, 2, z)]
      local free = ground_def and ground_def.walkable
        and not (feet_def and feet_def.walkable)
        and not (head_def and head_def.walkable)
      if free then
        free_map9[z * 192 + x] = true
        free_count9 = free_count9 + 1
      end
    end
  end
  local reached_map9 = { [1 * 192 + 75] = true }
  local queue9 = { { 75, 1 } }
  local head9 = 1
  while queue9[head9] do
    local cur = queue9[head9]
    head9 = head9 + 1
    for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      if nx >= 0 and nx < 192 and nz >= 0 and nz < 192 then
        local key = nz * 192 + nx
        if free_map9[key] and not reached_map9[key] then
          reached_map9[key] = true
          queue9[#queue9 + 1] = { nx, nz }
        end
      end
    end
  end
  local reached_count9 = 0
  for _ in pairs(reached_map9) do reached_count9 = reached_count9 + 1 end
  local sealed_ok9 = true
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      local free = free_map9[z * 192 + x] == true
      if free and not mall_walk9(c) then sealed_ok9 = false end
      if not free and c ~= "#" and c ~= "M" and c ~= "W" and c ~= "V"
          and c ~= "O" and c ~= "S" and c ~= "B" and c ~= "A"
          and c ~= "E" and c ~= "G" then
        sealed_ok9 = false
      end
    end
  end
  check("Level 9 Mall: 13248 Wege erreicht, Wasser und Zaune versiegelt, Bruecken begehbar",
    free_count9 == 13248 and reached_count9 == free_count9 and sealed_ok9,
    string.format("free=%d reached=%d sealed=%s",
      free_count9, reached_count9, tostring(sealed_ok9)))

  local light_map9 = {}
  local light_total9, light_static9, light_flicker9 = 0, 0, 0
  local light_rule_bad9 = "none"
  for z = 0, 191 do
    for x = 0, 191 do
      local c = map_char9(x, z)
      local expected9 = mall_light_name9(x, z, c)
      local actual9 = nm9(x, 10, z)
      local actual_light9 = actual9 == "agitator_nodes:mall_light"
        or actual9 == "agitator_nodes:mall_light_flicker"
      if actual_light9 then
        light_total9 = light_total9 + 1
        light_map9[z * 192 + x] = true
        if actual9 == "agitator_nodes:mall_light_flicker" then
          light_flicker9 = light_flicker9 + 1
        else
          light_static9 = light_static9 + 1
        end
      end
      if mall_walk9(c) then
        if actual9 ~= expected9 and light_rule_bad9 == "none" then
          light_rule_bad9 = string.format("%d,%d %s expected=%s actual=%s",
            x, z, c, expected9, actual9)
        end
      elseif actual_light9 and light_rule_bad9 == "none" then
        light_rule_bad9 = string.format("Licht ueber %s %d,%d", c, x, z)
      end
    end
  end
  local light_offsets9 = {}
  for dz = -2, 2 do
    for dx = -2, 2 do
      if math.abs(dx) + math.abs(dz) <= 2 then
        light_offsets9[#light_offsets9 + 1] = { dx, dz }
      end
    end
  end
  local light_bad9, light_worst9 = 0, 0
  for key in pairs(reached_map9) do
    local x, z = key % 192, math.floor(key / 192)
    local best9 = 99
    for _, d in ipairs(light_offsets9) do
      local lx, lz = x + d[1], z + d[2]
      if lx >= 0 and lx < 192 and lz >= 0 and lz < 192
          and light_map9[lz * 192 + lx] then
        best9 = math.min(best9, math.abs(d[1]) + math.abs(d[2]))
      end
    end
    if best9 > 2 then light_bad9 = light_bad9 + 1 end
    light_worst9 = math.max(light_worst9, best9)
  end
  check("Level 9 Mall: 3393 prozedurale Lights im 2er-Raster mit maximal 2 Nodes Abstand",
    light_total9 == 3393 and light_static9 == 2971 and light_flicker9 == 422
      and light_rule_bad9 == "none" and light_bad9 == 0 and light_worst9 == 2,
    string.format("lights=%d static=%d flicker=%d bad=%d worst=%d rule=%s",
      light_total9, light_static9, light_flicker9, light_bad9, light_worst9,
      light_rule_bad9))

  local function npc_bad9(pos)
    local x = math.floor(pos.x - origin9.x)
    local z = math.floor(pos.z - origin9.z)
    if x < 0 or x >= 192 or z < 0 or z >= 192 then return true end
    return reached_map9[z * 192 + x] ~= true
  end
  local saved_random9_npc = math.random
  local random_state9_npc = 1
  local function random9_npc(a, b)
    random_state9_npc = (random_state9_npc * 74 + 39) % 2147483647
    local value = random_state9_npc / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then return 1 + math.floor(value * a) end
    return value
  end
  local saved_objects9_npc = #objects_list
  math.random = random9_npc
  local spawned9_npc = agitator_npcs.spawn_civilians(9, 60)
  local spawn_total9_npc, spawn_bad9_npc = 0, 0
  for i = saved_objects9_npc + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total9_npc = spawn_total9_npc + 1
      if npc_bad9(obj:get_pos()) then spawn_bad9_npc = spawn_bad9_npc + 1 end
    end
  end
  check("Level 9 Mall: 60 NPC-Spawns auf erreichbaren Zellen",
    spawned9_npc == 60 and spawn_total9_npc == 60 and spawn_bad9_npc == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned9_npc, spawn_total9_npc, spawn_bad9_npc))
  for i = #objects_list, saved_objects9_npc + 1, -1 do
    objects_list[i]:remove()
    objects_list[i] = nil
  end
  local wander_total9, wander_bad9, wander_moved9 = 0, 0, 0
  random_state9_npc = 991
  for _, base in ipairs(civilians9) do
    local entity = { home_origin = base,
      object = { get_pos = function() return base end } }
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total9 = wander_total9 + 1
      if npc_bad9(target) then wander_bad9 = wander_bad9 + 1 end
      if target.x ~= base.x or target.z ~= base.z then
        wander_moved9 = wander_moved9 + 1
      end
    end
  end
  math.random = saved_random9_npc
  agitator_npcs.wander.reset_navigation()
  check("Level 9 Mall: 1200 Wanderziele bleiben auf Mall-Wegen und Bruecken",
    wander_total9 == 1200 and wander_bad9 == 0 and wander_moved9 > 60,
    string.format("total=%d bad=%d moved=%d",
      wander_total9, wander_bad9, wander_moved9))

  local flicker_abm9 = nil
  for _, def in ipairs(registered_abms) do
    if def.label == "Mall-Deckenlicht flackert deterministisch" then
      flicker_abm9 = def
      break
    end
  end
  local flicker9 = flicker_abm9 ~= nil and flicker_abm9.interval == 1
    and flicker_abm9.chance == 1 and flicker_abm9.nodenames[1] == "agitator_nodes:mall_light_flicker"
    and flicker_abm9.nodenames[2] == "agitator_nodes:mall_light_dim"
  if flicker_abm9 then
    local saved_time9 = minetest.get_us_time
    local saved_swap9 = minetest.swap_node
    local saved_random9_flicker = math.random
    local swaps9 = {}
    minetest.swap_node = function(_, node) swaps9[#swaps9 + 1] = node.name end
    math.random = function() error("Unerwarteter Zufall im Flacker-ABM") end
    local function flicker_at9(us, name)
      minetest.get_us_time = function() return us end
      flicker_abm9.action({ x = 0, y = 10, z = 0 }, { name = name })
    end
    flicker_at9(0, "agitator_nodes:mall_light_flicker")
    flicker_at9(180000, "agitator_nodes:mall_light_dim")
    flicker_at9(360000, "agitator_nodes:mall_light_flicker")
    flicker9 = flicker9 and #swaps9 == 2
      and swaps9[1] == "agitator_nodes:mall_light_dim"
      and swaps9[2] == "agitator_nodes:mall_light_flicker"
    minetest.get_us_time = saved_time9
    minetest.swap_node = saved_swap9
    math.random = saved_random9_flicker
  end
  check("Level 9 Mall: Flacker-ABM schaltet deterministisch hell und gedimmt",
    flicker9, string.format("abm=%s", tostring(flicker_abm9 ~= nil)))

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
      vector.new(glass_target9.x + 4, 1, glass_target9.z), "tag_agitator:police")
    local far_obj9 = minetest.add_entity(
      vector.new(glass_target9.x + 20, 1, glass_target9.z), "tag_agitator:police")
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
    registered_entities["tag_agitator:police"].on_step(near9, 0.1)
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
      suspicion_base9, "tag_agitator:police")
    local idle_obj9 = minetest.add_entity(
      vector.new(suspicion_base9.x, 1, suspicion_base9.z + 20), "tag_agitator:police")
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

  local saved_current9 = agitator.current_level
  agitator.current_level = 9
  local edge_player9 = make_player("mall_edge",
    vector.new(origin9.x + 191, 1, origin9.z + 191))
  local edge_texture9 = agitator.minimap_texture(edge_player9)
  check("Level 9 Mall: Bereich und HUD nutzen 192er-Grenzen",
    agitator.in_level_area(vector.new(origin9.x + 191, 1, origin9.z + 191))
      and not agitator.in_level_area(vector.new(origin9.x + 192, 1, origin9.z))
      and not agitator.in_level_area(vector.new(origin9.x, 1, origin9.z + 192))
      and edge_texture9 ~= nil and edge_texture9:find(
        "144x144:-432,-432=agitator_mapgen_minimap_level9.png", 1, true) ~= nil,
    tostring(edge_texture9 and edge_texture9:sub(1, 180)))
  agitator.current_level = saved_current9
  vm_last = saved_vm9

  local menu9 = make_player("mall_menu", { x = 0, y = 20, z = 0 })
  players_by_name["mall_menu"] = menu9
  local saved_shown9 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu9, "agitator:levels", { level_sel = "Level 9" })
  end
  local last9 = shown_formspecs[#shown_formspecs]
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

  local saved_level9 = agitator.current_level
  local saved_running9 = agitator.level.running
  local saved_symbols9 = agitator.level.symbols
  local saved_counted9 = agitator.counted_symbols
  TagAgitator.graffiti.clear_all()
  agitator.current_level = 9
  agitator.level.running = true
  local base_symbol9 = vector.new(origin9.x + 2, 1, origin9.z + 2)
  local exact_symbol9 = vector.new(origin9.x + 27, 1, origin9.z + 2)
  local beyond_symbol9 = vector.new(origin9.x + 28, 1, origin9.z + 2)
  TagAgitator.graffiti.place_graffiti(base_symbol9, { x = 0, y = 0, z = 1 }, nil)
  TagAgitator.graffiti.place_graffiti(exact_symbol9, { x = 0, y = 0, z = 1 }, nil)
  local exact_count9 = agitator.level.symbols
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

  local saved_players9, saved_pending9 = players_list, pending
  local saved_random9_final = math.random
  local saved_objects_final9 = #objects_list
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(9)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  local started_civilians9 = 0
  for i = saved_objects_final9 + 1, #objects_list do
    local obj = objects_list[i]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      started_civilians9 = started_civilians9 + 1
    end
  end
  local far9 = minetest.add_entity(
    vector.new(origin9.x + 191, 1, origin9.z + 191),
    "agitator_npcs:passant", "2400,1,191")
  agitator.level.running = true
  agitator.level.symbols = cfg9.required_symbols
  agitator.win_level()
  local advance9 = agitator.current_level == 9 and agitator.level.running == false
    and #pending == 1 and started_civilians9 == 60
  check("Level 9 Mall: Sieg plant Auto-Advance zu Level 10 mit 60 Passanten", advance9,
    string.format("current=%s running=%s pending=%d civilians=%d",
      tostring(agitator.current_level), tostring(agitator.level.running),
      #pending, started_civilians9))
  local cleaned_civilians9 = 0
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
end

do
  local mg = agitator_mapgen
  local cfg10 = mg.LEVELS[10]
  local origin10 = mg.level_origin(10)
  check("Level 10 Regierung: produktiv geladen",
    #mg.LEVELS == 10 and cfg10 ~= nil and cfg10.time_limit == 720
      and cfg10.required_symbols == 12 and cfg10.cops == 30
      and cfg10.civilians == 40 and cfg10.symbol_abstand == 25
      and cfg10.players_min == 5 and cfg10.players_max == 12
      and cfg10.seed == 10 and cfg10.tageszeit == 0.75
      and cfg10.police_speed == 3.4 and cfg10.skin == "regierung"
      and cfg10.house_floors == 3 and cfg10.house_doors == "closed"
      and cfg10.map.w == 256 and cfg10.map.h == 256
      and origin10.x == 2700 and mg.level_origin(9).x == 2400,
    string.format("levels=%d cfg=%s origin=%s",
      #mg.LEVELS, tostring(cfg10 ~= nil), tostring(origin10.x)))

  local spacing10 = true
  for index = 2, #mg.LEVELS do
    local previous = mg.LEVELS[index - 1]
    local previous_origin = mg.level_origin(index - 1)
    local current_origin = mg.level_origin(index)
    if previous_origin.x + previous.map.w > current_origin.x then
      spacing10 = false
    end
  end
  check("Level 10 Regierung: saemtliche Level-Origins ueberlappen nicht",
    spacing10 and mg.level_origin(9).x + 192 <= origin10.x
      and origin10.x + 256 <= 3000,
    string.format("L9ende=%d L10origin=%d L10ende=%d",
      mg.level_origin(9).x + 192, origin10.x, origin10.x + 256))

  local function map_char10(x, z)
    if x < 0 or x >= 256 or z < 0 or z >= 256 then return "#" end
    return cfg10.map.rows[z + 1]:sub(x + 1, x + 1)
  end
  local function open10(c)
    return c == "-" or c == "," or c == "." or c == "P"
      or c == "C" or c == "N"
  end
  local function road10(c)
    return c == "-" or c == "," or c == "C" or c == "N"
  end

  local counts10 = {}
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      counts10[c] = (counts10[c] or 0) + 1
    end
  end
  local expected_counts10 = {
    ["#"] = 1020, [","] = 26085, ["-"] = 20246, A = 8, B = 184,
    C = 30, G = 6231, H = 8820, I = 64, K = 1950, N = 40,
    P = 1, S = 24, T = 8, W = 613, Z = 212,
  }
  local counts_ok10 = true
  local counts_bad10 = "none"
  for c, expected in pairs(expected_counts10) do
    if counts10[c] ~= expected then
      counts_ok10 = false
      counts_bad10 = string.format("%s=%s erwartet=%d",
        c, tostring(counts10[c]), expected)
      break
    end
  end
  check("Level 10 Regierung: 256er-Raster mit elf Rasenbereichen, acht Baeumen und Brunnenring",
    counts_ok10 and counts10.G == 6231 and counts10.T == 8 and counts10.K == 1950
      and counts10.H == 8820 and counts10.I == 64 and counts10.A == 8,
    counts_bad10)

  local central_path10 = true
  for x = 120, 132 do
    for z = 144, 232 do
      if not open10(map_char10(x, z)) then central_path10 = false end
    end
  end
  check("Level 10 Regierung: Mittlerer Laengsweg und restliche Wegedurchgaenge frei",
    central_path10 and map_char10(40, 105) == "-"
      and map_char10(208, 105) == "-" and map_char10(124, 129) == "-"
      and map_char10(125, 233) ~= "A" and map_char10(126, 233) ~= "A",
    "zentraler Korridor oder Wegeschneide blockiert")

  local cops10, civilians10 = mg.cop_spawns(10), mg.civilian_spawns(10)
  local routes10 = #cops10 == 30 and #civilians10 == 40
  local min_spawn10, min_pair10, min_route10 = math.huge, math.huge, math.huge
  local bad_routes10 = {}
  for index, pos in ipairs(cops10) do
    local x, z = pos.x - origin10.x, pos.z - origin10.z
    min_spawn10 = math.min(min_spawn10, (x - 128) ^ 2 + (z - 244) ^ 2)
    for other = index + 1, #cops10 do
      local other_pos = cops10[other]
      min_pair10 = math.min(min_pair10,
        (pos.x - other_pos.x) ^ 2 + (pos.z - other_pos.z) ^ 2)
    end
    local route = mg.patrol_route(10, pos, index * 131 + 7)
    local unique10, length10, route_cells10 = {}, 0, true
    if route then
      for wp = 1, #route do
        local point = route[wp]
        unique10[string.format("%.0f,%.0f", point.x, point.z)] = true
        local rx = math.floor(point.x - origin10.x)
        local rz = math.floor(point.z - origin10.z)
        if not road10(map_char10(rx, rz)) then route_cells10 = false end
        if wp > 1 then
          length10 = length10 + vector.distance(route[wp - 1], point)
        end
      end
    end
    local unique_count10 = 0
    for _ in pairs(unique10) do unique_count10 = unique_count10 + 1 end
    local valid10 = route ~= nil and #route >= 2 and route_cells10
      and unique_count10 >= 2 and length10 > 0
    routes10 = routes10 and valid10
    if not valid10 then bad_routes10[#bad_routes10 + 1] = index end
    min_route10 = math.min(min_route10, length10)
  end
  routes10 = routes10 and min_spawn10 > 1600 and min_pair10 > 400
  check("Level 10 Regierung: 30 verteilte Cops, 40 Passanten und positive Routen",
    routes10,
    string.format("cops=%d civilians=%d routes=%s min_spawn=%.1f min_pair=%.1f min_route=%.1f bad=%s",
      #cops10, #civilians10, tostring(routes10), math.sqrt(min_spawn10),
      math.sqrt(min_pair10), min_route10, table.concat(bad_routes10, ",")))

  local saved_vm10 = vm_last
  local spawn10 = nil
  mg.build_level(10, function(spawn) spawn10 = spawn end)
  local function nm10(x, y, z)
    return minetest.get_node(vector.new(origin10.x + x, y, origin10.z + z)).name
  end
  local geometry10 = spawn10 ~= nil and vm_last.emax.y == 32
    and vector.distance(spawn10, vector.new(origin10.x + 128, 1, origin10.z + 244)) < 0.01
  local geometry_bad10 = "none"
  local function geometry_expect10(ok, detail)
    if not ok and geometry_bad10 == "none" then geometry_bad10 = detail end
    geometry10 = geometry10 and ok
  end
  local function h_shell10(x, z)
    if map_char10(x, z) ~= "H" then return false end
    return map_char10(x - 1, z) ~= "H" or map_char10(x + 1, z) ~= "H"
      or map_char10(x, z - 1) ~= "H" or map_char10(x, z + 1) ~= "H"
  end
  local function k_material10(x, z, y)
    local shell = map_char10(x - 1, z) ~= "K" or map_char10(x + 1, z) ~= "K"
      or map_char10(x, z - 1) ~= "K" or map_char10(x, z + 1) ~= "K"
    if not shell then return "air" end
    if y == 1 or y == 24 then return "agitator_nodes:government_stone" end
    if y % 4 == 0 and (x + z + y) % 5 ~= 0 then
      return ((x + z + y) % 7 == 0)
        and "agitator_nodes:government_window_lit"
        or "agitator_nodes:government_window"
    end
    return "agitator_nodes:government_wall"
  end
  local h_regions10 = {
    { 62, 8, 103, 46 }, { 154, 8, 191, 46 },
    { 8, 42, 37, 84 }, { 218, 42, 247, 84 },
    { 8, 125, 22, 228 }, { 233, 125, 247, 228 },
  }
  local h_door_list10 = {
    { 82, 46, 0, 1 }, { 82, 8, 0, -1 }, { 62, 27, -1, 0 },
    { 172, 46, 0, 1 }, { 172, 8, 0, -1 }, { 191, 27, 1, 0 },
    { 22, 84, 0, 1 }, { 22, 42, 0, -1 }, { 8, 63, -1, 0 }, { 37, 63, 1, 0 },
    { 232, 84, 0, 1 }, { 232, 42, 0, -1 }, { 218, 63, -1, 0 }, { 247, 63, 1, 0 },
    { 15, 228, 0, 1 }, { 15, 125, 0, -1 }, { 8, 176, -1, 0 }, { 22, 176, 1, 0 },
    { 240, 228, 0, 1 }, { 240, 125, 0, -1 }, { 233, 176, -1, 0 }, { 247, 176, 1, 0 },
  }
  local h_door_at10 = {}
  for _, door in ipairs(h_door_list10) do
    h_door_at10[door[1] .. "," .. door[2]] = true
  end
  local function h_material10(x, z, y)
    for _, region in ipairs(h_regions10) do
      if x >= region[1] and x <= region[3]
          and z >= region[2] and z <= region[4] then
        local along = (z == region[2] or z == region[4]) and x or z
        if y == 1 or y == 12 then return "agitator_nodes:government_stone" end
        if along % 3 == 1 and y >= 3 and y < 12 and y % 4 == 3 then
          return ((along + y) % 7 == 0)
            and "agitator_nodes:government_window_lit"
            or "agitator_nodes:government_window"
        end
        return "agitator_nodes:government_wall"
      end
    end
    return "air"
  end
  local lamp_count10, door_pairs10 = 0, 0
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      if nm10(x, 4, z) == "agitator_nodes:lantern_on" then
        lamp_count10 = lamp_count10 + 1
      end
      if c == "#" then
        for y = 1, 6 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:perimeter",
            string.format("Perimeter %d,%d y=%d", x, z, y))
        end
      elseif c == "K" then
        local facade = z == 46 and x >= 120 and x <= 137
        if not facade then
          for y = 1, 24 do
            local expected = k_material10(x, z, y)
            geometry_expect10(nm10(x, y, z) == expected,
              string.format("K-Huelle %d,%d y=%d %s", x, z, y, expected))
          end
        end
        geometry_expect10(nm10(x, 25, z) == "agitator_nodes:government_roof", "K-Dach")
        geometry_expect10(nm10(x, 26, z) == "air", "K-Luft")
      elseif c == "H" then
        local boundary = h_shell10(x, z)
        if boundary then
          for y = 1, 12 do
            local expected = h_material10(x, z, y)
            if h_door_at10[x .. "," .. z] and y == 1 then
              expected = "agitator_nodes:government_door_lower"
            elseif h_door_at10[x .. "," .. z] and y == 2 then
              expected = "agitator_nodes:government_door_upper"
            end
            geometry_expect10(nm10(x, y, z) == expected,
              string.format("H-Wand %d,%d y=%d %s", x, z, y, expected))
          end
        end
        if nm10(x, 1, z) == "agitator_nodes:government_door_lower"
            and nm10(x, 2, z) == "agitator_nodes:government_door_upper" then
          door_pairs10 = door_pairs10 + 1
        end
        geometry_expect10(nm10(x, 13, z) == "agitator_nodes:government_roof", "H-Dach")
        local second_ring = not boundary and (h_shell10(x - 1, z)
          or h_shell10(x + 1, z) or h_shell10(x, z - 1) or h_shell10(x, z + 1))
        if second_ring then
          geometry_expect10(nm10(x, 14, z) == "agitator_nodes:government_roof", "H-Dachrand")
        end
      elseif c == "I" then
        for y = 1, 16 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:government_column",
            string.format("Saeule %d,%d y=%d", x, z, y))
        end
        geometry_expect10(nm10(x, 17, z) == "agitator_nodes:government_stone", "Saeulenkappe")
        geometry_expect10(nm10(x, 18, z) == "air", "Saeulenluft")
      elseif c == "W" then
        geometry_expect10(nm10(x, -1, z) == "agitator_nodes:government_stone", "Wassergrund")
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_water", "Wasser")
        geometry_expect10(nm10(x, 1, z) == "air", "Wasserluft")
      elseif c == "B" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_stone", "Brunnenrandboden")
        geometry_expect10(nm10(x, 1, z) == "agitator_nodes:government_stone", "Brunnenrand")
        geometry_expect10(nm10(x, 2, z) == "air", "Brunnenrandluft")
      elseif c == "Z" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_stone", "Zaunboden")
        for y = 1, 2 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:fence", "Brunnenzaun")
        end
        geometry_expect10(nm10(x, 3, z) == "air", "Zaunluft")
      elseif c == "A" then
        local column = map_char10(x + 1, z) == "A" and 1 or 0
        geometry_expect10(nm10(x, 1, z) == "agitator_nodes:government_warning_"
          .. (2 + column), "Warnschild unten")
        geometry_expect10(nm10(x, 2, z) == "agitator_nodes:government_warning_"
          .. column, "Warnschild oben")
        geometry_expect10(nm10(x, 3, z) == "air", "Warnschildluft")
      elseif c == "T" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_lawn", "Baumrasen")
        for y = 1, 10 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:tree_trunk",
            string.format("Grossbaumstamm %d,%d y=%d", x, z, y))
        end
        for y = 7, 13 do
          local rad = (y == 7 or y == 13) and 2 or 3
          for dx = -rad, rad do
            for dz = -rad, rad do
              if dx * dx + dz * dz <= rad * rad + 2 then
                local expected = (dx == 0 and dz == 0 and y <= 10)
                  and "agitator_nodes:tree_trunk" or "agitator_nodes:tree_leaves"
                geometry_expect10(nm10(x + dx, y, z + dz) == expected,
                  string.format("Grossbaumkrone %d,%d y=%d dx=%d dz=%d", x, z, y, dx, dz))
              end
            end
          end
        end
        geometry_expect10(nm10(x, 14, z) == "air", "Grossbaumluft")
      elseif c == "G" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:government_lawn", "Geschuetzter Rasen")
        geometry_expect10(nm10(x, 1, z) == "air", "Rasenluft")
      elseif c == "S" then
        geometry_expect10(nm10(x, 1, z) == "agitator_nodes:government_stone", "S-Sockel")
        for y = 2, 4 do
          geometry_expect10(nm10(x, y, z) == "agitator_nodes:government_wall", "S-Wand")
        end
        geometry_expect10(nm10(x, 5, z) == "air", "S-Luft")
      elseif c == "-" or c == "P" or c == "C" or c == "N" then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:asphalt", "Strasse")
        geometry_expect10(nm10(x, 1, z) == "air" and nm10(x, 2, z) == "air", "Strassenluft")
      elseif c == "," then
        geometry_expect10(nm10(x, 0, z) == "agitator_nodes:cobble", "Platz")
        geometry_expect10(nm10(x, 1, z) == "air" and nm10(x, 2, z) == "air", "Platzluft")
      end
    end
  end
  for y = 1, 24 do
    for x = 120, 137 do
      local expected = k_material10(x, 46, y)
      if y <= 7 and (x == 122 or x == 128 or x == 129 or x == 135) then
        expected = "agitator_nodes:government_stone"
      elseif y <= 7 and ((x >= 123 and x <= 127) or (x >= 130 and x <= 134)) then
        expected = "agitator_nodes:government_glass"
      end
      if y == 8 and x >= 122 and x <= 135 then
        expected = "agitator_nodes:government_stone"
      end
      for _, flag in ipairs({
        { key = "blue", x = 120 },
        { key = "black", x = 136 },
      }) do
        if (x == flag.x or x == flag.x + 1) and y >= 7 and y <= 10 then
          local column = flag.x + 1 - x
          local row = 10 - y
          expected = "agitator_nodes:government_flag_" .. flag.key
            .. "_" .. (column + 2 * row)
        end
      end
      geometry_expect10(nm10(x, y, 46) == expected,
        string.format("Kanzleramtstuer %d y=%d %s", x, y, expected))
    end
  end
  for x = 123, 134 do
    if x <= 127 or x >= 130 then
      for y = 1, 7 do
        geometry_expect10(nm10(x, y, 45) == "air", "Wand hinter Glastuer")
      end
    end
  end
  geometry_expect10(nm10(128, 12, 20) == "air", "Kubus innen nicht hohl")
  check("Level 10 Regierung: Regierungsmaterialien, H-Huellen, Nische, Fahnen, Grossbaeume, Brunnen und Schilder zellgenau",
    geometry10, geometry_bad10)

  local doors_ok10 = door_pairs10 == 22 and #h_door_list10 == 22
  for _, door in ipairs(h_door_list10) do
    local x, z, ox, oz = door[1], door[2], door[3], door[4]
    doors_ok10 = doors_ok10
      and nm10(x, 1, z) == "agitator_nodes:government_door_lower"
      and nm10(x, 2, z) == "agitator_nodes:government_door_upper"
      and road10(map_char10(x + ox, z + oz))
      and nm10(x + ox, 1, z + oz) == "air"
      and nm10(x + ox, 2, z + oz) == "air"
  end
  for _, part in ipairs({ "lower", "upper" }) do
    local def = registered_nodes["agitator_nodes:government_door_" .. part]
    doors_ok10 = doors_ok10 and def ~= nil and def.walkable == true
      and def.groups ~= nil and def.groups.unbreakable == 1
      and def.tiles[1] == "agitator_door_" .. part .. ".png"
  end
  check("Level 10 Regierung: 22 geschlossene Haustueren an den Strassenseiten",
    doors_ok10, string.format("pairs=%d", door_pairs10))

  local lawn_def10 = registered_nodes["agitator_nodes:government_lawn"]
  local water_def10 = registered_nodes["agitator_nodes:government_water"]
  local warning_ok10 = lawn_def10 ~= nil and lawn_def10.walkable == true
    and lawn_def10.groups ~= nil and lawn_def10.groups.protected_lawn == 1
    and lawn_def10.groups.npc_blocked == 1
    and water_def10 ~= nil and water_def10.walkable == false
    and water_def10.liquidtype == "source" and water_def10.drowning == 1
    and water_def10.liquid_renewable == false
    and water_def10.groups ~= nil and water_def10.groups.not_sprayable == 1
  for tile = 0, 3 do
    local def = registered_nodes["agitator_nodes:government_warning_" .. tile]
    local column, row = tile % 2, math.floor(tile / 2)
    local expected = "agitator_regierung_warning.png^[sheet:2x2:"
      .. column .. "," .. row .. "]"
    warning_ok10 = warning_ok10 and def ~= nil and def.tiles[5] == expected
      and def.light_source == 4 and def.groups ~= nil
      and def.groups.not_sprayable == 1 and def.groups.unbreakable == 1
  end
  check("Level 10 Regierung: Rasen-, Wasser- und vier Warnschild-Nodes mit korrekten Eigenschaften",
    warning_ok10, "Node-Definitionen")
  local glass_def10 = registered_nodes["agitator_nodes:government_glass"]
  local facade_nodes_ok10 = glass_def10 ~= nil and glass_def10.walkable == true
    and glass_def10.drawtype == "glasslike" and glass_def10.light_source == 3
    and glass_def10.groups ~= nil and glass_def10.groups.unbreakable == 1
    and glass_def10.groups.not_sprayable == 1
  for _, color in ipairs({ "blue", "black" }) do
    for tile = 0, 7 do
      local def = registered_nodes["agitator_nodes:government_flag_" .. color .. "_" .. tile]
      local column, row = tile % 2, math.floor(tile / 2)
      local expected = "agitator_regierung_flag_" .. color
        .. ".png^[sheet:2x4:" .. column .. "," .. row .. "]"
      facade_nodes_ok10 = facade_nodes_ok10 and def ~= nil and def.walkable == true
        and def.tiles[5] == expected and def.groups ~= nil
        and def.groups.unbreakable == 1 and def.groups.not_sprayable == 1
    end
  end
  check("Level 10 Regierung: Glas blockiert und sechzehn Fahnenkacheln sind unbespruehbar",
    facade_nodes_ok10, "Glas- und Fahnen-Node-Definitionen")
  check("Level 10 Regierung: Keine zusaetzlichen Wandlampen",
    lamp_count10 == 0, string.format("lamp_count=%d", lamp_count10))
  local warning_key10 = minetest.pos_to_string(vector.new(origin10.x + 60, 1, origin10.z + 233))
  local warning_direct10 = TagAgitator.graffiti.place_graffiti(
    vector.new(origin10.x + 60, 1, origin10.z + 233), { x = 0, y = 0, z = 1 }, nil)
  check("Level 10 Regierung: Warnschild nimmt kein Graffiti an",
    warning_direct10 == false and TagAgitator.graffiti.storage[warning_key10] == nil,
    string.format("direct=%s", tostring(warning_direct10)))
  TagAgitator.graffiti.remove_entry(warning_key10)

  local free_map10, free_count10 = {}, 0
  for z = 0, 255 do
    for x = 0, 255 do
      local ground_def = registered_nodes[nm10(x, 0, z)]
      local feet_def = registered_nodes[nm10(x, 1, z)]
      local head_def = registered_nodes[nm10(x, 2, z)]
      local free = ground_def and ground_def.walkable
        and not (feet_def and feet_def.walkable)
        and not (head_def and head_def.walkable)
      if free then
        free_map10[z * 256 + x] = true
        free_count10 = free_count10 + 1
      end
    end
  end
  local reached_map10 = { [244 * 256 + 128] = true }
  local queue10 = { { 128, 244 } }
  local head10 = 1
  while queue10[head10] do
    local cur = queue10[head10]
    head10 = head10 + 1
    for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
      local nx, nz = cur[1] + d[1], cur[2] + d[2]
      if nx >= 0 and nx < 256 and nz >= 0 and nz < 256 then
        local key = nz * 256 + nx
        if free_map10[key] and not reached_map10[key] then
          reached_map10[key] = true
          queue10[#queue10 + 1] = { nx, nz }
        end
      end
    end
  end
  local reached_count10, sealed_h10, sealed_k10 = 0, 0, 0
  local reach_ok10 = true
  for _ in pairs(reached_map10) do reached_count10 = reached_count10 + 1 end
  for z = 0, 255 do
    for x = 0, 255 do
      local c = map_char10(x, z)
      local reached = reached_map10[z * 256 + x] == true
      local player_cell = open10(c) or c == "G"
      if reached ~= player_cell then reach_ok10 = false end
      if c == "H" and free_map10[z * 256 + x] and not reached then
        sealed_h10 = sealed_h10 + 1
      elseif c == "K" and free_map10[z * 256 + x] and not reached then
        sealed_k10 = sealed_k10 + 1
      end
    end
  end
  check("Level 10 Regierung: 52633 Spielerzellen erreicht, Rasen betretbar und H-/K-Innenraeume versiegelt",
    reach_ok10 and reached_count10 == 52633 and free_count10 > reached_count10
      and sealed_h10 > 0 and sealed_k10 > 0,
    string.format("free=%d reached=%d sealed_h=%d sealed_k=%d ok=%s",
      free_count10, reached_count10, sealed_h10, sealed_k10, tostring(reach_ok10)))

  local npc_home10 = civilians10[1]
  local npc_base_ok10 = agitator_npcs.wander.is_reachable_spot(npc_home10, 10, npc_home10)
  local npc_lawn10 = vector.new(origin10.x + 56, 1, origin10.z + 144)
  local npc_lawn_ok10 = not agitator_npcs.wander.is_reachable_spot(npc_lawn10, 10, npc_home10)
  check("Level 10 Regierung: NPC-Navigation sperrt geschuetzten Rasen",
    npc_base_ok10 and npc_lawn_ok10,
    string.format("base=%s lawn=%s", tostring(npc_base_ok10), tostring(npc_lawn_ok10)))

  local function npc_bad10(pos)
    local x = math.floor(pos.x - origin10.x)
    local z = math.floor(pos.z - origin10.z)
    if x < 0 or x >= 256 or z < 0 or z >= 256 then return true end
    local c = map_char10(x, z)
    return reached_map10[z * 256 + x] ~= true or c == "G" or c == "T"
  end
  local saved_random10_npc = math.random
  local random_state10_npc = 1
  local function random10_npc(a, b)
    random_state10_npc = (random_state10_npc * 74 + 39) % 2147483647
    local value = random_state10_npc / 2147483647
    if a ~= nil and b ~= nil then
      return a + math.floor(value * (b - a + 1))
    end
    if a ~= nil then return 1 + math.floor(value * a) end
    return value
  end
  local saved_objects10_npc = #objects_list
  math.random = random10_npc
  local spawned10_npc = agitator_npcs.spawn_civilians(10, 40)
  local spawn_total10_npc, spawn_bad10_npc = 0, 0
  for index = saved_objects10_npc + 1, #objects_list do
    local obj = objects_list[index]
    local ent = obj and obj:get_luaentity()
    if ent and ent.name == "agitator_npcs:passant" then
      spawn_total10_npc = spawn_total10_npc + 1
      if npc_bad10(obj:get_pos()) then spawn_bad10_npc = spawn_bad10_npc + 1 end
    end
  end
  check("Level 10 Regierung: 40 NPC-Spawns auf erreichbaren Nicht-Rasen-Zellen",
    spawned10_npc == 40 and spawn_total10_npc == 40 and spawn_bad10_npc == 0,
    string.format("spawned=%d total=%d bad=%d",
      spawned10_npc, spawn_total10_npc, spawn_bad10_npc))
  for index = #objects_list, saved_objects10_npc + 1, -1 do
    objects_list[index]:remove()
    objects_list[index] = nil
  end
  local wander_total10, wander_bad10, wander_moved10 = 0, 0, 0
  random_state10_npc = 991
  for _, base in ipairs(civilians10) do
    local entity = { home_origin = base,
      object = { get_pos = function() return base end } }
    for _ = 1, 20 do
      local target = agitator_npcs.wander.wander_target(entity)
      wander_total10 = wander_total10 + 1
      if npc_bad10(target) then wander_bad10 = wander_bad10 + 1 end
      if target.x ~= base.x or target.z ~= base.z then wander_moved10 = wander_moved10 + 1 end
    end
  end
  math.random = saved_random10_npc
  agitator_npcs.wander.reset_navigation()
  check("Level 10 Regierung: 800 Wanderziele bleiben auf Wegen und verlassen den Rasen nicht",
    wander_total10 == 800 and wander_bad10 == 0 and wander_moved10 > 40,
    string.format("total=%d bad=%d moved=%d",
      wander_total10, wander_bad10, wander_moved10))

  do
    local passant_def10 = registered_entities["agitator_npcs:passant"]
    local saved_objects10_move = #objects_list
    local saved_random10_move = math.random
    random_state10_npc = 6
    math.random = random10_npc
    local move_start10 = vector.new(origin10.x + 147, 1, origin10.z + 172)
    local move_obj10 = minetest.add_entity(move_start10, "agitator_npcs:passant",
      string.format("%d,%d,%d", move_start10.x, move_start10.y, move_start10.z))
    local move_ent10 = move_obj10 and move_obj10:get_luaentity()
    local move_setup_ok10 = move_ent10 ~= nil
    local lawn_entries10, first_lawn_entry10, target_changes10 = 0, nil, 0
    if move_ent10 then
      move_ent10.level_index = 10
      move_ent10.home_origin = move_start10
      move_ent10.check_timer = 999
      move_ent10.stuck_timer = 0
      move_ent10.block_log_timer = 999
      move_ent10.still_log_timer = 999
      move_ent10.target = vector.new(origin10.x + 161, 1, origin10.z + 172)
      local initial_ground10 = minetest.get_node(
        vector.new(origin10.x + 148, 0, origin10.z + 172))
      local initial_def10 = registered_nodes[initial_ground10.name]
      move_setup_ok10 = initial_def10 ~= nil and initial_def10.groups ~= nil
        and initial_def10.groups.npc_blocked == 1
      local previous_target10 = move_ent10.target
      for step = 1, 200 do
        passant_def10.on_step(move_ent10, 0.2)
        if move_ent10.target ~= previous_target10 then
          target_changes10 = target_changes10 + 1
          previous_target10 = move_ent10.target
        end
        local velocity10 = move_obj10:get_velocity()
        local pos10 = move_obj10:get_pos()
        move_obj10:set_pos(vector.new(pos10.x + velocity10.x * 0.2,
          pos10.y, pos10.z + velocity10.z * 0.2))
        local new_pos10 = move_obj10:get_pos()
        local ground_y10 = math.floor(new_pos10.y + 0.6) - 1
        local ground10 = minetest.get_node(vector.new(
          math.floor(new_pos10.x), ground_y10, math.floor(new_pos10.z)))
        local ground_def10 = registered_nodes[ground10.name]
        if ground_def10 and ground_def10.groups
            and ground_def10.groups.npc_blocked == 1 then
          lawn_entries10 = lawn_entries10 + 1
          if not first_lawn_entry10 then first_lawn_entry10 = step end
        end
      end
    end
    local move_final10 = move_obj10
      and minetest.pos_to_string(move_obj10:get_pos()) or "nil"
    math.random = saved_random10_move
    for index = #objects_list, saved_objects10_move + 1, -1 do
      objects_list[index]:remove()
      objects_list[index] = nil
    end
    agitator_npcs.wander.reset_navigation()
    check("Level 10 Regierung: Echte NPC-Bewegung und Ausweichen betreten keinen Rasen",
      move_setup_ok10 and lawn_entries10 == 0 and target_changes10 > 0,
      string.format("setup=%s entries=%d first=%s changes=%d final=%s",
        tostring(move_setup_ok10), lawn_entries10, tostring(first_lawn_entry10),
        target_changes10, move_final10))
  end

  do
    local saved_active10 = TagAgitator.police.active
    local saved_players10 = players_list
    local saved_pending10 = pending
    local saved_objects10 = #objects_list
    local saved_current10 = agitator.current_level
    local saved_running10 = agitator.level.running
    local saved_random10_alarm = math.random
    local saved_captured10 = TagAgitator.captured.is_captured
    TagAgitator.police.active = {}
    players_list, pending = {}, {}
    agitator.current_level = 10
    agitator.level.running = true
    agitator.reset_grass_alarms()
    local outside10 = vector.new(origin10.x + 56, 1, origin10.z + 143)
    local target10 = vector.new(origin10.x + 56, 1, origin10.z + 144)
    local player10 = make_player("regierung_grass", outside10)
    players_list = { player10 }
    players_by_name["regierung_grass"] = player10
    local near_obj10 = minetest.add_entity(
      vector.new(target10.x + 4, 1, target10.z), "tag_agitator:police")
    local far_obj10 = minetest.add_entity(
      vector.new(target10.x + 20, 1, target10.z), "tag_agitator:police")
    local near10 = near_obj10:get_luaentity()
    local far10 = far_obj10:get_luaentity()
    near10.state, far10.state = "PATROL", "PATROL"
    near10.waypoints, far10.waypoints = nil, nil
    near10.female, far10.female = false, false
    local alarm_sounds10 = #played_sounds
    agitator.check_grass_alarms(0.1)
    local outside_ok10 = near10.state == "PATROL" and far10.state == "PATROL"
    player10:set_pos(target10)
    agitator.check_grass_alarms(0.1)
    local entry_ok10 = outside_ok10 and near10.state == "CHASE"
      and far10.state == "PATROL" and near10.target == nil
      and near10.searching == false and near10.last_known ~= nil
      and vector.distance(near10.last_known, target10) < 0.01
    agitator.check_grass_alarms(1.0)
    local standing_ok10 = near10.state == "CHASE" and far10.state == "PATROL"
    check("Level 10 Regierung: Rasenalarm beim Betreten, naechster freier Cop und stumm",
      entry_ok10 and standing_ok10 and #played_sounds == alarm_sounds10,
      string.format("outside=%s entry=%s standing=%s near=%s far=%s sounds=+%d",
        tostring(outside_ok10), tostring(entry_ok10), tostring(standing_ok10),
        near10.state, far10.state, #played_sounds - alarm_sounds10))

    player10:set_pos(outside10)
    agitator.check_grass_alarms(0.1)
    player10:set_pos(target10)
    agitator.check_grass_alarms(0.1)
    local cooldown_ok10 = far10.state == "PATROL"
    player10:set_pos(outside10)
    agitator.check_grass_alarms(8.1)
    player10:set_pos(target10)
    agitator.check_grass_alarms(0.1)
    local second_ok10 = cooldown_ok10 and far10.state == "CHASE"
      and far10.target == nil and far10.last_known ~= nil
      and vector.distance(far10.last_known, target10) < 0.01
      and near10.state == "CHASE"
    check("Level 10 Regierung: Acht Sekunden Cooldown und zweiter Alarm nimmt naechsten freien Cop",
      second_ok10,
      string.format("cooldown=%s second=%s near=%s far=%s",
        tostring(cooldown_ok10), tostring(second_ok10), near10.state, far10.state))

    players_list = {}
    near_obj10:set_pos(vector.new(target10.x, 1, target10.z + 1))
    math.random = function() return 0.5 end
    police_def.on_step(near10, 0.1)
    local search_ok10 = near10.searching == true and near10.search_target ~= nil
      and near10.last_known ~= nil and vector.distance(near10.last_known, target10) < 0.01
    check("Level 10 Regierung: Alarmierter Cop sucht um die Rasenposition",
      search_ok10,
      string.format("searching=%s target=%s",
        tostring(near10.searching), tostring(near10.search_target ~= nil)))

    do
      local saved_spray_active10 = TagAgitator.graffiti.active
      local saved_spray_cooldowns10 = TagAgitator.graffiti.cooldowns
      local saved_shake10 = TagAgitator.config.spray_shake_sound
      TagAgitator.graffiti.active = {}
      TagAgitator.graffiti.cooldowns = {}
      TagAgitator.config.spray_shake_sound = ""
      near10.state, far10.state = "PATROL", "PATROL"
      near10.target, far10.target = nil, nil
      near10.last_known, far10.last_known = nil, nil
      near10.searching, far10.searching = false, false
      agitator.reset_grass_alarms()
      players_list = { player10 }
      player10:set_pos(outside10)
      local spray_under10 = vector.new(target10.x, 0, target10.z)
      local spray_point10 = {
        type = "node", under = spray_under10,
        above = vector.new(target10.x, 1, target10.z),
      }
      local spray_can10 = registered_craftitems["tag_agitator:spray_can"]
      local function start_spray10(point)
        spray_can10.on_use(nil, player10, point)
        return TagAgitator.graffiti.active["regierung_grass"]
      end
      local spray_sounds10 = #played_sounds
      local first_job10 = start_spray10(spray_point10)
      local first_ok10 = first_job10 ~= nil and near10.state == "CHASE"
        and far10.state == "PATROL" and near10.target == nil
        and near10.searching == false and near10.last_known ~= nil
        and vector.distance(near10.last_known, target10) < 0.01
      local first_target10 = near10.last_known and vector.new(
        near10.last_known.x, near10.last_known.y, near10.last_known.z)
      local duplicate_job10 = start_spray10(spray_point10)
      local duplicate_ok10 = duplicate_job10 == first_job10
        and near10.state == "CHASE" and far10.state == "PATROL"
      TagAgitator.graffiti.cancel_spray(player10)
      local second_job10 = start_spray10(spray_point10)
      local cooldown_ok10 = second_job10 ~= nil and second_job10 ~= first_job10
        and near10.state == "CHASE" and far10.state == "PATROL"
      TagAgitator.graffiti.cancel_spray(player10)
      agitator.check_grass_alarms(8.2)
      local third_job10 = start_spray10(spray_point10)
      local second_ok10 = third_job10 ~= nil and near10.state == "CHASE"
        and far10.state == "CHASE" and far10.last_known ~= nil
        and vector.distance(far10.last_known, target10) < 0.01
        and first_target10 ~= nil and near10.last_known ~= nil
        and vector.distance(near10.last_known, first_target10) < 0.01
      TagAgitator.graffiti.cancel_spray(player10)
      check("Level 10 Regierung: Spruehstart auf Rasen alarmiert naechsten Cop stumm",
        first_ok10 and duplicate_ok10 and #played_sounds == spray_sounds10,
        string.format("first=%s duplicate=%s near=%s far=%s sounds=+%d",
          tostring(first_ok10), tostring(duplicate_ok10),
          near10.state, far10.state, #played_sounds - spray_sounds10))
      check("Level 10 Regierung: Spruehalarm teilt Cooldown und nimmt spaeter naechsten freien Cop",
        cooldown_ok10 and second_ok10 and #played_sounds == spray_sounds10,
        string.format("cooldown=%s second=%s near=%s far=%s sounds=+%d",
          tostring(cooldown_ok10), tostring(second_ok10),
          near10.state, far10.state, #played_sounds - spray_sounds10))

      local ordinary_under10 = nil
      local ordinary_z10 = 1
      while ordinary_z10 <= 254 and not ordinary_under10 do
        for x = 1, 254 do
          if map_char10(x, ordinary_z10) == "H"
              and nm10(x, 0, ordinary_z10) == "agitator_nodes:grass" then
            ordinary_under10 = vector.new(origin10.x + x, 0, origin10.z + ordinary_z10)
            break
          end
        end
        ordinary_z10 = ordinary_z10 + 1
      end
      near10.state, far10.state = "PATROL", "PATROL"
      near10.target, far10.target = nil, nil
      near10.last_known, far10.last_known = nil, nil
      near10.searching, far10.searching = false, false
      agitator.reset_grass_alarms()
      player10:set_pos(outside10)
      local ordinary_job10 = ordinary_under10 and start_spray10({
        type = "node", under = ordinary_under10,
        above = vector.new(ordinary_under10.x, 1, ordinary_under10.z),
      })
      local ordinary_spray_ok10 = ordinary_job10 ~= nil
        and near10.state == "PATROL" and far10.state == "PATROL"
      if ordinary_job10 then TagAgitator.graffiti.cancel_spray(player10) end
      TagAgitator.captured.is_captured = function() return true end
      agitator.reset_grass_alarms()
      local captured_job10 = start_spray10(spray_point10)
      local captured_spray_ok10 = captured_job10 == nil
        and near10.state == "PATROL" and far10.state == "PATROL"
      TagAgitator.captured.is_captured = saved_captured10
      check("Level 10 Regierung: Gewöhnliches Gras und Gefangene loesen keinen Spruehalarm aus",
        ordinary_spray_ok10 and captured_spray_ok10
          and #played_sounds == spray_sounds10,
        string.format("ordinary=%s captured=%s sounds=+%d",
          tostring(ordinary_spray_ok10), tostring(captured_spray_ok10),
          #played_sounds - spray_sounds10))
      TagAgitator.graffiti.active = saved_spray_active10
      TagAgitator.graffiti.cooldowns = saved_spray_cooldowns10
      TagAgitator.config.spray_shake_sound = saved_shake10
      agitator.reset_grass_alarms()
    end

    local ordinary10 = nil
    local ordinary_z10 = 1
    while ordinary_z10 <= 254 and not ordinary10 do
      for x = 1, 254 do
        if map_char10(x, ordinary_z10) == "H"
            and nm10(x, 0, ordinary_z10) == "agitator_nodes:grass" then
          ordinary10 = vector.new(origin10.x + x, 1, origin10.z + ordinary_z10)
          break
        end
      end
      ordinary_z10 = ordinary_z10 + 1
    end
    near10.state, far10.state = "PATROL", "PATROL"
    near10.target, far10.target = nil, nil
    near10.last_known, far10.last_known = nil, nil
    near10.searching, far10.searching = false, false
    agitator.reset_grass_alarms()
    players_list = { player10 }
    player10:set_pos(ordinary10 or outside10)
    agitator.check_grass_alarms(0.1)
    local ordinary_ok10 = ordinary10 ~= nil and near10.state == "PATROL"
      and far10.state == "PATROL"
    player10:set_pos(target10)
    TagAgitator.captured.is_captured = function() return true end
    agitator.reset_grass_alarms()
    agitator.check_grass_alarms(0.1)
    local captured_ok10 = near10.state == "PATROL" and far10.state == "PATROL"
    check("Level 10 Regierung: Gewöhnliches Gras und gefangene Spieler loesen keinen Rasenalarm aus",
      ordinary_ok10 and captured_ok10 and #played_sounds == alarm_sounds10,
      string.format("ordinary=%s captured=%s sounds=+%d",
        tostring(ordinary_ok10), tostring(captured_ok10), #played_sounds - alarm_sounds10))

    TagAgitator.captured.is_captured = saved_captured10
    agitator.level.running = false
    agitator.check_grass_alarms(0.1)
    agitator.reset_grass_alarms()
    players_by_name["regierung_grass"] = nil
    for index = #objects_list, saved_objects10 + 1, -1 do
      objects_list[index]:remove()
      objects_list[index] = nil
    end
    TagAgitator.police.active = saved_active10
    players_list = saved_players10
    pending = saved_pending10
    agitator.current_level = saved_current10
    agitator.level.running = saved_running10
    math.random = saved_random10_alarm
  end

  local saved_current10_map = agitator.current_level
  agitator.current_level = 10
  local edge_player10 = make_player("regierung_edge",
    vector.new(origin10.x + 255, 1, origin10.z + 255))
  local edge_texture10 = agitator.minimap_texture(edge_player10)
  check("Level 10 Regierung: Bereich und HUD nutzen 256er-Grenzen und 768er-Minimap",
    agitator.in_level_area(vector.new(origin10.x + 255, 1, origin10.z + 255))
      and not agitator.in_level_area(vector.new(origin10.x + 256, 1, origin10.z))
      and not agitator.in_level_area(vector.new(origin10.x, 1, origin10.z + 256))
      and edge_texture10 ~= nil and edge_texture10:find(
        "144x144:-624,-624=agitator_mapgen_minimap_level10.png", 1, true) ~= nil,
    tostring(edge_texture10 and edge_texture10:sub(1, 180)))
  agitator.current_level = saved_current10_map

  local menu10 = make_player("regierung_menu", { x = 0, y = 20, z = 0 })
  players_by_name["regierung_menu"] = menu10
  local saved_shown10 = shown_formspecs
  shown_formspecs = {}
  for _, f in ipairs(registered_on_receive) do
    f(menu10, "agitator:levels", { level_sel = "Level 10" })
  end
  local last10 = shown_formspecs[#shown_formspecs]
  check("Level 10 Regierung: Menue mit Meta, Daemmerung und 768er-Minimap",
    last10 ~= nil and last10.spec:find(
      "image[4,1;6.5,6.5;agitator_mapgen_minimap_level10.png]", 1, true) ~= nil
      and last10.spec:find("Zeit: 12:00", 1, true) ~= nil
      and last10.spec:find("Symbole: 12", 1, true) ~= nil
      and last10.spec:find("Cops: 30", 1, true) ~= nil
      and last10.spec:find("Passanten: 40", 1, true) ~= nil
      and last10.spec:find("Karte fuer 5 bis 12 Spieler ausgelegt.", 1, true) ~= nil
      and last10.spec:find("Tageszeit: Daemmerung", 1, true) ~= nil,
    tostring(last10 and last10.spec:sub(1, 240)))
  shown_formspecs = saved_shown10
  players_by_name["regierung_menu"] = nil

  local saved_level10_score = agitator.current_level
  local saved_running10_score = agitator.level.running
  local saved_symbols10_score = agitator.level.symbols
  local saved_counted10_score = agitator.counted_symbols
  TagAgitator.graffiti.clear_all()
  agitator.current_level = 10
  agitator.level.running = true
  local base_symbol10 = vector.new(origin10.x + 2, 1, origin10.z + 2)
  local exact_symbol10 = vector.new(origin10.x + 27, 1, origin10.z + 2)
  local beyond_symbol10 = vector.new(origin10.x + 28, 1, origin10.z + 2)
  TagAgitator.graffiti.place_graffiti(base_symbol10, { x = 0, y = 0, z = 1 }, nil)
  TagAgitator.graffiti.place_graffiti(exact_symbol10, { x = 0, y = 0, z = 1 }, nil)
  local exact_count10 = agitator.level.symbols
  TagAgitator.graffiti.place_graffiti(beyond_symbol10, { x = 0, y = 0, z = 1 }, nil)
  check("Level 10 Regierung: Symbolabstand 25, genau 25 nicht und 26 gezaehlt",
    exact_count10 == 1 and agitator.level.symbols == 2
      and agitator.counted_symbols[minetest.pos_to_string(exact_symbol10)] == nil
      and agitator.counted_symbols[minetest.pos_to_string(beyond_symbol10)] ~= nil,
    string.format("exact=%d beyond=%d", exact_count10, agitator.level.symbols))
  TagAgitator.graffiti.clear_all()
  agitator.current_level = saved_level10_score
  agitator.level.running = saved_running10_score
  agitator.level.symbols = saved_symbols10_score
  agitator.counted_symbols = saved_counted10_score

  local saved_players10_final = players_list
  local saved_pending10_final = pending
  local saved_random10_final = math.random
  local saved_objects10_final = #objects_list
  players_list, pending = {}, {}
  math.random = function(_) return 1 end
  agitator.start_level(9)
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  agitator.level.running = true
  agitator.level.symbols = mg.LEVELS[9].required_symbols
  agitator.win_level()
  local planned10 = #pending == 1 and agitator.current_level == 9
  for _, p in ipairs(pending) do p.f() end
  pending = {}
  local started_cops10, started_civilians10 = 0, 0
  for index = saved_objects10_final + 1, #objects_list do
    local obj = objects_list[index]
    local ent = obj and obj:get_luaentity()
    if ent and not obj.removed and ent.name == "tag_agitator:police" then
      started_cops10 = started_cops10 + 1
    end
    if ent and not obj.removed and ent.name == "agitator_npcs:passant" then
      started_civilians10 = started_civilians10 + 1
    end
  end
  local advanced10 = planned10 and agitator.current_level == 10
    and agitator.level.running == true and started_cops10 == 30
    and started_civilians10 == 40
  check("Level 10 Regierung: Auto-Advance aus Level 9 spawnt 30 Cops und 40 Passanten",
    advanced10,
    string.format("planned=%s current=%s running=%s cops=%d civilians=%d",
      tostring(planned10), tostring(agitator.current_level),
      tostring(agitator.level.running), started_cops10, started_civilians10))
  local far10 = minetest.add_entity(
    vector.new(origin10.x + 255, 1, origin10.z + 255),
    "agitator_npcs:passant", "2700,1,255")
  agitator.level.running = true
  agitator.level.symbols = cfg10.required_symbols
  agitator.win_level()
  local final10 = agitator.current_level == 10 and agitator.level.running == false
    and #pending == 0 and far10 ~= nil and far10.removed == true
  check("Level 10 Regierung: Finaler Sieg ohne Auto-Advance und Cleanup bis zur 256er-Ecke",
    final10,
    string.format("current=%s running=%s pending=%d far=%s",
      tostring(agitator.current_level), tostring(agitator.level.running),
      #pending, tostring(far10 and far10.removed)))
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random10_final
  players_list, pending = saved_players10_final, saved_pending10_final
  vm_last = saved_vm10
end

do
  -- Coverage Batch 1e: tag_agitator/init.lua (Einstiegspunkt) — Load-Kette,
  -- graffiti.load beim Start und persist ueber on_shutdown waren ungesichert.
  -- ALS LETZTER Testblock: das Nachladen registriert Globalsteps doppelt,
  -- danach folgt nur noch die Ergebnis-Ausgabe.
  TagAgitator.graffiti.clear_all()
  storage_data["graffiti"] = nil
  local pos = {x=600, y=1, z=600}
  TagAgitator.graffiti.place_graffiti(pos, {x=0, y=0, z=1}, nil)
  local key = minetest.pos_to_string(pos)
  for k in pairs(TagAgitator.graffiti.storage) do
    TagAgitator.graffiti.storage[k] = nil
  end
  local n_shutdown_vorher = #registered_shutdown
  local ok, err = pcall(dofile, "mods/tag_agitator/init.lua")
  check("Init: Einstiegspunkt laedt crash-frei", ok == true, tostring(err))
  check("Init: Start liest Graffiti-Storage ein (graffiti.load)",
    ok == true and TagAgitator.graffiti.storage[key] ~= nil,
    string.format("ok=%s key=%s", tostring(ok),
      tostring(TagAgitator.graffiti.storage[key] ~= nil)))
  check("Init: on_shutdown zusaetzlich registriert",
    #registered_shutdown > n_shutdown_vorher,
    string.format("%d -> %d", n_shutdown_vorher, #registered_shutdown))
  storage_data["graffiti"] = nil
  for i = n_shutdown_vorher + 1, #registered_shutdown do
    registered_shutdown[i]()
  end
  check("Init: Shutdown-Handler persistiert den Storage",
    storage_data["graffiti"] ~= nil and storage_data["graffiti"] ~= "",
    tostring(storage_data["graffiti"]))
  TagAgitator.graffiti.clear_all()
  storage_data["graffiti"] = nil
end

local fails = 0
for _, r in ipairs(results) do
  print((r.ok and "PASS" or "FAIL") .. "  " .. r.name .. (r.ok and "" or ("  -- " .. r.detail)))
  if not r.ok then fails = fails + 1 end
end
print(("\n%d/%d bestanden"):format(#results - fails, #results))
if fails > 0 then os.exit(1) end
''')


if COVERAGE:
    lua.globals().cov_out_path = os.environ.get("KUEKEN_COVERAGE_OUT",
                                                "coverage_calls.txt")
    lua.globals().cov_lines_out_path = os.environ.get(
        "KUEKEN_COVERAGE_LINES_OUT", "coverage_lines.txt")
    lua.globals().cov_active_out_path = os.environ.get(
        "KUEKEN_COVERAGE_ACTIVE_OUT", "coverage_active.txt")
    lua.execute(r'''
local out = io.open(cov_out_path, "w")
for src, lines in pairs(_G.__cov) do
  local lns = {}
  for ln in pairs(lines) do lns[#lns+1] = tonumber(ln) end
  table.sort(lns)
  local strs = {}
  for _, ln in ipairs(lns) do strs[#strs+1] = tostring(ln) end
  out:write(src .. " " .. table.concat(strs, ",") .. "\n")
end
out:close()
local out2 = io.open(cov_lines_out_path, "w")
for src, lines in pairs(_G.__covlines) do
  local lns = {}
  for ln in pairs(lines) do lns[#lns+1] = tonumber(ln) end
  table.sort(lns)
  local strs = {}
  for _, ln in ipairs(lns) do strs[#strs+1] = tostring(ln) end
  out2:write(src .. " " .. table.concat(strs, ",") .. "\n")
end
out2:close()
local out3 = io.open(cov_active_out_path, "w")
for src, lines in pairs(_G.__covactive) do
  local lns = {}
  for ln in pairs(lines) do lns[#lns+1] = tonumber(ln) end
  table.sort(lns)
  local strs = {}
  for _, ln in ipairs(lns) do strs[#strs+1] = tostring(ln) end
  out3:write(src .. " " .. table.concat(strs, ",") .. "\n")
end
out3:close()
''')
