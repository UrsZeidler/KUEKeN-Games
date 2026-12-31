-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.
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

chat_contains_late = function(part)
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
check("Spielerinfo Level 4", chat_contains_late("Karte fuer 3 bis 8 Spieler ausgelegt."))
check("Warnung bei zu wenigen Spielern",
  chat_contains_late("Nur 0 Spieler anwesend - Karte ist fuer mindestens 3 ausgelegt."))

-- Warnung bei zu vielen Spielern (Level 1: max 4, aktuell 9)
players_list = {}
for i = 1, 9 do
  players_list[#players_list + 1] = make_player("extra" .. i, {x = 0, y = 20, z = 0})
end
chat_lines = {}
agitator.start_level(1)
for _, p in ipairs(pending) do p.f() end
check("Warnung bei zu vielen Spielern",
  chat_contains_late("9 Spieler anwesend - Karte ist fuer hoechstens 4 ausgelegt."))

-- Level-Menue: /agitator (ohne Sub) oeffnet Formspec mit Meta + Minimap
 cmd = registered_chatcommands["agitator"]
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
 cmd_ok = cmd.func("urs", "")
 last = shown_formspecs[#shown_formspecs]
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
 menu_handled = false
for _, f in ipairs(registered_on_receive) do
  if f(urs, "agitator:levels", { level_sel = "Level 2" }) then
    menu_handled = true
  end
end
 last2 = shown_formspecs[#shown_formspecs]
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
check("Menue-Start-Meldung", chat_contains_late("Karte fuer 1 bis 4 Spieler ausgelegt."))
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
