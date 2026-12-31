-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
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
