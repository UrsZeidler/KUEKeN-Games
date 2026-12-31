-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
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
