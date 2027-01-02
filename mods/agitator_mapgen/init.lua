-- Prozedurale Level aus Textkarten: levels/level<N>.txt beschreibt die
-- Sicht von oben (1 Zeichen = 1 Node). Neue Level sind damit nur eine
-- neue Datei im levels/-Ordner. Alles wird beim Levelstart per
-- VoxelManip gesetzt (singlenode-Welt).
--
-- Legende (Draufsicht):
--   #  Perimeter-Mauer (unueberwindbar, 6 hoch)
--   .  Buergersteig / begehbarer Boden
--   ,  Platz (Kopfsteinpflaster)
--   X  Pflaster-Rand (Kante eines Platzes)
--   -  Strasse (Asphalt; Bordsteine setzt der Generator automatisch)
--   G  Gras
--   h  Grosser Schotterhuegel: gestufter Sichtschutz, maximal 6 Nodes hoch
--   k  Kleiner Schotterhuegel: gestufter Sichtschutz, maximal 4 Nodes hoch
--   H  Haus: zusammenhaengende Region wird zu einem Gebaeude (Mauern
--      mit Sockel, Fensterraster, Gesims, Mansard-Dachrand, Hof innen)
--   K/I Regierungs-Kubus (24 hoch) und Betonsaeule (16 hoch, Kappe 17)
--   W/B Brunnenwasser und Steinrand; Z mit Skin-Hoehe umzaeunt
--   A Zweigeteiltes Regierungs-Warnschild, zwei Nodes breit und hoch
--   F  Fabrikhalle: mit gueltigem S-Tor hohl und 3x4x2-Oeffnung,
--      beidseitigem Rahmen ab Boden (4 hoch), sonst massiv
--   1..9,a..c,Q,q  Stadionstufen 1..12; Q/q mit Gitter auf y=13..14
--   U/n  Begehbarer Stadion-Tunnelweg/Passant (5 Nodes Luft, Decke y=6)
--   d,e,f,g,i,j,q  Tunnel unter den aeusseren Stadionstufen 7..12
--   Z  Durchgehender Stadionzaun (12 Nodes hoch, voll kollisionsaktiv)
--   R  Runder Schornstein: Radius 3, Band auf Node 17, Kranz auf Node 18
--   S  Spruehwand (4 Nodes hoch); an F-Toren zusaetzlich Rahmen
--   T  Baum
--   L/l  Laterne; l wandnah ohne Mast, mit Tunneldecke auf y=6
--   C  Polizist-Spawn / N/n  Passanten-Spawn; P  Spieler-Spawn --
--   (Boden aller Spawn-Zeichen wird aus den Nachbarzellen uebernommen, #170)
--   (Werbetafeln haengt der Generator zufaellig an Hauswaende - kein
--   Karten-Zeichen noetig)
-- Metadaten (optional, eine Angabe je Zeile):
--   ! zeit: 300        Zeitlimit in Sekunden
--   ! symbole: 4       noetige Graffiti-Symbole
--   ! cops: 2          Anzahl Polizisten
--   ! passanten: 5     Anzahl Passanten
--   ! abstand: 20      Mindestabstand gezaehlter Symbole in Nodes (0 = aus)
--   ! spieler_min: 1   Karte fuer mindestens so viele Spieler ausgelegt
--   ! spieler_max: 4   Obergrenze (0 = keine)
--   ! seed: 1        prozeduraler Seed pro Karte (Default Level-Index;
--                    bei einem Shift Original-Seed fuer gleiche Geometrie
--                    und Patrouillenrouten eintragen)
--   ! tageszeit: 0.5   Tageszeit in Engine-Skala 0..1 (0.5 = Mittag;
--                      0/1 = Mitternacht, Default 0.5)
--   ! polizei_tempo: 2.0  Patrouillen-Tempo in Nodes/s (ohne Angabe:
--                      globale Config agitator_tag.police_patrol_speed)
--   ! skin: industrie  Material-Skin (Issue #104): nur die Node-
--                      Auswahl aendert sich, die Zeichen behalten ihre
--                      Funktion. Ohne Angabe gilt "default" (bisheriges
--                      Mapping). Bekannte Skins: default, industrie, altstadt,
--                      plattenbau, stadion, mall, regierung.
--   ! house_doors: closed  Haustuer-Paare geschlossen (Default: open)
--   ! house_floors: 2  Feste Stockwerkszahl a 4 Nodes (Default: 2-4 zufaellig)

agitator_mapgen = {}

local N = "agitator_nodes:"
local MALL_SIGNS = dofile(minetest.get_modpath("agitator_nodes")
	.. "/mall_schilder.lua")
local MALL_DISPLAYS = dofile(minetest.get_modpath("agitator_nodes")
	.. "/mall_auslagen.lua")
local MALL_POSTER_BY_KEY = {}
for _, poster in ipairs(MALL_DISPLAYS.posters) do
	MALL_POSTER_BY_KEY[poster.key] = poster
end

agitator_mapgen.WALL_HEIGHT = 6
agitator_mapgen.BUILD_MAX_Y = 21
agitator_mapgen.GROUND_Y = 0
agitator_mapgen.LEVEL_SPACING = 300

-- Deterministischer Zufall pro Level und Region (LCG, Konstanten wie
-- glibc: a = 1103515245, c = 12345, m = 2^31-1). Das naive
-- `seed * a % m` laeuft mit Doubles ueber 2^53 hinaus und rundet – die
-- Folge waere dann kein echtes LCG mehr (Issue #47). Der hi/lo-Split
-- haelt jedes Zwischenprodukt unter 2^53, damit die Arithmetik exakt
-- bleibt:
--   seed = hi * B + lo  (B = 2^15, hi < 2^16, lo < 2^15)
--   (a*seed + c) mod m = (hi * ((a*B) mod m) + a*lo + c) mod m
-- hi * AB_MOD < 2^47 und a*lo < 2^46 – alles exakt in Doubles.
-- HINWEIS: Die Folge unterscheidet sich von der alten (gerundeten) –
-- Hausfarben/-hoehen, Fenster, Werbetafeln und Baeume sehen nach dem
-- naechsten Levelbau anders aus (in minor-changes.md vermerkt).
local RNG_M = 2147483647
local RNG_A = 1103515245
local RNG_C = 12345
local RNG_B = 32768 -- 2^15
local RNG_AB_MOD = (RNG_A * RNG_B) % RNG_M -- Produkt < 2^46, exakt

local function rng_for(level_index, a, b)
	local seed = (level_index * 1000003 + a * 40503 + b * 65599 + 12345)
		% RNG_M
	return function(n)
		local hi = math.floor(seed / RNG_B)
		local lo = seed - hi * RNG_B
		seed = (hi * RNG_AB_MOD + RNG_A * lo + RNG_C) % RNG_M
		if not n then
			return seed / RNG_M
		end
		return seed % n
	end
end

-- Fuer Tests/Debug sichtbar (Muster wie agitator_mapgen.parse_level_file).
agitator_mapgen.rng_for = rng_for

-- ---------------------------------------------------------------------
-- Karten-Dateien lesen
-- ---------------------------------------------------------------------

local function level_dir()
	return minetest.get_modpath("agitator_mapgen") .. "/levels"
end

-- Liest eine Karten-Datei: Meta-Zeilen ('! schluessel: wert') und Zeilen
-- der Draufsicht. Toleriert "..."-Zeilen mit Kommas (Lua-Tabellen-Optik).
-- Meta-Zeilen gelten nur VOR der ersten Kartenzeile (Kopf der Datei).
-- Leerzeilen vor der ersten Kartenzeile gelten als Trenner zwischen Meta
-- und Karte und werden uebersprungen (so stehen sie in level1/level3).
-- Anomalien INNERHALB der Karte - Leerzeilen und '!'-Zeilen - zaehlen als
-- Kartenzeile (eine leere Zeile liefert ueber grid_char durchgehend '.'),
-- damit die Folgezeilen nicht still um eins rutschen; sie werden mit
-- Dateiposition gemeldet. Eine '!'-Zeile innerhalb der Karte ueberschreibt
-- keinen Meta-Eintrag mehr. Anomalien am Dateiende werden aus den
-- Kartenzeilen entfernt (hinter ihnen kann nichts verrutschen); '!'-Zeilen
-- werden auch dort gemeldet, weil ihr Meta-Wunsch sonst still verlore.
local function parse_level_file(path)
	local fh = io.open(path, "r")
	if not fh then
		return nil
	end
	local meta, rows = {}, {}
	-- rows-Index -> { lineno = n, kind = "leer" | "bang" }
	local row_anomaly = {}
	local map_started = false
	local lineno = 0
	for raw in fh:lines() do
		lineno = lineno + 1
		local line = raw:gsub("\r$", "")
		if line:sub(1, 1) == "!" and not map_started then
			local k, v = line:match("^!%s*([%a_]+)%s*:%s*(.-)%s*$")
			if k and k ~= "" then
				meta[k] = v
			end
		elseif line:sub(1, 1) == "!" then
			-- '!'-Zeile innerhalb der Karte: kein Meta mehr. Als leere
			-- Kartenzeile zaehlen (Ausrichtung und Zeilenbreite bleiben),
			-- melden - still haette sie Folgezeilen verrutschen lassen
			-- und den Meta-Eintrag unbemerkt ueberschrieben.
			rows[#rows + 1] = ""
			row_anomaly[#rows] = { lineno = lineno, kind = "bang" }
		else
			line = line:match('^%s*"(.-)"%s*,?%s*$')
				or line:match("^%s*(.-)%s*$") or ""
			if line ~= "" then
				map_started = true
				rows[#rows + 1] = line
			elseif map_started then
				rows[#rows + 1] = ""
				row_anomaly[#rows] = { lineno = lineno, kind = "leer" }
			end
		end
	end
	fh:close()
	-- Anomalien am Dateiende zaehlen nicht als Kartenzeilen (hinter ihnen
	-- verrutscht nichts). '!'-Zeilen werden trotzdem gemeldet, Leerzeilen
	-- nicht.
	local trailing_bangs = {}
	while #rows > 0 and rows[#rows] == "" do
		local a = row_anomaly[#rows]
		if a and a.kind == "bang" then
			trailing_bangs[#trailing_bangs + 1] = a.lineno
		end
		row_anomaly[#rows] = nil
		rows[#rows] = nil
	end
	for i = 1, #rows do
		local a = row_anomaly[i]
		if a and a.kind == "bang" then
			minetest.log("warning", ("[agitator_mapgen] %s:%d: " ..
				"'!'-Zeile innerhalb der Karte - als '.'-Zeile gezaehlt, " ..
				"Meta-Eintrag nicht uebernommen"):format(path, a.lineno))
		elseif a then
			minetest.log("warning", ("[agitator_mapgen] %s:%d: " ..
				"Leerzeile in der Karte - als '.'-Zeile gezaehlt, damit " ..
				"die Folgezeilen ausgerichtet bleiben"):format(path, a.lineno))
		end
	end
	for _, ln in ipairs(trailing_bangs) do
		minetest.log("warning", ("[agitator_mapgen] %s:%d: " ..
			"'!'-Zeile am Dateiende - als Meta verworfen"):format(path, ln))
	end
	if #rows == 0 then
		return nil
	end
	local w = 0
	for _, row in ipairs(rows) do
		if #row > w then
			w = #row
		end
	end
	return { meta = meta, rows = rows, w = w, h = #rows }
end

-- Fuer Tests/Debug sichtbar (Muster wie TagAgitator.config.parse_pos).
agitator_mapgen.parse_level_file = parse_level_file

-- Issue #104: Level-Skins. Die Karten-Zeichen behalten ihre FUNKTION
-- ("." = offene Flaeche, "-" = Strasse, "H" = Gebaeude ...), nur die
-- MATERIAL-AUSWAHL (Nodes) kommt aus einer Palette pro Skin. Der
-- Default-Skin entspricht exakt dem bisherigen Mapping, Bestandslevel
-- ohne "! skin:"-Angabe veraendern sich nicht. Strassen-/Bordstein-/
-- Spawn-/Poster-Logik bleibt zeichen-basiert und unangetastet.
-- Bewusst NICHT Teil des Skins: freie Material-Zuordnung pro Kartenzeichen
-- und funktionale Neu-Zeichen.
-- Skin-Paletten: ground['P'/'C'/'N'/'n'] ist nur noch Nachbar-Beitrag fuer
-- Spawn-Zellen (Issue #170), die eigene Zelle bekommt den Nachbar-Boden.
local SKINS = {
	default = {
		ground_default = "sidewalk",
		ground = {
			["-"] = "asphalt", ["C"] = "asphalt", ["N"] = "asphalt",
			[","] = "cobble", ["X"] = "cobble_trim",
			["h"] = "cobble", ["k"] = "cobble",
			["G"] = "grass", ["T"] = "grass",
			["H"] = "courtyard", ["F"] = "courtyard", ["R"] = "courtyard",
			["#"] = "base",
		},
		walls = { "wall_cream", "wall_ochre", "wall_terra", "wall_slate",
			"facade", "facade2" },
		sockel = "rusticated",
		cornice = "cornice",
		spray_base = "rusticated",
		spray_wall = "facade",
		roof = "roof",
		perimeter = "perimeter",
		chimney = "rusticated",
		chimney_cap = "asphalt",
	},
	-- Erste Skin fuers Industriebrachen-Level (#103): Betonplatten,
	-- Schotterhoefe, Klinker-Fabrikfassaden, Hallentore als Spruehflaeche,
	-- Sheddach. Texturen: tools/gen_industrie_texturen.py.
	industrie = {
		ground_default = "concrete",
		ground = {
			["-"] = "asphalt", ["C"] = "asphalt", ["N"] = "asphalt",
			[","] = "gravel", ["X"] = "gravel",
			["h"] = "gravel", ["k"] = "gravel",
			["G"] = "grass", ["T"] = "grass",
			["H"] = "concrete", ["F"] = "concrete", ["R"] = "concrete",
			["#"] = "base",
		},
		walls = { "factory_wall" },
		sockel = "factory_wall",
		cornice = "factory_wall",
		spray_base = "factory_wall",
		spray_wall = "gate_metal",
		roof = "roof_shed",
		perimeter = "perimeter_brick",
		chimney = "factory_wall",
		chimney_cap = "asphalt",
	},
	altstadt = {
		ground_default = "sidewalk",
		ground = {
			["-"] = "asphalt", ["C"] = "asphalt", ["N"] = "asphalt",
			[","] = "cobble", ["X"] = "cobble_trim",
			["h"] = "cobble", ["k"] = "cobble",
			["G"] = "grass", ["T"] = "grass",
			["H"] = "courtyard", ["F"] = "courtyard", ["R"] = "courtyard",
			["#"] = "base",
		},
		walls = { "fachwerk" },
		sockel = "rusticated",
		cornice = "cornice",
		spray_base = "rusticated",
		spray_wall = "fachwerk",
		roof = "roof",
		perimeter = "perimeter",
		chimney = "rusticated",
		chimney_cap = "asphalt",
		windows = { "window_altstadt", "window_altstadt_curtain",
			"window_altstadt_dark" },
		window_lit = "window_altstadt_lit",
	},
	stadion = {
		ground_default = "concrete",
		ground = {
			["-"] = "concrete", ["C"] = "concrete", ["N"] = "concrete",
			[","] = "concrete", ["X"] = "concrete",
			["G"] = "grass", ["T"] = "grass", ["#"] = "concrete",
		},
		walls = { "plattenbau" },
		sockel = "plattenbau",
		cornice = "concrete",
		spray_base = "plattenbau",
		spray_wall = "concrete",
		roof = "concrete",
		perimeter = "perimeter",
		chimney = "plattenbau",
		chimney_cap = "concrete",
		rank_body = "plattenbau",
		rank_top = "concrete",
		fence = "fence",
	},
	mall = {
		ground_default = "mall_floor",
		ground = {
			["-"] = "mall_floor", ["C"] = "mall_floor", ["N"] = "mall_floor",
			[","] = "mall_floor", ["X"] = "mall_floor", ["#"] = "mall_floor",
			["A"] = "mall_water", ["E"] = "mall_water",
			["u"] = "mall_bridge", ["G"] = "mall_bridge",
		},
		walls = { "mall_wall" },
		sockel = "mall_wall",
		cornice = "mall_wall",
		spray_base = "mall_wall",
		spray_wall = "mall_wall",
		roof = "mall_ceiling",
		perimeter = "perimeter",
		chimney = "mall_wall",
		chimney_cap = "mall_wall",
		fence = "fence",
	},
	regierung = {
		ground_default = "sidewalk",
		ground = {
			["-"] = "asphalt", ["C"] = "asphalt", ["N"] = "asphalt",
			["P"] = "asphalt", [","] = "cobble", ["X"] = "cobble_trim",
			["G"] = "government_lawn", ["T"] = "government_lawn",
			["H"] = "concrete", ["K"] = "concrete", ["I"] = "concrete", ["S"] = "concrete",
			["W"] = "government_water", ["B"] = "government_stone",
			["Z"] = "government_stone", ["A"] = "sidewalk", ["#"] = "base",
		},
		walls = { "government_wall" },
		windows = { "government_window" },
		window_lit = "government_window_lit",
		sockel = "government_stone",
		cornice = "government_stone",
		spray_base = "government_stone",
		spray_wall = "government_wall",
		roof = "government_roof",
		perimeter = "perimeter",
		chimney = "government_stone",
		chimney_cap = "government_stone",
		fence = "fence",
		fence_height = 2,
	},
	plattenbau = {
		ground_default = "concrete",
		ground = {
			["-"] = "asphalt", ["C"] = "asphalt", ["N"] = "asphalt",
			[","] = "concrete", ["X"] = "cobble_trim",
			["h"] = "concrete", ["k"] = "concrete",
			["G"] = "grass", ["T"] = "grass",
			["H"] = "concrete", ["F"] = "concrete", ["R"] = "concrete",
			["#"] = "base",
		},
		walls = { "plattenbau" },
		keep_doors_clear = true,
		sockel = "rusticated",
		cornice = "cornice",
		spray_base = "rusticated",
		spray_wall = "plattenbau",
		roof = "roof",
		perimeter = "perimeter",
		chimney = "rusticated",
		chimney_cap = "asphalt",
	},
}

-- Name aufloesen: nil/leer -> "default", unbekannt -> Warnung + "default".
-- Exportiert fuer Tests (Muster wie parse_level_file/rng_for).
function agitator_mapgen.resolve_skin(name)
	if name == nil or name == "" then
		return "default"
	end
	if SKINS[name] then
		return name
	end
	minetest.log("warning", ("[agitator_mapgen] Unbekannter Skin '%s', " ..
		"Default wird verwendet"):format(tostring(name)))
	return "default"
end

-- Palette zum Skin-Namen (wird an resolve_skin durchgereicht, damit
-- auch rohe Meta-Angaben und bereits aufgeloeste Namen funktionieren).
function agitator_mapgen.skin_palette(name)
	return SKINS[agitator_mapgen.resolve_skin(name)]
end

-- Level 1..n aus levels/level<N>.txt; Ende, wenn eine Datei fehlt.
-- Ein neues Level anfuegen = neue Datei levels/level<N>.txt.
local function load_levels()
	local levels = {}
	for i = 1, 64 do
		local parsed = parse_level_file(level_dir() .. "/level" .. i .. ".txt")
		if not parsed then
			break
		end
		local num = function(k, d)
			return tonumber(parsed.meta[k]) or d
		end
		levels[#levels + 1] = {
			time_limit = num("zeit", 300),
			required_symbols = num("symbole", 4),
			cops = num("cops", 2),
			civilians = num("passanten", 5),
			-- Mindestabstand zwischen GEZAEHLTEN Symbolen in Nodes
			-- (0 = kein Abstand). Betrifft nur die Zaehlung.
			symbol_abstand = num("abstand", 0),
			-- Fuer wie viele Spieler die Karte ausgelegt ist
			-- (! spieler_min / ! spieler_max, 0 = keine Obergrenze).
			players_min = num("spieler_min", 1),
			players_max = num("spieler_max", 0),
			-- Tageszeit des Levels (Engine-Skala 0..1, 0.5 = Mittag;
			-- 0/1 = Mitternacht). agitator_core setzt sie beim
			-- Levelstart per set_timeofday; Default Mittag.
			tageszeit = math.max(0, math.min(1, num("tageszeit", 0.5))),
			-- Patrouillen-Tempo der Polizei in Nodes/s (Issue #91).
			-- Fehlt die Angabe (nil), gilt am Cop die globale Config
			-- agitator_tag.police_patrol_speed, dann Default 2.0.
			police_speed = num("polizei_tempo", nil),
			seed = num("seed", i),
			house_doors = parsed.meta["house_doors"] or "open",
			house_floors = num("house_floors", nil),
			-- Material-Skin des Levels (Issue #104): "! skin: <name>".
			-- Nur Material, keine Funktion; ohne Angabe/unbekannt
			-- gilt "default" (bisheriges Mapping).
			skin = agitator_mapgen.resolve_skin(parsed.meta["skin"]),
			map = parsed,
		}
	end
	return levels
end

agitator_mapgen.LEVELS = load_levels()

for index = 2, #agitator_mapgen.LEVELS do
	local previous = agitator_mapgen.LEVELS[index - 1]
	local previous_end = (index - 2) * agitator_mapgen.LEVEL_SPACING + previous.map.w
	local current_origin = (index - 1) * agitator_mapgen.LEVEL_SPACING
	assert(previous_end <= current_origin, ("[agitator_mapgen] Level %d und %d ueberlappen"):format(
		index - 1, index))
end

-- Mapgen-Aliase: singlenode setzt sie nicht selbst, die Engine prueft
-- sie aber beim Weltstart und loggt sonst "Mapgen alias ... is invalid".
-- singlenode generiert ohnehin nur Luft - alle Aliase auf air.
minetest.register_alias("mapgen_stone", "air")
minetest.register_alias("mapgen_water_source", "air")
minetest.register_alias("mapgen_river_water_source", "air")
minetest.register_alias("mapgen_desert_stone", "air")
minetest.register_alias("mapgen_desert_sand", "air")
minetest.register_alias("mapgen_sand", "air")
minetest.register_alias("mapgen_gravel", "air")

function agitator_mapgen.level_origin(level_index)
	local i = level_index - 1
	return vector.new(i * agitator_mapgen.LEVEL_SPACING, 0, 0)
end

-- Textur der Draufsicht fuer die HUD-UEbersichtskarte (von
-- tools/gen_minimap.py aus derselben Textkarte erzeugt); nil, wenn die
-- Datei fehlt.
function agitator_mapgen.minimap_texture(level_index)
	local path = minetest.get_modpath("agitator_mapgen")
		.. "/textures/agitator_mapgen_minimap_level" .. level_index .. ".png"
	local fh = io.open(path, "rb")
	if not fh then
		return nil
	end
	fh:close()
	return "agitator_mapgen_minimap_level" .. level_index .. ".png"
end

-- Groesse des Levels in Nodes (Breite, Tiefe aus der Karten-Datei).
function agitator_mapgen.level_size(level_index)
	local cfg = agitator_mapgen.LEVELS[level_index]
	if not cfg then
		return 0, 0
	end
	return cfg.map.w, cfg.map.h
end

-- Mindestabstand zwischen gezaehlten Symbolen (Meta "! abstand").
function agitator_mapgen.symbol_abstand(level_index)
	local cfg = agitator_mapgen.LEVELS[level_index]
	return (cfg and cfg.symbol_abstand) or 0
end

local function grid_char(map, x, z)
	local row = map.rows[z + 1]
	if not row then
		return "."
	end
	local c = row:sub(x + 1, x + 1)
	if c == "" or c == " " then
		return "."
	end
	return c
end

-- Spawn-Zeichen: Spieler P, Polizist C, Passant N/n (Issue #170)
local function is_spawn_char(c)
	return c == "P" or c == "C" or c == "N" or c == "n"
end

-- Boden fuer Spawn-Zeichen aus den Nachbarzellen ableiten (Issue #170):
-- nur explizite ground-Mappings zaehlen (Default nicht), Mehrheits-Treffer
-- gewinnt, bei Gleichstand der erste gefundene; Fallback ist ground_default.
-- Hinweis: pal.ground['P'/'C'/'N'/'n'] gilt NICHT fuer die eigene Spawn-Zelle
-- (die nimmt den Nachbar-Boden), wirkt aber als Nachbar-Beitrag; die Eintraege
-- in den Paletten duerfen deshalb nicht entfernt werden.
local function neighbor_ground(map, x, z, w, h, pal, cid)
	local counts = {}
	local order = {}
	for dz = -1, 1 do
		for dx = -1, 1 do
			if dx ~= 0 or dz ~= 0 then
				local nx, nz = x + dx, z + dz
				if nx >= 0 and nx < w and nz >= 0 and nz < h then
					local g = pal.ground[grid_char(map, nx, nz)]
					if g then
						counts[g] = (counts[g] or 0) + 1
						if counts[g] == 1 then
							order[#order + 1] = g
						end
					end
				end
			end
		end
	end
	local best, best_n = nil, 0
	for _, g in ipairs(order) do
		if counts[g] > best_n then
			best, best_n = g, counts[g]
		end
	end
	return cid[best or pal.ground_default]
end

function agitator_mapgen.is_exterior_wall(level_index, pos)
	local cfg = agitator_mapgen.LEVELS[level_index]
	if not cfg then
		return false
	end
	local origin = agitator_mapgen.level_origin(level_index)
	return grid_char(cfg.map, pos.x - origin.x, pos.z - origin.z) == "#"
end

local function is_road_char(c)
	return c == "-" or c == "," or c == "X" or c == "C" or c == "N"
end

-- ---------------------------------------------------------------------
-- Levelbau
-- ---------------------------------------------------------------------

function agitator_mapgen.build_level(level_index, on_done, guard)
	local cfg = agitator_mapgen.LEVELS[level_index]
	if not cfg then
		return nil
	end
	local map = cfg.map
	local w, h = map.w, map.h
	local origin = agitator_mapgen.level_origin(level_index)
	local ground_y = agitator_mapgen.GROUND_Y
	local wall_h = agitator_mapgen.WALL_HEIGHT

	local build_max_y = cfg.skin == "regierung" and 32 or agitator_mapgen.BUILD_MAX_Y
	local min = vector.offset(origin, -1, -1, -1)
	local max = vector.offset(origin, w + 1, build_max_y, h + 1)

	-- Achtung: emerge_area ruft den Callback EINMAL PRO 16x16x16-Map-Block
	-- auf (Parameter: blockpos, action, calls_remaining). Nur beim letzten
	-- Aufruf (calls_remaining == 0) bauen, sonst laeuft der Levelbau pro
	-- Block erneut (mehrere Level, mehrfache NPCs).
	minetest.emerge_area(min, max, function(_, _, calls_remaining)
		if calls_remaining and calls_remaining > 0 then
			return
		end
		-- Ueberholter Bau (Issue #40): Hat seit dem Aufruf ein neuerer
		-- start_level begonnen, wird dieses Ergebnis komplett
		-- verworfen - weder Voxel geschrieben noch on_done aufgerufen
		-- (sonst spawnten Entities doppelt und Spieler wuerden doppelt
		-- teleportiert). Der Guard kommt als Funktion von der
		-- aufrufenden Seite, damit die Dependency-Richtung
		-- (mapgen <- core) erhalten bleibt.
		if guard and not guard() then
			return
		end
		local vm = minetest.get_voxel_manip(min, max)
		local emin, emax = vm:get_emerged_area()
		local data = vm:get_data()

		local cid = {}
		for key, name in pairs({
			air = "air",
			base = N .. "base",
			asphalt = N .. "asphalt",
			sidewalk = N .. "sidewalk",
			facade = N .. "facade",
			facade2 = N .. "facade2",
			fachwerk = N .. "fachwerk",
			plattenbau = N .. "plattenbau",
			door_lower = N .. "door_lower",
			door_upper = N .. "door_upper",
			courtyard = N .. "courtyard",
			perimeter = N .. "perimeter",
			curbs = N .. "curb",
			cobble = N .. "cobble",
			cobble_trim = N .. "cobble_trim",
			window = N .. "window",
			window_lit = N .. "window_lit",
			window_altstadt = N .. "window_altstadt",
			window_altstadt_curtain = N .. "window_altstadt_curtain",
			window_altstadt_dark = N .. "window_altstadt_dark",
			window_altstadt_lit = N .. "window_altstadt_lit",
			cornice = N .. "cornice",
			wall_cream = N .. "wall_cream",
			wall_ochre = N .. "wall_ochre",
			wall_terra = N .. "wall_terra",
			wall_slate = N .. "wall_slate",
			rusticated = N .. "rusticated",
			roof = N .. "roof",
			-- Industrie-Skin (Issue #104)
			concrete = N .. "concrete",
			gravel = N .. "gravel",
			fence = N .. "fence",
			mall_floor = N .. "mall_floor",
			mall_bridge = N .. "mall_bridge",
			mall_water = N .. "mall_water",
			mall_wall = N .. "mall_wall",
			mall_ceiling = N .. "mall_ceiling",
			mall_glass = N .. "mall_glass",
			mall_glass_lit = N .. "mall_glass_lit",
			mall_bench = N .. "mall_bench",
			mall_product = N .. "mall_product",
			mall_light = N .. "mall_light",
			mall_light_flicker = N .. "mall_light_flicker",
			factory_wall = N .. "factory_wall",
			gate_metal = N .. "gate_metal",
			roof_shed = N .. "roof_shed",
			perimeter_brick = N .. "perimeter_brick",
			grass = N .. "grass",
			government_wall = N .. "government_wall",
			government_window = N .. "government_window",
			government_window_lit = N .. "government_window_lit",
			government_stone = N .. "government_stone",
			government_column = N .. "government_column",
			government_roof = N .. "government_roof",
			government_door_lower = N .. "government_door_lower",
			government_door_upper = N .. "government_door_upper",
			government_lawn = N .. "government_lawn",
			government_glass = N .. "government_glass",
			government_flag_blue_0 = N .. "government_flag_blue_0",
			government_flag_blue_1 = N .. "government_flag_blue_1",
			government_flag_blue_2 = N .. "government_flag_blue_2",
			government_flag_blue_3 = N .. "government_flag_blue_3",
			government_flag_blue_4 = N .. "government_flag_blue_4",
			government_flag_blue_5 = N .. "government_flag_blue_5",
			government_flag_blue_6 = N .. "government_flag_blue_6",
			government_flag_blue_7 = N .. "government_flag_blue_7",
			government_flag_black_0 = N .. "government_flag_black_0",
			government_flag_black_1 = N .. "government_flag_black_1",
			government_flag_black_2 = N .. "government_flag_black_2",
			government_flag_black_3 = N .. "government_flag_black_3",
			government_flag_black_4 = N .. "government_flag_black_4",
			government_flag_black_5 = N .. "government_flag_black_5",
			government_flag_black_6 = N .. "government_flag_black_6",
			government_flag_black_7 = N .. "government_flag_black_7",
			government_water = N .. "government_water",
			government_warning_0 = N .. "government_warning_0",
			government_warning_1 = N .. "government_warning_1",
			government_warning_2 = N .. "government_warning_2",
			government_warning_3 = N .. "government_warning_3",
			trunk = N .. "tree_trunk",
			leaves = N .. "tree_leaves",
			lantern_post = N .. "lantern_post",
			lantern_on = N .. "lantern_on",
			billboard_zn1 = N .. "billboard_wall_zn_regierung",
			billboard_zn2 = N .. "billboard_wall_zn_melden",
			billboard_zn3 = N .. "billboard_wall_zn_spray",
			billboard_zp1 = N .. "billboard_wall_zp_regierung",
			billboard_zp2 = N .. "billboard_wall_zp_melden",
			billboard_zp3 = N .. "billboard_wall_zp_spray",
			billboard_xn1 = N .. "billboard_wall_xn_regierung",
			billboard_xn2 = N .. "billboard_wall_xn_melden",
			billboard_xn3 = N .. "billboard_wall_xn_spray",
			billboard_xp1 = N .. "billboard_wall_xp_regierung",
			billboard_xp2 = N .. "billboard_wall_xp_melden",
			billboard_xp3 = N .. "billboard_wall_xp_spray",
		}) do
			cid[key] = minetest.get_content_id(name)
		end
		if cfg.skin == "mall" then
			for _, product in ipairs(MALL_DISPLAYS.products) do
				cid[product.key] = minetest.get_content_id(product.name)
			end
			for _, poster in ipairs(MALL_DISPLAYS.posters) do
				for _, side in ipairs({ "xp", "xn", "zp", "zn" }) do
					cid[poster.key .. "_" .. side] = minetest.get_content_id(
						poster.name .. "_" .. side)
				end
			end
		end

		-- Skin-Palette des Levels (Issue #104): Material-Auswahl fuer
		-- Boden, Waende, Spruehflaechen und Dach. cfg.skin ist bei
		-- Bestandsleveln/"Fake"-Leveln ohne Angabe nil -> Default.
		local pal = agitator_mapgen.skin_palette(cfg.skin)
		local wall_ids = {}
		for _, wname in ipairs(pal.walls) do
			wall_ids[#wall_ids + 1] = cid[wname]
		end
		local window_ids = {}
		for _, wname in ipairs(pal.windows or {}) do
			window_ids[#window_ids + 1] = cid[wname]
		end

		-- Review PR #95 P2 (Folge aus Issue #90): Vor dem Bau das ganze
		-- Bau-Volumen auf Luft ziehen. Ohne diesen Clear bleiben bei
		-- einem Rebuild auf persistenter Map alte Nodes stehen — etwa
		-- die frueheren Werbetafel-Paneele in den Strassenzellen, die
		-- mit der neuen Full-Cube-Definition als schwebende solide
		-- Bloecke haengen blieben (Issue-#90-Geometrie bliebe auf
		-- Bestandswelten erhalten). Gecleared wird genau min..max,
		-- nicht die 16-er-alignte Emerge-Area, damit Nachbarlevel
		-- unangetastet bleiben. min..max liegt per Engine-Vertrag
		-- vollstaendig in emin..emax.
		local VW = emax.x - emin.x + 1
		local VH = emax.y - emin.y + 1
		for z = min.z, max.z do
			for y = min.y, max.y do
				local row = (z - emin.z) * VH * VW
					+ (y - emin.y) * VW + 1 - emin.x
				for x = min.x, max.x do
					data[row + x] = cid.air
				end
			end
		end

		-- Wie VoxelArea:index: 1-basiert (+1), sonst landet jeder Node
		-- 1 Node nach links (Karte gegenueber Spawn/Levelgrenzen verschoben).
		local pos_index = function(x, y, z)
			return (z - emin.z) * (emax.y - emin.y + 1) * (emax.x - emin.x + 1)
				+ (y - emin.y) * (emax.x - emin.x + 1)
				+ (x - emin.x) + 1
		end

		local set = function(x, y, z, c)
			if x < emin.x or x > emax.x or y < emin.y or y > emax.y
				or z < emin.z or z > emax.z then
				return
			end
			data[pos_index(x, y, z)] = c
		end

		local lx = function(v) return origin.x + v end
		local lz = function(v) return origin.z + v end

		local rng = rng_for(cfg.seed or level_index, 0, 0)
		local stadium_step_heights = {
			["1"] = 1, ["2"] = 2, ["3"] = 3, ["4"] = 4,
			["5"] = 5, ["6"] = 6, ["7"] = 7, ["8"] = 8,
			["9"] = 9, ["a"] = 10, ["b"] = 11, ["c"] = 12,
			["Q"] = 12,
		}
		local stadium_tunnel_heights = {
			["d"] = 7, ["e"] = 8, ["f"] = 9,
			["g"] = 10, ["i"] = 11, ["j"] = 12, ["q"] = 12,
		}

		local function place_tree(x, z)
			local s = 1 + rng(3) -- 1..3 hoch (r liefert 0..n-1)
			for hh = 1, s do
				set(lx(x), ground_y + hh, lz(z), cid.trunk)
			end
			for dy = 0, 1 do
				local y = ground_y + s + dy
				local rad = (dy == 0) and 1 or 0
				for dx = -rad, rad do
					for dz = -rad, rad do
						if not (dx == 0 and dz == 0 and dy == 0) then
							set(lx(x + dx), y, lz(z + dz), cid.leaves)
						end
					end
				end
			end
		end

		local function place_government_tree(x, z)
			for hh = 1, 10 do
				set(lx(x), ground_y + hh, lz(z), cid.trunk)
			end
			for y = 7, 13 do
				local rad = (y == 7 or y == 13) and 2 or 3
				for dx = -rad, rad do
					for dz = -rad, rad do
						if dx * dx + dz * dz <= rad * rad + 2
							and not (dx == 0 and dz == 0 and y <= 10) then
							set(lx(x + dx), ground_y + y, lz(z + dz), cid.leaves)
						end
					end
				end
			end
		end

		-- Charakter eindeutig indizieren (Rand-sicher, siehe unten).
		local key = function(x, z) return (z + 1) * (w + 2) + (x + 1) end

		local government_door_glass_at = {}
		local government_door_frame_at = {}
		local government_flag_at = {}
		if cfg.skin == "regierung" then
			for x = 123, 127 do
				government_door_glass_at[key(x, 46)] = true
			end
			for x = 130, 134 do
				government_door_glass_at[key(x, 46)] = true
			end
			for _, x in ipairs({ 122, 128, 129, 135 }) do
				government_door_frame_at[key(x, 46)] = true
			end
			for _, flag in ipairs({
				{ name = "blue", x = 120 },
				{ name = "black", x = 136 },
			}) do
				for column = 0, 1 do
					local x = flag.x + 1 - column
					government_flag_at[key(x, 46)] = {
						[7] = flag.name .. "_" .. (column + 6),
						[8] = flag.name .. "_" .. (column + 4),
						[9] = flag.name .. "_" .. (column + 2),
						[10] = flag.name .. "_" .. column,
					}
				end
			end
		end

		local function mall_product_node(x, y, z)
			local index = (x * 7 + z * 11 + y * 3) % 6
			if index == 0 then
				return cid.mall_product
			end
			return cid[MALL_DISPLAYS.products[index].key]
		end

		local mall_poster_at = {}
		if cfg.skin == "mall" then
			for _, sign in ipairs(MALL_SIGNS) do
				if sign.poster then
					local center2 = 2 * sign.z0 + sign.width - 1
					local best_z, best_distance = nil, nil
					for z = sign.front0, sign.front1 do
						local c = grid_char(map, sign.x, z)
						if c == "W" or c == "V" then
							local distance = math.abs(2 * z - center2)
							if not best_distance or distance < best_distance then
								best_z = z
								best_distance = distance
							end
						end
					end
					if best_z then
						local poster = MALL_POSTER_BY_KEY[sign.poster]
						if sign.side == "xp" then
							mall_poster_at[key(sign.x - 1, best_z)] = {
								poster = poster, side = "xp",
							}
						elseif sign.side == "xn" then
							mall_poster_at[key(sign.x + 1, best_z)] = {
								poster = poster, side = "xn",
							}
						end
					end
				end
			end
		end

		-- Grundplatte: Boden je Kartenzeichen
		local spawn = nil
		for z = 0, h - 1 do
			for x = 0, w - 1 do
				set(lx(x), ground_y - 1, lz(z), cid.base)
				local c = grid_char(map, x, z)
				-- Material je Zeichen aus der Skin-Palette (Issue #104); der
				-- Default-Skin entspricht exakt dem bisherigen Mapping
				-- (sidewalk/asphalt/cobble/cobble_trim/grass/courtyard/base).
				-- Spawn-Zeichen (P/C/N/n) nehmen den Boden aus den Nachbarzellen
				-- (Issue #170) statt eines festen Defaults.
				local g
				if is_spawn_char(c) then
					g = neighbor_ground(map, x, z, w, h, pal, cid)
				else
					g = cid[pal.ground[c] or pal.ground_default]
				end
				set(lx(x), ground_y, lz(z), g)
				if cfg.skin == "mall" and (c == "A" or c == "E") then
					set(lx(x), ground_y - 1, lz(z), cid.mall_water)
				end
				if cfg.skin == "regierung" and c == "W" then
					set(lx(x), ground_y - 1, lz(z), cid.government_stone)
				end
				if c == "P" and not spawn then
					spawn = vector.new(lx(x), ground_y + 1, lz(z))
				end
			end
		end

		-- Bordsteine: nicht-Strasse direkt neben Strasse (Karten-Autor
		-- muss sie nicht zeichnen)
		for z = 0, h - 1 do
			for x = 0, w - 1 do
				local sc = grid_char(map, x, z)
				if cfg.skin ~= "mall" and cfg.skin ~= "regierung"
					and (sc == "-" or sc == "C" or sc == "N") then
					for _, n in ipairs({ { x - 1, z }, { x + 1, z },
							{ x, z - 1 }, { x, z + 1 } }) do
						local nx, nz = n[1], n[2]
						if nx >= 0 and nx < w and nz >= 0 and nz < h then
							local nc = grid_char(map, nx, nz)
							if nc ~= "-" and nc ~= "C" and nc ~= "N"
									and nc ~= "#" then
								set(lx(nx), ground_y, lz(nz), cid.curbs)
							end
						end
					end
				end
			end
		end

		for z = 0, h - 1 do
			for x = 0, w - 1 do
				local c = grid_char(map, x, z)
				if c == "h" or c == "k" then
					local max_height = 6
					if c == "k" then
						max_height = 4
					end
					local height = max_height
					for distance = 1, max_height do
						local outside = false
						for dx = -distance, distance do
							local dz = distance - math.abs(dx)
							local plus = grid_char(map, x + dx, z + dz)
							local minus = grid_char(map, x + dx, z - dz)
							if (plus ~= "h" and plus ~= "k")
								or (minus ~= "h" and minus ~= "k") then
								outside = true
							end
						end
						if outside then
							height = distance
							break
						end
					end
					local g = cid[pal.ground[c] or pal.ground_default]
					for y = 1, height do
						set(lx(x), ground_y + y, lz(z), g)
					end
				end
			end
		end

		-- Perimeter-Mauern, Spruehwaende, Baeume, Laternen
		for z = 0, h - 1 do
			for x = 0, w - 1 do
				local c = grid_char(map, x, z)
				if c == "#" then
					for hh = 1, wall_h do
						set(lx(x), ground_y + hh, lz(z), cid[pal.perimeter])
					end
				elseif stadium_step_heights[c] then
					local height = stadium_step_heights[c]
					for hh = 1, height do
						set(lx(x), ground_y + hh, lz(z), cid[pal.rank_body or "gravel"])
					end
					set(lx(x), ground_y + height, lz(z), cid[pal.rank_top or "concrete"])
					if c == "Q" then
						for hh = 13, 14 do
							set(lx(x), ground_y + hh, lz(z), cid[pal.fence or "fence"])
						end
					end
				elseif c == "U" or c == "n" then
					for hh = 1, 5 do
						set(lx(x), ground_y + hh, lz(z), cid.air)
					end
					set(lx(x), ground_y + 6, lz(z), cid[pal.rank_top or "concrete"])
				elseif stadium_tunnel_heights[c] then
					local height = stadium_tunnel_heights[c]
					for hh = 1, 5 do
						set(lx(x), ground_y + hh, lz(z), cid.air)
					end
					set(lx(x), ground_y + 6, lz(z), cid[pal.rank_top or "concrete"])
					for hh = 7, height do
						set(lx(x), ground_y + hh, lz(z), cid[pal.rank_body or "gravel"])
					end
					set(lx(x), ground_y + height, lz(z), cid[pal.rank_top or "concrete"])
					if c == "q" then
						for hh = 13, 14 do
							set(lx(x), ground_y + hh, lz(z), cid[pal.fence or "fence"])
						end
					end
				elseif cfg.skin == "regierung" and c == "K" then
					local shell = grid_char(map, x - 1, z) ~= "K"
						or grid_char(map, x + 1, z) ~= "K"
						or grid_char(map, x, z - 1) ~= "K"
						or grid_char(map, x, z + 1) ~= "K"
					local flag = government_flag_at[key(x, z)]
					for hh = 1, 24 do
						local node = cid.air
						if shell then
							node = cid.government_wall
							if hh == 1 or hh == 24 then
								node = cid.government_stone
							elseif hh % 4 == 0 and (x + z + hh) % 5 ~= 0 then
								node = ((x + z + hh) % 7 == 0)
									and cid.government_window_lit or cid.government_window
							end
						end
						if hh <= 7 and government_door_frame_at[key(x, z)] then
							node = cid.government_stone
						elseif hh <= 7 and government_door_glass_at[key(x, z)] then
							node = cid.government_glass
						end
						if z == 46 and hh == 8 and x >= 122 and x <= 135 then
							node = cid.government_stone
						end
						if flag and flag[hh] then
							node = cid["government_flag_" .. flag[hh]]
						end
						set(lx(x), ground_y + hh, lz(z), node)
					end
					set(lx(x), ground_y + 25, lz(z), cid.government_roof)
				elseif cfg.skin == "regierung" and c == "I" then
					for hh = 1, 16 do
						set(lx(x), ground_y + hh, lz(z), cid.government_column)
					end
					set(lx(x), ground_y + 17, lz(z), cid.government_stone)
				elseif cfg.skin == "regierung" and c == "B" then
					set(lx(x), ground_y + 1, lz(z), cid.government_stone)
				elseif cfg.skin == "regierung" and c == "A" then
					local column = grid_char(map, x + 1, z) == "A" and 1 or 0
					set(lx(x), ground_y + 1, lz(z),
						cid["government_warning_" .. (2 + column)])
					set(lx(x), ground_y + 2, lz(z),
						cid["government_warning_" .. column])
				elseif c == "Z" then
					for hh = 1, (pal.fence_height or 12) do
						set(lx(x), ground_y + hh, lz(z), cid[pal.fence or "fence"])
					end
				elseif cfg.skin == "mall" and (c == "M" or c == "W" or c == "V"
					or c == "O" or c == "B" or c == "S" or c == "A" or c == "E"
					or c == "G" or c == "u" or c == "-" or c == "P"
					or c == "C" or c == "N") then
					if c == "M" then
						for hh = 1, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.mall_wall)
						end
					elseif c == "W" or c == "V" then
						set(lx(x), ground_y + 1, lz(z), cid.mall_wall)
						for hh = 2, 4 do
							set(lx(x), ground_y + hh, lz(z),
								(c == "V") and cid.mall_glass_lit or cid.mall_glass)
						end
						for hh = 5, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.mall_wall)
						end
					elseif c == "O" then
						local display = mall_poster_at[key(x, z)]
						for hh = 1, 4 do
							local node = mall_product_node(x, hh, z)
							if display and hh == 2 then
								node = cid[display.poster.key .. "_" .. display.side]
							end
							set(lx(x), ground_y + hh, lz(z), node)
						end
						for hh = 5, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.mall_wall)
						end
					elseif c == "B" then
						set(lx(x), ground_y + 1, lz(z), cid.mall_bench)
						for hh = 2, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.air)
						end
					elseif c == "S" then
						set(lx(x), ground_y + 1, lz(z), cid[pal.spray_base])
						for hh = 2, 4 do
							set(lx(x), ground_y + hh, lz(z), cid[pal.spray_wall])
						end
						for hh = 5, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.mall_wall)
						end
					elseif c == "E" or c == "G" then
						for hh = 1, 2 do
							set(lx(x), ground_y + hh, lz(z), cid[pal.fence or "fence"])
						end
						for hh = 3, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.air)
						end
					else
						for hh = 1, 10 do
							set(lx(x), ground_y + hh, lz(z), cid.air)
						end
					end
					set(lx(x), ground_y + 11, lz(z), cid.mall_ceiling)
					if (c == "-" or c == "P" or c == "C" or c == "N" or c == "u")
						and x % 2 == 0 and z % 2 == 0 then
						local flicker = (math.floor(x / 2) * 3 + math.floor(z / 2) * 5) % 8 == 1
						set(lx(x), ground_y + 10, lz(z),
							flicker and cid.mall_light_flicker or cid.mall_light)
					end
				elseif c == "S" then
					set(lx(x), ground_y + 1, lz(z), cid[pal.spray_base])
					for hh = 2, 4 do
						set(lx(x), ground_y + hh, lz(z), cid[pal.spray_wall])
					end
				elseif c == "L" or c == "l" then
					if c == "l" then
						for hh = 1, 5 do
							set(lx(x), ground_y + hh, lz(z), cid.air)
						end
						set(lx(x), ground_y + 4, lz(z), cid.lantern_on)
						set(lx(x), ground_y + 6, lz(z), cid[pal.rank_top or "concrete"])
					else
						for hh = 1, 3 do
							set(lx(x), ground_y + hh, lz(z), cid.lantern_post)
						end
						set(lx(x), ground_y + 4, lz(z), cid.lantern_on)
					end
				elseif c == "T" then
					if cfg.skin == "regierung" then
						place_government_tree(x, z)
					else
						place_tree(x, z)
					end
				end
			end
		end

		if cfg.skin == "mall" then
			for _, sign in ipairs(MALL_SIGNS) do
				for tile = 0, sign.tiles - 1 do
					local column = tile % sign.width
					local row = math.floor(tile / sign.width)
					local z = sign.z0 + column
					if sign.side == "xn" then
						z = sign.z0 + sign.width - 1 - column
					end
					local y = ground_y + (sign.y0 or 6) - row
					set(lx(sign.x), y, lz(z),
						minetest.get_content_id(sign.name .. "_" .. tile .. "_base"))
				end
			end
		end

		-- Haeuser: zusammenhaengende H-Regionen flutfuellen; Zellen mit
		-- Nicht-H-Nachbar werden Mauern (Sockel, Fensterraster, Gesims,
		-- Dachfirst), innere Randzellen der zweite Dachring, innen Hof.
		local function find_regions(char)
			local seen, regions = {}, {}
			for z = 0, h - 1 do
				for x = 0, w - 1 do
					if grid_char(map, x, z) == char and not seen[key(x, z)] then
						local cells = { { x, z } }
						seen[key(x, z)] = true
						local queue = { { x, z } }
						while #queue > 0 do
							local cur = table.remove(queue)
							for _, n in ipairs({ { cur[1] - 1, cur[2] },
									{ cur[1] + 1, cur[2] },
									{ cur[1], cur[2] - 1 },
									{ cur[1], cur[2] + 1 } }) do
								local nx, nz = n[1], n[2]
								if nx >= 0 and nx < w and nz >= 0 and nz < h
									and grid_char(map, nx, nz) == char
									and not seen[key(nx, nz)] then
									seen[key(nx, nz)] = true
									queue[#queue + 1] = { nx, nz }
									cells[#cells + 1] = { nx, nz }
								end
							end
						end
						regions[#regions + 1] = cells
					end
				end
			end
			return regions
		end
		local regions = find_regions("H")

		for _, cells in ipairs(regions) do
			local r = rng_for(cfg.seed or level_index, cells[1][1] * 97 + cells[1][2], 7)
			local wall = wall_ids[r(#wall_ids) + 1]
			local random_floors = 2 + r(3)
			local height = (cfg.house_floors or random_floors) * 4
			local minx, minz = cells[1][1], cells[1][2]
			local maxx, maxz = minx, minz
			local inregion = {}
			for _, c in ipairs(cells) do
				inregion[key(c[1], c[2])] = true
				if c[1] < minx then minx = c[1] end
				if c[1] > maxx then maxx = c[1] end
				if c[2] < minz then minz = c[2] end
				if c[2] > maxz then maxz = c[2] end
			end
			local cw, cd = maxx - minx + 1, maxz - minz + 1
			local is_wall = {}
			for _, c in ipairs(cells) do
				local x, z = c[1], c[2]
				if not inregion[key(x - 1, z)] or not inregion[key(x + 1, z)]
					or not inregion[key(x, z - 1)]
					or not inregion[key(x, z + 1)] then
					is_wall[key(x, z)] = true
				end
			end
			-- Mauern und Dach (vor dem Tuer-Ausschnitt bauen)
			for _, c in ipairs(cells) do
				local x, z = c[1], c[2]
				local wx, wz = lx(x), lz(z)
				if is_wall[key(x, z)] then
					local along = (z == minz or z == maxz) and x or z
					for hh = 1, height do
						local y = ground_y + hh
						local node = wall
						if hh == 1 then
							node = cid[pal.sockel]
						elseif hh == height then
							node = cid[pal.cornice]
						elseif along % 3 == 1 and ((pal.windows and hh >= 3
							and hh < height and hh % 4 == 3) or (not pal.windows
							and hh >= 3 and hh % 4 >= 2)) then
							if pal.windows then
								node = ((along + hh) % 7 == 0) and cid[pal.window_lit]
									or window_ids[(math.floor(along / 3) + hh) % #window_ids + 1]
							else
								node = ((along + hh) % 5 == 0)
									and cid.window_lit or cid.window
							end
						end
						set(wx, y, wz, node)
					end
					set(wx, ground_y + height + 1, wz, cid[pal.roof])
				elseif is_wall[key(x - 1, z)]
					or is_wall[key(x + 1, z)]
					or is_wall[key(x, z - 1)]
					or is_wall[key(x, z + 1)] then
					-- zweite Stufe des Mansard-Dachrands
					set(wx, ground_y + height + 2, wz, cid[pal.roof])
				end
				if cfg.skin == "regierung" and not is_wall[key(x, z)] then
					set(wx, ground_y + height + 1, wz, cid[pal.roof])
				end
			end

			-- Tuer: Mauerzelle an einer Kante mit begehbarem Aeusseren,
			-- moeglichst nahe am Regionszentrum; Pflasterweg hinaus.
			local function find_door(x0, z0, x1, z1, ox, oz)
				local cx = math.floor((minx + maxx) / 2)
				local cz = math.floor((minz + maxz) / 2)
				local best, bestd = nil, math.huge
				for x = x0, x1 do
					for z = z0, z1 do
						if is_wall[key(x, z)] then
							local ex, ez = x + ox, z + oz
							if ex >= 0 and ex < w and ez >= 0 and ez < h
								and is_road_char(grid_char(map, ex, ez)) then
								local d = math.abs(x - cx) + math.abs(z - cz)
								if d < bestd then
									best, bestd = { x, z }, d
								end
							end
						end
					end
				end
				return best
			end
			local door
			local government_doors = {}
			if cfg.skin == "regierung" then
				government_doors = {
					find_door(minx, maxz, maxx, maxz, 0, 1) or false,
					find_door(minx, minz, maxx, minz, 0, -1) or false,
					find_door(minx, minz, minx, maxz, -1, 0) or false,
					find_door(maxx, minz, maxx, maxz, 1, 0) or false,
				}
				door = government_doors[1] or government_doors[2]
					or government_doors[3] or government_doors[4]
			else
				door = find_door(minx, maxz, maxx, maxz, 0, 1)
					or find_door(minx, minz, maxx, minz, 0, -1)
					or find_door(minx, minz, minx, maxz, -1, 0)
					or find_door(maxx, minz, maxx, maxz, 1, 0)
			end
			if door and cfg.house_doors ~= "closed" then
				local dx, dz = door[1], door[2]
				for hh = 1, 2 do
					set(lx(dx), ground_y + hh, lz(dz), cid.air)
				end
				for _, o in ipairs({ { 0, 1 }, { 0, -1 }, { -1, 0 }, { 1, 0 } }) do
					if not inregion[key(dx + o[1], dz + o[2])] then
						for s = 1, 3 do
							set(lx(dx + o[1] * s), ground_y,
								lz(dz + o[2] * s), cid.cobble)
						end
						break
					end
				end
			end

			-- Innenhof: Grasfleck mit Baum bei grossen Grundrissen
			local cx = math.floor((minx + maxx) / 2)
			local cz = math.floor((minz + maxz) / 2)
			local tree_safe = cw >= 5 and cd >= 5
			if tree_safe and cfg.house_doors == "closed" then
				tree_safe = inregion[key(cx, cz)] and not is_wall[key(cx, cz)]
				for x = cx - 1, cx + 1 do
					for z = cz - 1, cz + 1 do
						if not inregion[key(x, z)] then
							tree_safe = false
						end
					end
				end
			end
			if tree_safe then
				for x = cx - 1, cx + 1 do
					for z = cz - 1, cz + 1 do
						set(lx(x), ground_y, lz(z), cid.grass)
					end
				end
				place_tree(cx, cz)
			end

			-- Werbetafeln (Issue #90): Propaganda-Poster als voller
			-- Block IN der Aussenwand — ersetzt die Fassadenzelle auf
			-- ground_y + 2, Poster-Fläche zur Strasse (side = o).
			-- Kandidaten sind Wandzellen mit begehbarem Feld davor;
			-- Wandzellen in Fenster-Spalten (along % 3 == 1, Fenster-
			-- band ab hh = 3 direkt ueber dem Poster) werden
			-- ausgeschlossen. Jedes Haus mit Zugang bekommt mindestens
			-- eine, weitere zufaellig. Die r()-Aufrufreihe folgt exakt
			-- der alten (gleiche Anzahl, gleiche Reihenfolge), damit
			-- die deterministische Zufallsfolge der Suite stabil bleibt.
			local bb_cand = {}
			for _, c in ipairs(cells) do
				local is_door = pal.keep_doors_clear and door
					and c[1] == door[1] and c[2] == door[2]
				if is_wall[key(c[1], c[2])] and not is_door then
					local along = (c[2] == minz or c[2] == maxz)
						and c[1] or c[2]
					if along % 3 ~= 1 then
						for _, o in ipairs({ { -1, 0 }, { 1, 0 },
								{ 0, -1 }, { 0, 1 } }) do
							local ec = grid_char(map, c[1] + o[1], c[2] + o[2])
							if ec == "." or ec == "," then
								-- o zeigt von der Wand zur Strasse und
								-- ist zugleich die Poster-Seite.
								local side
								if o[2] == 1 then
									side = "zp"
								elseif o[2] == -1 then
									side = "zn"
								elseif o[1] == -1 then
									side = "xn"
								else
									side = "xp"
								end
								bb_cand[#bb_cand + 1] = {
									x = c[1], z = c[2],
									side = side,
								}
							end
						end
					end
				end
			end
			if #bb_cand > 0 and cfg.skin ~= "regierung" then
				local pick = function(cand)
					set(lx(cand.x), ground_y + 2, lz(cand.z),
						cid["billboard_" .. cand.side .. (r(3) + 1)])
				end
				local first = bb_cand[r(#bb_cand) + 1]
				pick(first)
				if r(100) < 60 then
					local more = bb_cand[r(#bb_cand) + 1]
					if more.x ~= first.x or more.z ~= first.z then
						pick(more)
					end
				end
			end
			if cfg.house_doors == "closed" then
				if cfg.skin == "regierung" then
					for index = 1, 4 do
						local government_door = government_doors[index]
						if government_door then
							set(lx(government_door[1]), ground_y + 1, lz(government_door[2]),
								cid.government_door_lower)
							set(lx(government_door[1]), ground_y + 2, lz(government_door[2]),
								cid.government_door_upper)
						end
					end
				elseif door then
					set(lx(door[1]), ground_y + 1, lz(door[2]), cid.door_lower)
					set(lx(door[1]), ground_y + 2, lz(door[2]), cid.door_upper)
				end
			end
		end

		local factory_gate_cells, factory_gate_seeds = {}, {}
		local factory_gate_frame_cells = {}
		local gate_directions = { { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }
		local gate_open = { ["."] = true, [","] = true, ["X"] = true,
			["-"] = true, ["G"] = true, ["P"] = true,
			["C"] = true, ["N"] = true }
		for z = 0, h - 1 do
			for x = 0, w - 1 do
				if grid_char(map, x, z) == "S" then
					local outward = {}
					for _, d in ipairs(gate_directions) do
						if gate_open[grid_char(map, x + d[1], z + d[2])] then
							outward[#outward + 1] = d
						end
					end
					if #outward == 1 then
						local out = outward[1]
						local ix, iz = -out[1], -out[2]
						local perp_x, perp_z = -out[2], out[1]
						for _, side in ipairs({ 1, -1 }) do
							local cells, valid = {}, true
							for step = 1, 3 do
								local bx = x + perp_x * side * step
								local bz = z + perp_z * side * step
								for d = 0, 1 do
									local cx = bx + ix * d
									local cz = bz + iz * d
									if grid_char(map, cx, cz) ~= "F" then
										valid = false
									end
									cells[#cells + 1] = { cx, cz }
								end
							end
							if valid then
								for _, cell in ipairs(cells) do
									factory_gate_cells[#factory_gate_cells + 1] = cell
								end
								local seed = cells[2]
								factory_gate_seeds[key(seed[1], seed[2])] = true
								local frame = { x + perp_x * side * 4,
									z + perp_z * side * 4 }
								if grid_char(map, frame[1], frame[2]) == "F" then
									factory_gate_frame_cells[#factory_gate_frame_cells + 1] = { x, z }
									factory_gate_frame_cells[#factory_gate_frame_cells + 1] = frame
								end
								break
							end
						end
					end
				end
			end
		end

		for _, cells in ipairs(find_regions("F")) do
			local minx, minz = cells[1][1], cells[1][2]
			local maxx, maxz = minx, minz
			local inregion, is_wall = {}, {}
			for _, c in ipairs(cells) do
				inregion[key(c[1], c[2])] = true
				if c[1] < minx then minx = c[1] end
				if c[1] > maxx then maxx = c[1] end
				if c[2] < minz then minz = c[2] end
				if c[2] > maxz then maxz = c[2] end
			end
			local cw, cd = maxx - minx + 1, maxz - minz + 1
			for _, c in ipairs(cells) do
				local x, z = c[1], c[2]
				if not inregion[key(x - 1, z)] or not inregion[key(x + 1, z)]
					or not inregion[key(x, z - 1)] or not inregion[key(x, z + 1)] then
					is_wall[key(x, z)] = true
				end
			end
			local hollow = false
			for _, c in ipairs(cells) do
				if factory_gate_seeds[key(c[1], c[2])] then
					hollow = true
					break
				end
			end
			local height = (cw >= 30 and cd >= 20) and 10 or 8
			local wall = wall_ids[1]
			for _, c in ipairs(cells) do
				local x, z = c[1], c[2]
				local boundary = is_wall[key(x, z)]
				local along = (z == minz or z == maxz) and x or z
				for hh = 1, height do
					local node = (boundary or not hollow) and wall or cid.air
					if boundary then
						if hh == 1 then
							node = cid[pal.sockel]
						elseif hh == height then
							node = cid[pal.cornice]
						elseif hh == height - 2 and along % 6 == 0 then
							node = cid.window
						end
					end
					set(lx(x), ground_y + hh, lz(z), node)
				end
				set(lx(x), ground_y + height + 1, lz(z), cid[pal.roof])
				if (x - minx) % 8 < 2 then
					set(lx(x), ground_y + height + 2, lz(z), cid[pal.roof])
				end
			end
		end

		for _, cell in ipairs(factory_gate_cells) do
			for hh = 1, 4 do
				set(lx(cell[1]), ground_y + hh, lz(cell[2]), cid.air)
			end
		end

		for _, cell in ipairs(factory_gate_frame_cells) do
			for hh = 1, 4 do
				set(lx(cell[1]), ground_y + hh, lz(cell[2]),
					cid[pal.spray_wall])
			end
		end

		for z = 0, h - 1 do
			for x = 0, w - 1 do
				if grid_char(map, x, z) == "R" then
					for hh = 1, 16 do
						for dz = -3, 3 do
							for dx = -3, 3 do
								if dx * dx + dz * dz <= 9 then
									set(lx(x + dx), ground_y + hh, lz(z + dz),
										cid[pal.chimney])
								end
							end
						end
					end
					for dz = -4, 4 do
						for dx = -4, 4 do
							local d2 = dx * dx + dz * dz
							if d2 <= 9 then
								set(lx(x + dx), ground_y + 17, lz(z + dz),
									cid[pal.chimney_cap])
							end
							if d2 <= 16 then
								local node = (d2 <= 4) and cid[pal.chimney_cap]
								or cid[pal.cornice]
								set(lx(x + dx), ground_y + 18, lz(z + dz), node)
							end
						end
					end
				end
			end
		end

		-- Spawn: P-Zeichen, sonst erste begehbare Zelle, sonst Mitte
		if not spawn then
			for z = 0, h - 1 do
				for x = 0, w - 1 do
					local c = grid_char(map, x, z)
					if c == "." or c == "," or c == "X" or c == "-" then
						spawn = vector.new(lx(x), ground_y + 1, lz(z))
						break
					end
				end
				if spawn then
					break
				end
			end
		end
		if not spawn then
			spawn = vector.new(lx(math.floor(w / 2)), ground_y + 1,
				lz(math.floor(h / 2)))
		end

		vm:set_data(data)
		-- Licht neu berechnen: Laternen und erleuchtete Fenster leuchten,
		-- Haeuser werfen Schatten. Non-Mapgen-VoxelManip braucht die
		-- Bereichsargumente, sonst warnt die Engine ("calc_lighting called
		-- for a non-mapgen VoxelManip object"); der Stub im Test hat kein
		-- calc_lighting.
		if vm.calc_lighting then
			vm:calc_lighting(min, max)
		end
		vm:write_to_map()
		vm:update_map()

		if on_done then
			on_done(spawn)
		end
	end)
	return true
end

-- ---------------------------------------------------------------------------
-- Lobby: Plattform abseits der Level-Inseln (negatives X), auf der sich
-- die Spieler vor dem Levelstart sammeln. Singlenode hat sonst keinen
-- Boden - neue Spieler fielen bis zum Levelstart ins Leere.
-- ---------------------------------------------------------------------------

agitator_mapgen.LOBBY_HALF = 12
agitator_mapgen.LOBBY_ORIGIN = vector.new(
	-agitator_mapgen.LEVEL_SPACING, 0, 0)

-- Spawn-Punkt auf der Lobby (Mitte, eine Zelle ueber dem Boden).
function agitator_mapgen.lobby_spawn()
	local o = agitator_mapgen.LOBBY_ORIGIN
	return vector.new(o.x + agitator_mapgen.LOBBY_HALF,
		agitator_mapgen.GROUND_Y + 1, o.z + agitator_mapgen.LOBBY_HALF)
end

function agitator_mapgen.build_lobby(on_done)
	local half = agitator_mapgen.LOBBY_HALF
	local origin = agitator_mapgen.LOBBY_ORIGIN
	local ground_y = agitator_mapgen.GROUND_Y
	-- Bis ground_y + 6 statt + 2: Platz fuer die Laternen (Issue #28,
	-- Mast bis +3, Laterne +4) plus Luft darueber.
	local min = vector.new(origin.x - 1, ground_y - 1, origin.z - 1)
	local max = vector.new(origin.x + 2 * half + 1, ground_y + 6,
		origin.z + 2 * half + 1)

	minetest.emerge_area(min, max, function(_, _, calls_remaining)
		if calls_remaining and calls_remaining > 0 then
			return
		end
		local vm = minetest.get_voxel_manip(min, max)
		local emin, emax = vm:get_emerged_area()
		local data = vm:get_data()
		local floor_cid = minetest.get_content_id(N .. "cobble")
		local trim_cid = minetest.get_content_id(N .. "cobble_trim")
		local carpet_cid = minetest.get_content_id(N .. "carpet")
		local carpet_trim_cid = minetest.get_content_id(N .. "carpet_trim")
		local ornament_cid = minetest.get_content_id(N .. "carpet_ornament")
		local air_cid = minetest.get_content_id("air")
		local pos_index = function(x, y, z)
			return (z - emin.z) * (emax.y - emin.y + 1) * (emax.x - emin.x + 1)
				+ (y - emin.y) * (emax.x - emin.x + 1)
				+ (x - emin.x) + 1
		end

		for x = 0, 2 * half do
			for z = 0, 2 * half do
				local edge = x == 0 or z == 0
					or x == 2 * half or z == 2 * half
				-- Teppich (Issue #28, Review PR #62): eine
				-- zusammenhaengende 11x11-Flaeche um die Spawn-Mitte
				-- statt 81 einzeln gerahmter Fliesen - nahtloses
				-- Grundgewebe innen (Chebyshev-Abstand <= 4), Goldband
				-- als Aussenring (Abstand 5), Ornament nur in der
				-- Mitte (Abstand 0).
				local dist = math.max(math.abs(x - half),
					math.abs(z - half))
				local floor = floor_cid
				if dist == 0 then
					floor = ornament_cid
				elseif dist <= 4 then
					floor = carpet_cid
				elseif dist == 5 then
					floor = carpet_trim_cid
				end
				data[pos_index(origin.x + x, ground_y, origin.z + z)] =
					edge and trim_cid or floor
				-- Ein Node hoher Rand: niemand laeuft vor dem Start
				-- runter. Darueber Luft bis zur Bauhoehe.
				for y = ground_y + 1, ground_y + 6 do
					data[pos_index(origin.x + x, y, origin.z + z)] =
						(edge and y == ground_y + 1) and trim_cid or air_cid
				end
			end
		end

		-- Laternen (Issue #28) entfernt (Issue #83): sie versperrten den Weg;
		-- Licht kommt jetzt von den Lobby-Bannern (light_source 14).

		-- Lobby-Leuchtschrift (Issue #83): vier blinkende Banner an den
		-- Aussenseiten, nach innen zeigend, eine Ebene ueber den
		-- Laternenkoepfen. param2 (facedir) wird nach dem Schreiben gesetzt.
		local banner_sites = {
			{ pos = vector.new(origin.x, ground_y + 5, origin.z + half),
				dir = vector.new(1, 0, 0) },
			{ pos = vector.new(origin.x + 2 * half, ground_y + 5, origin.z + half),
				dir = vector.new(-1, 0, 0) },
			{ pos = vector.new(origin.x + half, ground_y + 5, origin.z),
				dir = vector.new(0, 0, 1) },
			{ pos = vector.new(origin.x + half, ground_y + 5, origin.z + 2 * half),
				dir = vector.new(0, 0, -1) },
		}

		vm:set_data(data)
		if vm.calc_lighting then
			vm:calc_lighting(min, max)
		end
		vm:write_to_map()
		vm:update_map()

		-- Banner nach innen zeigend platzieren (facedir aus der Richtung)
		-- und Blink-Timer starten (on_timer statt ABM, Issue #83).
		for _, site in ipairs(banner_sites or {}) do
			minetest.set_node(site.pos, {
				name = N .. "lobby_banner_on",
				param2 = minetest.dir_to_facedir(site.dir, false),
			})
			minetest.get_node_timer(site.pos):start(0.6)
		end

		if on_done then
			on_done()
		end
	end)
	return true
end

-- Patrouillen-Route entlang der Strassen: Breitensuche ueber die
-- Strassenzellen ('-') der Karten-Datei vom Startpunkt zu einer 24-48
-- Nodes entfernten Strassenzelle; nur Ecken werden als Wegpunkte
-- uebernommen, Hin- und Rueckweg bilden eine geschlossene Route (die
-- Patrouille laeuft Wegpunkte zyklisch ab). nil, wenn kein Weg existiert.
function agitator_mapgen.patrol_route(level_index, start, seed)
	local cfg = agitator_mapgen.LEVELS[level_index]
	if not cfg then
		return nil
	end
	local map = cfg.map
	local w, h = map.w, map.h
	local origin = agitator_mapgen.level_origin(level_index)
	local wy = agitator_mapgen.GROUND_Y + 1
	local function road(x, z)
		if x < 1 or x >= w - 1 or z < 1 or z >= h - 1 then
			return false
		end
		local c = grid_char(map, x, z)
		return c == "-" or c == "C" or c == "N"
			or (c == "," and (cfg.skin == "stadion" or cfg.skin == "regierung"))
			or (cfg.skin == "mall" and c == "u")
	end
	local sx = math.floor(start.x - origin.x)
	local sz = math.floor(start.z - origin.z)
	if not road(sx, sz) then
		local best, bd = nil, math.huge
		for z = 1, h - 2 do
			for x = 1, w - 2 do
				if road(x, z) then
					local d = (x - sx) * (x - sx) + (z - sz) * (z - sz)
					if d < bd then
						best, bd = { x, z }, d
					end
				end
			end
		end
		if not best then
			return nil
		end
		sx, sz = best[1], best[2]
	end

	local key = function(x, z) return (z + 1) * (w + 2) + (x + 1) end
	local prev = { [key(sx, sz)] = { -1, -1 } }
	local dist = { [key(sx, sz)] = 0 }
	local queue = { { sx, sz } }
	local head = 1
	while queue[head] do
		local cur = queue[head]
		head = head + 1
		local cd = dist[key(cur[1], cur[2])]
		for _, n in ipairs({ { cur[1] - 1, cur[2] }, { cur[1] + 1, cur[2] },
				{ cur[1], cur[2] - 1 }, { cur[1], cur[2] + 1 } }) do
			local nx, nz = n[1], n[2]
			local k = key(nx, nz)
			if road(nx, nz) and not prev[k] then
				prev[k] = cur
				dist[k] = cd + 1
				queue[#queue + 1] = { nx, nz }
			end
		end
	end

	-- Ziel: Strassenzelle in sinnvoller Entfernung (24-48 Nodes BFS-Distanz),
	-- sonst die am weitesten entfernte Zelle.
	local r = rng_for(cfg.seed or level_index, seed or 1, 11)
	local candidates, far, fard = {}, nil, -1
	for z = 1, h - 2 do
		for x = 1, w - 2 do
			local d = dist[key(x, z)]
			if d then
				if d > fard then
					far, fard = { x, z }, d
				end
				if d >= 24 and d <= 48 then
					candidates[#candidates + 1] = { x, z }
				end
			end
		end
	end
	if fard == 0 then
		return nil
	end
	local target = (#candidates > 0) and candidates[r(#candidates) + 1] or far

	-- Pfad rueckverfolgen, umdrehen und auf Ecken kuerzen
	local path = {}
	local cur = target
	while cur and cur[1] ~= -1 do
		path[#path + 1] = cur
		cur = prev[key(cur[1], cur[2])]
	end
	local fwd = {}
	for i = #path, 1, -1 do
		fwd[#fwd + 1] = path[i]
	end
	local corners = { fwd[1] }
	for i = 2, #fwd - 1 do
		local d1x = fwd[i][1] - fwd[i - 1][1]
		local d1z = fwd[i][2] - fwd[i - 1][2]
		local d2x = fwd[i + 1][1] - fwd[i][1]
		local d2z = fwd[i + 1][2] - fwd[i][2]
		if d1x ~= d2x or d1z ~= d2z then
			corners[#corners + 1] = fwd[i]
		end
	end
	corners[#corners + 1] = fwd[#fwd]

	local route = {}
	for _, c in ipairs(corners) do
		route[#route + 1] = vector.new(origin.x + c[1], wy, origin.z + c[2])
	end
	for i = #corners - 1, 2, -1 do
		local c = corners[i]
		route[#route + 1] = vector.new(origin.x + c[1], wy, origin.z + c[2])
	end
	return route
end

-- Freie Strassenpositionen fuer Spawns von Polizei und Passanten: alle
-- 8 Nodes eine Zelle, deren 5x5-Umgebung komplett Strasse ist (Platz
-- fuer Patrouillen-Wegpunkte um den Punkt herum).
function agitator_mapgen.street_points(level_index)
	local cfg = agitator_mapgen.LEVELS[level_index]
	local points = {}
	if not cfg then
		return points
	end
	local map = cfg.map
	local w, h = map.w, map.h
	local origin = agitator_mapgen.level_origin(level_index)
	local function road(x, z)
		local c = grid_char(map, x, z)
		return c == "-" or c == "C" or c == "N"
			or (c == "," and cfg.skin == "regierung")
			or (cfg.skin == "mall" and c == "u")
	end
	local function collect(offset)
		local found = {}
		for z = offset, h - 5, 8 do
			for x = offset, w - 5, 8 do
				local open = true
				for dx = -2, 2 do
					for dz = -2, 2 do
						if not road(x + dx, z + dz) then
							open = false
							break
						end
					end
					if not open then
						break
					end
				end
				if open then
					found[#found + 1] = vector.new(origin.x + x,
						agitator_mapgen.GROUND_Y + 1, origin.z + z)
				end
			end
		end
		return found
	end
	points = collect(4)
	if #points == 0 then
		points = collect(0)
	end
	return points
end

-- Spawnpunkte aus Karten-Markern: "C" = Polizist, "N" = Passant,
-- "n" zusaetzlich im Stadion (Boden wie Asphalt). Ohne Marker im
-- Level greift der Fallback auf die automatischen Strassenpunkte.
local function marker_spawns(level_index, char)
	local cfg = agitator_mapgen.LEVELS[level_index]
	local points = {}
	if not cfg then
		return points
	end
	local map = cfg.map
	local w, h = map.w, map.h
	local origin = agitator_mapgen.level_origin(level_index)
	for z = 0, h - 1 do
		for x = 0, w - 1 do
			local c = grid_char(map, x, z)
			if c == char or (char == "N" and c == "n" and cfg.skin == "stadion") then
				points[#points + 1] = vector.new(origin.x + x,
					agitator_mapgen.GROUND_Y + 1, origin.z + z)
			end
		end
	end
	return points
end

function agitator_mapgen.cop_spawns(level_index)
	local points = marker_spawns(level_index, "C")
	if #points > 0 then
		return points
	end
	return agitator_mapgen.street_points(level_index)
end

function agitator_mapgen.civilian_spawns(level_index)
	local cfg = agitator_mapgen.LEVELS[level_index]
	if cfg and cfg.civilians == 0 then
		return {}
	end
	local points = marker_spawns(level_index, "N")
	if #points > 0 then
		return points
	end
	return agitator_mapgen.street_points(level_index)
end
