-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung early.
results = {}
check = function(name, cond, detail)
  results[#results+1] = {name = name, ok = cond, detail = detail or ""}
end

-- Spieler anlegen
 urs = make_player("urs", {x=0, y=20, z=0})
players_list = {urs}
players_by_name = {urs = urs}

-- Level 1 starten
 ok, err = agitator.start_level(1)
check("start_level(1) ok", ok == true, tostring(err))
check("vm_written >= 1", vm_written >= 1, "vm_written=" .. vm_written)
check("running", agitator.level.running == true)
check("time_left = 480", math.abs(agitator.level.time_left - 480) < 0.001,
  tostring(agitator.level.time_left))
check("symbols = 0", agitator.level.symbols == 0)
check("Spieler teleportiert", urs.pos.y == agitator.level.spawn_pos.y,
  ("pos=%d,%d,%d"):format(urs.pos.x, urs.pos.y, urs.pos.z))
check("Dose im Inventar", urs:get_inventory():contains_item("main", "agitator_tag:spray_can"))

-- Spielerzahl-Hinweis: Karte 1 ist fuer 1-4 Spieler notiert, hier ist
-- 1 Spieler anwesend -> Info-Zeile, aber keine Warnung.
chat_contains = function(part)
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
 cops, passants = 0, 0
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "agitator_tag:police" then cops = cops + 1 end
  if e.name == "agitator_npcs:passant" then passants = passants + 1 end
end
check("Cops gespawnt", cops == agitator_mapgen.LEVELS[1].cops, "cops=" .. cops
  .. " erwartet=" .. agitator_mapgen.LEVELS[1].cops)
check("Passanten gespawnt", passants == agitator_mapgen.LEVELS[1].civilians,
  "passants=" .. passants .. " erwartet=" .. agitator_mapgen.LEVELS[1].civilians)

-- Patrouille huepft nicht: stepheight hoch genug fuer Bordsteine, damit
-- Stufen gegangen statt gesprungen werden (wie bei den Passanten).
 police_def = registered_entities["agitator_tag:police"]
 pstep = police_def and police_def.initial_properties
  and police_def.initial_properties.stepheight or 0
check("Polizist steigt Stufen (stepheight >= 1)", pstep >= 1, "stepheight=" .. tostring(pstep))

-- Laternenmast: begehbar fuer Spieler (kollidiert), aber schmale
-- Pfosten-Optik mit breiterer, expliziter Kollisionsbox (Tunneling
-- beim Sprint verhindern); Entities umgehen ihn ueber Sonden bzw.
-- Stuck-Erkennung.
 lantern_def = registered_nodes["agitator_nodes:lantern_post"]
check("Laterne: Mast begehbar (Spieler kollidieren)",
  lantern_def and lantern_def.walkable == true,
  tostring(lantern_def and lantern_def.walkable))
 lcb = lantern_def and lantern_def.collision_box
  and lantern_def.collision_box.fixed and lantern_def.collision_box.fixed[1]
check("Laterne: explizite Kollisionsbox ~0.6 breit",
  lcb and (lcb[4] - lcb[1]) >= 0.5 and (lcb[6] - lcb[3]) >= 0.5,
  lcb and string.format("%.2f x %.2f", lcb[4] - lcb[1], lcb[6] - lcb[3]) or "fehlt")
 lnb = lantern_def and lantern_def.node_box
  and lantern_def.node_box.fixed and lantern_def.node_box.fixed[1]
check("Laterne: schmale Pfosten-Optik",
  lnb and (lnb[4] - lnb[1]) < 0.4 and (lnb[6] - lnb[3]) < 0.4,
  lnb and string.format("%.2f x %.2f", lnb[4] - lnb[1], lnb[6] - lnb[3]) or "fehlt")

-- Passant bekommt Schwerkraft (sonst schwebt er auf Spawnhoehe).
 pass_o = minetest.add_entity({x=2000, y=1, z=0}, "agitator_npcs:passant",
  "2000,1,0")
 pass_acc = pass_o and pass_o.acc
check("Passant: Schwerkraft gesetzt", pass_acc and pass_acc.y < 0,
  tostring(pass_acc and pass_acc.y))

-- Festhaengen (Stub-Objekt bewegt sich nicht): nach ~1.5 s wird der
-- Wegpunkt uebersprungen, statt ewig zu zappeln.
 stuck_o = minetest.add_entity({x=1000, y=1, z=1000}, "agitator_tag:police")
 stuck_ent = stuck_o and stuck_o:get_luaentity()
 stuck_skipped = false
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
 p_stuck = minetest.add_entity({x=2000, y=1, z=0}, "agitator_npcs:passant",
  "2000,1,0")
 p_ent = p_stuck and p_stuck:get_luaentity()
 passant_def = registered_entities["agitator_npcs:passant"]
 p_retargeted = false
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
 spawn_ok = true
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
 sp = agitator_mapgen.cop_spawns(1)[1]
 low_o = minetest.add_entity({x=sp.x, y=0.5, z=sp.z}, "agitator_npcs:passant",
  ("%d,%d,%d"):format(sp.x, sp.y, sp.z))
 low_ent = low_o and low_o:get_luaentity()
 low_moves = false
if low_ent then
  low_ent.target = vector.new(sp.x + 20, 0.5, sp.z)
  for i = 1, 5 do passant_def.on_step(low_ent, 0.2) end
  local v = low_o:get_velocity()
  low_moves = math.abs(v.x) > 0.1 or math.abs(v.z) > 0.1
end
check("Passant: Fuss-Sonde bei Ruhehoehe y=0.5", low_moves)

-- Issue #112: SPACING-Invariante fuer alle Level: origin(i) + w(i) <= origin(i+1),
-- dazu Lobby (origin -SPACING) vor Level 1.
spacing_ok = true
for i = 1, #agitator_mapgen.LEVELS - 1 do
  local o1 = agitator_mapgen.level_origin(i)
  local o2 = agitator_mapgen.level_origin(i + 1)
  if o1.x + agitator_mapgen.LEVELS[i].map.w > o2.x then spacing_ok = false end
end
check("SPACING: origin(i)+w(i) <= origin(i+1) fuer alle Level (Issue #112)",
  spacing_ok)
lobby_spacing_ok = agitator_mapgen.LOBBY_ORIGIN.x + 2 * agitator_mapgen.LOBBY_HALF + 1
  <= agitator_mapgen.level_origin(1).x
check("SPACING: Lobby endet vor Level 1 (Issue #112)", lobby_spacing_ok)

-- Levelgeometrie: Perimeter-Mauer vorhanden (Ecke des Levels)
 origin = agitator_mapgen.level_origin(1)
 s = agitator_mapgen.level_size(1)
 perimeter_cid = 0
for cid, name in pairs(cid_name) do
  if name == "agitator_nodes:perimeter_brick" then perimeter_cid = cid end
end
 wall_found = false
for x = 0, s do
  if node_at(origin.x + x, 3, origin.z) == perimeter_cid then wall_found = true break end
end
check("Perimeter-Mauer vorhanden", wall_found)

-- Patrouillen-Route: folgt den Strassen (nur Asphalt-Zellen, Segmente
-- achsenparallel, geschlossen genug fuer den zyklischen Ablauf)
 asphalt_cid = 0
for cid, name in pairs(cid_name) do
  if name == "agitator_nodes:asphalt" then asphalt_cid = cid end
end
 route = agitator_mapgen.patrol_route(1,
  agitator_mapgen.cop_spawns(1)[1], 7)
check("Patrouillenroute vorhanden", route ~= nil and #route >= 4,
  route and tostring(#route) or "nil")
 route_on_street, route_axis = true, true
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
count_nodes = function(vm)
  local counts = {}
  for cid, name in pairs(cid_name) do counts[name] = 0 end
  for _, c in ipairs(vm.data) do
    local n = cid_name[c]
    if n and counts[n] then counts[n] = counts[n] + 1 end
  end
  return counts
end
count_in = function(counts, name) return counts[name] or 0 end
 ind_counts = count_nodes(vm_last)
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

 vm_industry = vm_last
agitator_mapgen.build_level(2, function() end)
 node_counts = count_nodes(vm_last)
count_of = function(n) return node_counts[n] or 0 end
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
 inside = vector.new(origin.x + 20, 1, origin.z + 20)
 before = agitator.level.symbols
 ok1 = TagAgitator.graffiti.place_graffiti(inside, {x=0,y=0,z=1}, "urs")
check("place_graffiti innen ok", ok1 == true)
check("Symbol gezaehlt", agitator.level.symbols == before + 1,
  "symbols=" .. agitator.level.symbols)

-- ausserhalb Level: nicht gezaehlt
 outside = vector.new(origin.x - 500, 1, origin.z)
 ok2 = TagAgitator.graffiti.place_graffiti(outside, {x=0,y=0,z=1}, "urs")
check("place_graffiti ausserhalb ok", ok2 == true)
check("ausserhalb nicht gezaehlt", agitator.level.symbols == before + 1,
  "symbols=" .. agitator.level.symbols)

-- Passant wird gluecklich in Graffiti-Naehe
 passant = nil
for _, o in ipairs(objects_list) do
  local e = o:get_luaentity()
  if e.name == "agitator_npcs:passant" then passant = e break end
end
 happy_before = passant.happy
-- Passant neben das Graffiti teleportieren
passant.object:set_pos(inside)
registered_entities["agitator_npcs:passant"].on_step(passant, 2.0)
check("Passant gluecklich nahe Graffiti", passant.happy == true)
 tex = passant.object.props and passant.object.props.textures
check("Textur gewechselt", tex and tostring(tex[1]):find("^agitator_person_happy_") ~= nil,
  tostring(tex and tex[1]))

-- Timer-Globalstep: Zeit laeuft ab
 tl = agitator.level.time_left
for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
check("Timer zaehlt runter", agitator.level.time_left == tl - 0.5)

-- Sieg: genug Symbole
agitator.level.symbols = agitator_mapgen.LEVELS[1].required_symbols
 win_sounds_before = #played_sounds
for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
check("win_level ausgeloest", agitator.level.running == false)
check("Auto-Next geplant", #pending > 0)

-- Sieg-Jingle: win_level spielt einen Theme-Song (win_theme*)
 jingle = nil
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
