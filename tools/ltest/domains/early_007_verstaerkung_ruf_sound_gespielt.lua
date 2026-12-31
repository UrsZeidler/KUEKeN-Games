-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.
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
read_literal = function(code, i)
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
extract_s_strings = function(code)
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
read_tr_keys = function(path)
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
