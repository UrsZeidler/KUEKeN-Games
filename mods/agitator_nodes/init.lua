-- Agitator – Stadt-Nodes
-- Stadt-Bausteine: Strassen, Buergersteige, Fassaden (Spruehflaechen),
-- Hofboeden und die Level-Mauer. Die Standardgruppe ist mit Spitzhacken
-- abbaubar; einzelne Nodes ueberschreiben die Gruppen.

local S = minetest.get_translator("agitator_nodes")

local function city_node(name, desc, texture, opts)
	local def = {
		description = desc,
		tiles = { texture },
		groups = { cracky = 1, level = 2, oddly_breakable_by_hand = 0 },
		-- dug mit leerem Sound: Stadt-Nodes sollen beim Abbau stumm
		-- bleiben (kein Engine-Standard-Dig-Sound), sichtbar bleibt
		-- der Abbau selbst.
		sounds = {
			dug = { name = "", gain = 0 },
		},
	}
	if opts then
		for k, v in pairs(opts) do
			def[k] = v
		end
	end
	minetest.register_node(name, def)
end

city_node("agitator_nodes:asphalt", S("Asphalt"), "agitator_asphalt.png")
city_node("agitator_nodes:sidewalk", S("Sidewalk"), "agitator_sidewalk.png")
city_node("agitator_nodes:street_line", S("Road marking"),
	"agitator_street_line.png")
city_node("agitator_nodes:facade", S("Facade"), "agitator_facade.png")
city_node("agitator_nodes:facade2", S("Facade (light)"), "agitator_facade2.png")
city_node("agitator_nodes:fachwerk", S("Half-timbered facade"),
	"agitator_fachwerk.png")
city_node("agitator_nodes:plattenbau", S("Panel building facade"),
	"agitator_plattenbau.png")
city_node("agitator_nodes:door_lower", S("House door (lower)"),
	"agitator_door_lower.png")
city_node("agitator_nodes:door_upper", S("House door (upper)"),
	"agitator_door_upper.png")
city_node("agitator_nodes:courtyard", S("Courtyard floor"), "agitator_courtyard.png")
city_node("agitator_nodes:base", S("Foundation"), "agitator_base.png")

-- Altstadt-Detailnodes (Amenaza-Stil): Bordsteine, Pflaster, Fenster,
-- Gesimse, Fassaden-Palette, Laternen, Baeume.
city_node("agitator_nodes:curb", S("Curb"), "agitator_curb.png")
city_node("agitator_nodes:cobble", S("Cobblestone"), "agitator_cobble.png")
city_node("agitator_nodes:cobble_trim", S("Cobblestone ring"),
	"agitator_cobble_trim.png")
