-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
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
