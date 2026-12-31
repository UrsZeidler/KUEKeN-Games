-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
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