-- Lobby-Teppich (Issue #28, Review PR #62): zusammenhaengende Flaeche
-- statt 81 Einzelfliesen - nahtloses Grundgewebe, Goldband nur am
-- Aussenring, Ornament nur in der Mitte (Verteilung im Lobby-Bau).
city_node("agitator_nodes:carpet", S("Carpet"), "agitator_carpet.png")
city_node("agitator_nodes:carpet_trim", S("Carpet border"),
	"agitator_carpet_trim.png")
city_node("agitator_nodes:carpet_ornament", S("Carpet ornament"),
	"agitator_carpet_ornament.png")
city_node("agitator_nodes:window", S("Window"), "agitator_window.png")
city_node("agitator_nodes:window_lit", S("Window (lit)"),
	"agitator_window_lit.png", { light_source = 6 })
city_node("agitator_nodes:window_altstadt", S("Old town window"),
	"agitator_window_altstadt.png")
city_node("agitator_nodes:window_altstadt_curtain",
	S("Old town window (curtain)"), "agitator_window_altstadt_curtain.png")
city_node("agitator_nodes:window_altstadt_dark",
	S("Old town window (dark)"), "agitator_window_altstadt_dark.png")
city_node("agitator_nodes:window_altstadt_lit",
	S("Old town window (lit)"), "agitator_window_altstadt_lit.png",
	{ light_source = 6 })
city_node("agitator_nodes:cornice", S("Cornice"), "agitator_cornice.png")
city_node("agitator_nodes:wall_cream", S("Facade (cream)"),
	"agitator_wall_cream.png")
city_node("agitator_nodes:wall_ochre", S("Facade (ochre)"),
	"agitator_wall_ochre.png")
city_node("agitator_nodes:wall_terra", S("Facade (terracotta)"),
	"agitator_wall_terra.png")
city_node("agitator_nodes:wall_slate", S("Facade (slate)"),
	"agitator_wall_slate.png")
city_node("agitator_nodes:rusticated", S("Plinth"), "agitator_rusticated.png")
city_node("agitator_nodes:roof", S("Roof"), "agitator_roof.png")
-- Mast wieder begehbar (Spieler laufen sonst durch): schmale node_box
-- fuer den Pfosten-Look, aber breitere, explizite collision_box –
-- duenne Boxen werden beim Sprint sonst durchlaufen (Tunneling).
-- Entities umgehen ihn ueber ihre Sonden bzw. die Stuck-Erkennung.
city_node("agitator_nodes:lantern_post", S("Lamp post"),
	"agitator_lantern_post.png", {
	walkable = true,
	node_box = { type = "fixed",
		fixed = { { -0.12, -0.5, -0.12, 0.12, 0.5, 0.12 } } },
	collision_box = { type = "fixed",
		fixed = { { -0.3, -0.5, -0.3, 0.3, 0.5, 0.3 } } },
})
city_node("agitator_nodes:lantern_on", S("Lantern"), "agitator_lantern_on.png",
	{ light_source = 14 })
city_node("agitator_nodes:grass", S("Lawn"), "agitator_grass.png")
city_node("agitator_nodes:tree_trunk", S("Tree trunk"), "agitator_tree_trunk.png")
city_node("agitator_nodes:tree_leaves", S("Leaves"), "agitator_tree_leaves.png")

-- Industrie-Skin (Issue #104, Level #103): Fabrik-Materialien. Texturen
-- werden aus den SVG-Quellen nebenan durch tools/gen_industrie_texturen.py
-- erzeugt (Reproduzierbarkeits-Test in tools/test_generators.py).
-- Betonplatte: abgeleitet aus "Concrete texture" von rejon/Openclipart
-- (Public Domain), Quelle in docs/textur-beispiele/industriebrache/
-- beton_v2/QUELLE.md - bei Aenderungen Quellenverweis mitfuehren.
city_node("agitator_nodes:concrete", S("Concrete slabs"), "agitator_concrete.png")
city_node("agitator_nodes:gravel", S("Gravel"), "agitator_gravel.png")
city_node("agitator_nodes:fence", S("Stadium fence"), "agitator_fence.png", {
	drawtype = "glasslike",
	paramtype = "light",
	sunlight_propagates = true,
	use_texture_alpha = true,
	walkable = true,
	climbable = false,
	collision_box = { type = "fixed",
		fixed = { { -0.5, -0.5, -0.5, 0.5, 0.5, 0.5 } } },
	groups = { cracky = 0, level = 3, unbreakable = 1, not_sprayable = 1 },
})
city_node("agitator_nodes:mall_floor", S("Mall floor"),
	"agitator_mall_floor.png")
city_node("agitator_nodes:mall_wall", S("Mall wall"),
	"agitator_mall_wall.png", { groups = { cracky = 0, level = 3, unbreakable = 1 } })
city_node("agitator_nodes:mall_ceiling", S("Mall ceiling"),
	"agitator_mall_ceiling.png")
city_node("agitator_nodes:mall_bench", S("Mall bench"),
	"agitator_mall_bench.png", { groups = { cracky = 0, level = 3, unbreakable = 1 } })
city_node("agitator_nodes:mall_product", S("Mall products"),
	"agitator_mall_product.png", { groups = { cracky = 0, level = 3, unbreakable = 1 } })
local MALL_DISPLAYS = dofile(minetest.get_modpath("agitator_nodes")
	.. "/mall_auslagen.lua")
for _, product in ipairs(MALL_DISPLAYS.products) do
	city_node(product.name, S("Mall display") .. " " .. product.label,
		product.texture, { groups = { cracky = 0, level = 3, unbreakable = 1 } })
end
local MALL_POSTER_FACE = { xp = 3, xn = 4, zp = 5, zn = 6 }
for _, poster in ipairs(MALL_DISPLAYS.posters) do
	for side, face in pairs(MALL_POSTER_FACE) do
		local tiles = {}
		for index = 1, 6 do
			tiles[index] = "agitator_mall_product.png"
		end
		tiles[face] = poster.texture
		city_node(poster.name .. "_" .. side,
			S("Mall advertising poster") .. " " .. poster.label, poster.texture, {
				tiles = tiles,
				paramtype = "light",
				light_source = 6,
				groups = { cracky = 0, level = 3, unbreakable = 1 },
			})
	end
end
city_node("agitator_nodes:mall_bridge", S("Mall bridge"),
	"agitator_mall_bridge.png", { groups = { cracky = 0, level = 3, unbreakable = 1 } })
city_node("agitator_nodes:mall_water", S("Mall water"),
	"agitator_mall_water.png", {
		drawtype = "liquid",
		paramtype = "light",
		light_source = 6,
		sunlight_propagates = true,
		walkable = false,
		pointable = false,
		diggable = false,
		buildable_to = false,
		drop = "",
		drowning = 1,
		liquidtype = "source",
		liquid_alternative_source = "agitator_nodes:mall_water",
		liquid_viscosity = 7,
		liquid_renewable = false,
		groups = { water = 3, liquid = 3, unbreakable = 1 },
	})

local function mall_glass_node(name, desc, texture, light)
	city_node(name, desc, texture, {
		drawtype = "glasslike",
		paramtype = "light",
		sunlight_propagates = true,
		use_texture_alpha = true,
		walkable = true,
		light_source = light,
		groups = { cracky = 0, level = 3, unbreakable = 1, shop_window = 1 },
	})
end

mall_glass_node("agitator_nodes:mall_glass", S("Show window"),
	"agitator_mall_glass.png", 3)
mall_glass_node("agitator_nodes:mall_glass_lit", S("Show window (lit)"),
	"agitator_mall_glass_lit.png", 10)
city_node("agitator_nodes:mall_light", S("Mall ceiling light"),
	"agitator_mall_light.png", { light_source = 14 })
city_node("agitator_nodes:mall_light_flicker", S("Mall ceiling light (flickering)"),
	"agitator_mall_light.png", { light_source = 14 })
city_node("agitator_nodes:mall_light_dim", S("Mall ceiling light (dimmed)"),
	"agitator_mall_light_dim.png", { light_source = 6 })

local MALL_LIGHT_BRIGHT = "agitator_nodes:mall_light_flicker"
local MALL_LIGHT_DIM = "agitator_nodes:mall_light_dim"
local function mall_flicker(pos, node)
	local tick = math.floor(minetest.get_us_time() / 180000)
	local phase = (tick + pos.x * 3 + pos.z * 5) % 16
	local dim = phase == 0 or phase == 3 or phase == 4 or phase == 10
	local target = dim and MALL_LIGHT_DIM or MALL_LIGHT_BRIGHT
	if node.name ~= target then
		minetest.swap_node(pos, { name = target })
	end
end

minetest.register_abm({
	label = "Mall-Deckenlicht flackert deterministisch",
	nodenames = { MALL_LIGHT_BRIGHT, MALL_LIGHT_DIM },
	interval = 1,
	chance = 1,
	action = mall_flicker,
})

local MALL_SIGNS = dofile(minetest.get_modpath("agitator_nodes")
	.. "/mall_schilder.lua")
local MALL_SIGN_FACE = { xp = 3, xn = 4 }

local function mall_sign_texture(sign, state, tile)
	local x = tile % sign.width
	local y = math.floor(tile / sign.width)
	return sign.texture .. "_" .. state.suffix .. ".png^[sheet:"
		.. sign.width .. "x2:" .. x .. "," .. y
end

local function register_mall_sign_abm(sign, nodenames)
	minetest.register_abm({
		label = "Mall-Leuchtreklame " .. sign.id .. " deterministisch",
		nodenames = nodenames,
		interval = 1,
		chance = 1,
		action = function(pos, node)
			local phase = (minetest.get_us_time() / 1000000 + sign.phase) % sign.period
			local state = phase >= sign.switch and sign.states[2] or sign.states[1]
			local rest = node.name:sub(#sign.name + 2)
			local tile = rest:match("^(%d+)_%a+$")
			if not tile then return end
			local target = sign.name .. "_" .. tile .. "_" .. state.suffix
			if node.name ~= target then
				minetest.swap_node(pos, { name = target })
			end
		end,
	})
end

for _, sign in ipairs(MALL_SIGNS) do
	local nodenames = {}
	for tile = 0, sign.tiles - 1 do
		for _, state in ipairs(sign.states) do
			local tiles = {}
			for i = 1, 6 do
				tiles[i] = "agitator_mall_wall.png"
			end
			tiles[MALL_SIGN_FACE[sign.side]] = mall_sign_texture(sign, state, tile)
			local name = sign.name .. "_" .. tile .. "_" .. state.suffix
			nodenames[#nodenames + 1] = name
			city_node(name, S("Mall illuminated sign") .. " " .. sign.label,
				"agitator_mall_wall.png", {
				tiles = tiles,
				light_source = state.light,
				groups = { cracky = 0, level = 3, unbreakable = 1 },
			})
		end
	end
	if sign.effect ~= "static" then
		register_mall_sign_abm(sign, nodenames)
	end
end

local GOVERNMENT_SOLID = { cracky = 0, level = 3, unbreakable = 1 }
city_node("agitator_nodes:government_wall", S("Government facade"),
	"agitator_regierung_wall.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_window", S("Government window"),
	"agitator_regierung_window.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_window_lit",
	S("Government window (lit)"), "agitator_regierung_window_lit.png", {
		light_source = 6,
		groups = GOVERNMENT_SOLID,
	})
city_node("agitator_nodes:government_stone", S("Government concrete"),
	"agitator_regierung_stone.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_column", S("Concrete column"),
	"agitator_regierung_column.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_roof", S("Government roof"),
	"agitator_regierung_roof.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_door_lower", S("Closed house door (lower)"),
	"agitator_door_lower.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_door_upper", S("Closed house door (upper)"),
	"agitator_door_upper.png", { groups = GOVERNMENT_SOLID })
city_node("agitator_nodes:government_lawn", S("Protected lawn"),
	"agitator_grass.png", {
		groups = {
			cracky = 1,
			level = 2,
			oddly_breakable_by_hand = 0,
			protected_lawn = 1,
			npc_blocked = 1,
		},
	})
city_node("agitator_nodes:government_glass", S("Closed chancellery door"),
	"agitator_regierung_glass.png", {
		drawtype = "glasslike",
		paramtype = "light",
		sunlight_propagates = true,
		use_texture_alpha = true,
		walkable = true,
		light_source = 3,
		groups = {
			cracky = 0,
			level = 3,
			unbreakable = 1,
			not_sprayable = 1,
		},
	})
city_node("agitator_nodes:government_water", S("Fountain water"),
	"agitator_regierung_water.png", {
		drawtype = "liquid",
		paramtype = "light",
		light_source = 4,
		sunlight_propagates = true,
		walkable = false,
		pointable = false,
		diggable = false,
		buildable_to = false,
		drop = "",
		drowning = 1,
		liquidtype = "source",
		liquid_alternative_source = "agitator_nodes:government_water",
		liquid_viscosity = 7,
		liquid_renewable = false,
		groups = {
			water = 3,
			liquid = 3,
			unbreakable = 1,
			not_sprayable = 1,
		},
	})
for tile = 0, 3 do
	local column = tile % 2
	local row = math.floor(tile / 2)
	local tiles = {}
	for index = 1, 6 do
		tiles[index] = "agitator_regierung_stone.png"
	end
	tiles[5] = "agitator_regierung_warning.png^[sheet:2x2:"
		.. column .. "," .. row .. "]"
	city_node("agitator_nodes:government_warning_" .. tile,
		S("Lawn warning sign"), "agitator_regierung_stone.png", {
			tiles = tiles,
			paramtype = "light",
			light_source = 4,
			groups = {
				cracky = 0,
				level = 3,
				unbreakable = 1,
				not_sprayable = 1,
			},
		})
end

for _, flag in ipairs({
	{ key = "blue", desc = S("Blue wall flag") },
	{ key = "black", desc = S("Black wall flag") },
}) do
	for tile = 0, 7 do
		local column = tile % 2
		local row = math.floor(tile / 2)
		local tiles = {}
		for index = 1, 6 do
			tiles[index] = "agitator_regierung_wall.png"
		end
		tiles[5] = "agitator_regierung_flag_" .. flag.key
			.. ".png^[sheet:2x4:" .. column .. "," .. row .. "]"
		city_node("agitator_nodes:government_flag_" .. flag.key .. "_" .. tile,
			flag.desc, "agitator_regierung_wall.png", {
				tiles = tiles,
				groups = {
					cracky = 0,
					level = 3,
					unbreakable = 1,
					not_sprayable = 1,
				},
			})
	end
end

city_node("agitator_nodes:factory_wall", S("Factory facade (clinker)"),
	"agitator_factory_wall.png")
city_node("agitator_nodes:gate_metal", S("Hall gate (metal)"),
	"agitator_gate_metal.png")
city_node("agitator_nodes:roof_shed", S("Sawtooth roof"), "agitator_roof_shed.png")
city_node("agitator_nodes:perimeter_brick", S("Level wall (brick)"),
	"agitator_perimeter_brick.png", {
		groups = { cracky = 0, level = 3, unbreakable = 1 },
	})

-- Propaganda-Werbetafeln (Issue #90): drei staatliche Poster als
-- voller Block IN der Hauswand. Der Mapgen ersetzt damit die
-- Fassadenzelle auf ground_y + 2; side ist die STRASSENSEITE
-- (zp/z n/xp/xn), auf deren Tile-Fläche das Poster liegt. Sprühen
-- verhält sich wie auf jeder anderen Wand: pointed_thing.under ist
-- die Poster-Zelle selbst und das Decal landet mit DECAL_OFFSET
-- 1 cm vor der Poster-Fläche. Früher hing ein dünnes Paneel in der
-- Luftzelle VOR der Wand — pointed_thing.under war dann die
-- Luftzelle und das Symbol landete in deren Mitte statt auf dem
-- Poster. Als voller Wandblock erbt das Poster auch die Gruppen
-- der Fassade (cracky, nicht mit der Hand abbaubar).
local POSTERS = {
	{ key = "regierung", desc = S("Government"),
		tex = "agitator_billboard_regierung.png" },
	{ key = "melden", desc = S("Report"),
		tex = "agitator_billboard_melden.png" },
	{ key = "spray", desc = S("Anti-tagging notice"),
		tex = "agitator_billboard_spray.png" },
}

-- Tile-Reihenfolge: +Y, -Y, +X, -X, +Z, -Z. Das Poster liegt auf
-- der Strassenseite, alle anderen Flächen (im Wandverband
-- unsichtbar) tragen den Rahmen-Look.
local SIDE_FACE = { zp = 5, zn = 6, xp = 3, xn = 4 }

local function wall_billboard(name, desc, poster, side)
	local t = {}
	for i = 1, 6 do
		t[i] = { name = "agitator_billboard_frame.png" }
	end
	t[SIDE_FACE[side]] = { name = poster }
	city_node(name, desc, "agitator_billboard_frame.png", { tiles = t })
end

for _, p in ipairs(POSTERS) do
	for _, side in ipairs({ "zn", "zp", "xn", "xp" }) do
		wall_billboard("agitator_nodes:billboard_wall_" .. side .. "_" .. p.key,
			S("Wall billboard (@1)", p.desc), p.tex, side)
	end
end

-- Level-Aussenmauer: unzerstoerbar, unkletterbar (walkable, ohne Climb).
city_node("agitator_nodes:perimeter", S("Level wall"), "agitator_wall.png", {
	groups = { cracky = 0, level = 3, unbreakable = 1 },
})

-- Fassaden sind die Spruehflaechen: Graffiti per on_rightclick/on_use der
-- Dose (pointed_thing.type == "node") – keine Extralogik noetig.

-- Lobby-Leuchtschrift (Issue #83): blinkendes Banner zwischen den Laternen,
-- ueber 5 Bloecke gezogen. Zwei Varianten, per ABM umgeschaltet.
local BANNER_BLINK_INTERVAL = 0.6

local function banner_node(name, desc, texture, light)
	minetest.register_node(name, {
		description = desc,
		-- Mesh-Plane ueber 5 Bloecke (5.0 x 1.25 Nodes = 4:1 wie die
		-- 128x32-Textur), doppelseitig; Nodebox nur als duenne Kollision.
		drawtype = "mesh",
		mesh = "lobby_banner.obj",
		-- Material-Reihenfolge im OBJ: 1 = banner (vorne/hinten), 2 = frame
		tiles = { texture, "agitator_banner_frame.png" },
		use_texture_alpha = true,
		paramtype2 = "facedir",
		nodebox = {
			type = "fixed",
			fixed = { { -0.5, -0.5, -0.05, 0.5, 0.5, 0.05 } },
		},
		light_source = light,
		groups = { cracky = 0, level = 3, unbreakable = 1, not_in_creative_inventory = 1 },
		sounds = { dug = { name = "", gain = 0 } },
	})
end

banner_node("agitator_nodes:lobby_banner_on", S("Lobby banner (lit)"),
	"agitator_lobby_banner_on.png", 14)
banner_node("agitator_nodes:lobby_banner_off", S("Lobby banner (dim)"),
	"agitator_lobby_banner_off.png", 0)

minetest.register_on_mods_loaded(function()
	minetest.register_abm({
		nodenames = { "agitator_nodes:lobby_banner_on", "agitator_nodes:lobby_banner_off" },
		interval = BANNER_BLINK_INTERVAL,
		chance = 1,
		label = "Lobby-Banner blinkt (Issue #83)",
		action = function(pos, node)
			local target = node.name == "agitator_nodes:lobby_banner_on"
				and "agitator_nodes:lobby_banner_off"
				or "agitator_nodes:lobby_banner_on"
			minetest.swap_node(pos, { name = target, param2 = node.param2 })
		end,
	})
end)
