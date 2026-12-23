-- Agitator – Stadt-Nodes
-- Einfache, nicht abbaubare Stadt-Bausteine: Strassen, Buergersteige,
-- Fassaden (Spruehflaechen), Hofboeden und die unueberwindbare Level-Mauer.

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
city_node("agitator_nodes:sidewalk", S("Buergersteig"), "agitator_sidewalk.png")
city_node("agitator_nodes:street_line", S("Strassenmarkierung"),
	"agitator_street_line.png")
city_node("agitator_nodes:facade", S("Fassade"), "agitator_facade.png")
city_node("agitator_nodes:facade2", S("Fassade (hell)"), "agitator_facade2.png")
city_node("agitator_nodes:courtyard", S("Hofboden"), "agitator_courtyard.png")
city_node("agitator_nodes:base", S("Fundament"), "agitator_base.png")

-- Altstadt-Detailnodes (Amenaza-Stil): Bordsteine, Pflaster, Fenster,
-- Gesimse, Fassaden-Palette, Laternen, Baeume.
city_node("agitator_nodes:curb", S("Bordstein"), "agitator_curb.png")
city_node("agitator_nodes:cobble", S("Kopfsteinpflaster"), "agitator_cobble.png")
city_node("agitator_nodes:cobble_trim", S("Pflasterring"),
	"agitator_cobble_trim.png")
-- Lobby-Teppich (Issue #28, Review PR #62): zusammenhaengende Flaeche
-- statt 81 Einzelfliesen - nahtloses Grundgewebe, Goldband nur am
-- Aussenring, Ornament nur in der Mitte (Verteilung im Lobby-Bau).
city_node("agitator_nodes:carpet", S("Teppich"), "agitator_carpet.png")
city_node("agitator_nodes:carpet_trim", S("Teppichrand"),
	"agitator_carpet_trim.png")
city_node("agitator_nodes:carpet_ornament", S("Teppichornament"),
	"agitator_carpet_ornament.png")
city_node("agitator_nodes:window", S("Fenster"), "agitator_window.png")
city_node("agitator_nodes:window_lit", S("Fenster (erleuchtet)"),
	"agitator_window_lit.png", { light_source = 6 })
city_node("agitator_nodes:cornice", S("Gesims"), "agitator_cornice.png")
city_node("agitator_nodes:wall_cream", S("Fassade (creme)"),
	"agitator_wall_cream.png")
city_node("agitator_nodes:wall_ochre", S("Fassade (ocker)"),
	"agitator_wall_ochre.png")
city_node("agitator_nodes:wall_terra", S("Fassade (terracotta)"),
	"agitator_wall_terra.png")
city_node("agitator_nodes:wall_slate", S("Fassade (schiefer)"),
	"agitator_wall_slate.png")
city_node("agitator_nodes:rusticated", S("Sockel"), "agitator_rusticated.png")
city_node("agitator_nodes:roof", S("Dach"), "agitator_roof.png")
-- Mast wieder begehbar (Spieler laufen sonst durch): schmale node_box
-- fuer den Pfosten-Look, aber breitere, explizite collision_box –
-- duenne Boxen werden beim Sprint sonst durchlaufen (Tunneling).
-- Entities umgehen ihn ueber ihre Sonden bzw. die Stuck-Erkennung.
city_node("agitator_nodes:lantern_post", S("Laternenmast"),
	"agitator_lantern_post.png", {
	walkable = true,
	node_box = { type = "fixed",
		fixed = { { -0.12, -0.5, -0.12, 0.12, 0.5, 0.12 } } },
	collision_box = { type = "fixed",
		fixed = { { -0.3, -0.5, -0.3, 0.3, 0.5, 0.3 } } },
})
city_node("agitator_nodes:lantern_on", S("Laterne"), "agitator_lantern_on.png",
	{ light_source = 14 })
city_node("agitator_nodes:grass", S("Rasen"), "agitator_grass.png")
city_node("agitator_nodes:tree_trunk", S("Stamm"), "agitator_tree_trunk.png")
city_node("agitator_nodes:tree_leaves", S("Laub"), "agitator_tree_leaves.png")

-- Propaganda-Werbetafeln: doppelseitiges Poster auf zwei Pfosten
-- (Poster auf Vorder- und Rueckseite, Pfosten/Rahmen im Holz-Tile).
-- Nodebox-UV-Falle (Luanti 5.8, generateCuboidTextureCoords): die
-- Textur-Fenster werden aus Box + Node-Position im Mesh gebaut, die
-- V-Koordinate ist 1 - (nodeY + boxY + 0.5). Eine Box ueber die volle
-- Node-Hoehe (y 0..1) startet das Fenster darum bei x.5 - das Bild
-- wird in der Mitte durchgeschnitten und die Haelften vertauscht
-- ("Poster steht auf dem Kopf"). align_style aendert daran nichts
-- (steuert nur das Autoscale). Das Paneel liegt deshalb vertikal
-- ZENTRIERT im Node (y -0.5..0.5), dann beginnt das Fenster an einer
-- Ganzzahl und das Poster erscheint komplett und aufrecht.
local POSTERS = {
	{ key = "regierung", desc = S("Regierung"),
		tex = "agitator_billboard_regierung.png" },
	{ key = "melden", desc = S("Meldung"),
		tex = "agitator_billboard_melden.png" },
	{ key = "spray", desc = S("Spruehwarnung"),
		tex = "agitator_billboard_spray.png" },
}

local function billboard_tiles(poster, thin)
	-- Reihenfolge der Tile-Faces: +Y, -Y, +X, -X, +Z, -Z; das Poster
	-- sitzt auf den beiden breiten Seiten, alles andere Rahmenholz.
	local t = {}
	for i = 1, 6 do
		t[i] = { name = "agitator_billboard_frame.png",
			align_style = "node" }
	end
	t[thin == "z" and 5 or 3] = { name = poster, align_style = "node" }
	t[thin == "z" and 6 or 4] = { name = poster, align_style = "node" }
	return t
end

-- An Hauswaenden: Paneel ohne Pfosten, keine Kollision (haengt frei
-- an der Wand, Passanten und Polizei laufen unbehindert vorbei).
-- side = Wandseite der Zelle (zn/zp/xn/xp): die Box liegt 1 cm vor
-- der Wandflaeche (4 cm dick, kein Z-Fighting), spannt ueber die
-- volle Breite und ist vertikal zentriert (siehe UV-Falle oben) -
-- der Mapgen setzt den Node auf ground_y + 2, das Paneel haengt
-- damit auf 2,5-3,5 m Hoehe.
local SIDE_BOX = {
	zn = { -0.5, -0.5, -0.49, 0.5, 0.5, -0.45 },
	zp = { -0.5, -0.5, 0.45, 0.5, 0.5, 0.49 },
	xn = { -0.49, -0.5, -0.5, -0.45, 0.5, 0.5 },
	xp = { 0.45, -0.5, -0.5, 0.49, 0.5, 0.5 },
}

local function wall_billboard(name, desc, poster, side)
	local box = { SIDE_BOX[side] }
	city_node(name, desc, "agitator_billboard_frame.png", {
		drawtype = "nodebox",
		node_box = { type = "fixed", fixed = box },
		collision_box = { type = "fixed", fixed = {} },
		selection_box = { type = "fixed", fixed = box },
		walkable = false,
		tiles = billboard_tiles(poster, side:sub(1, 1)),
	})
end

for _, p in ipairs(POSTERS) do
	for _, side in ipairs({ "zn", "zp", "xn", "xp" }) do
		wall_billboard("agitator_nodes:billboard_wall_" .. side .. "_" .. p.key,
			S("Werbetafel an Wand (@1)", p.desc), p.tex, side)
	end
end

-- Level-Aussenmauer: unzerstoerbar, unkletterbar (walkable, ohne Climb).
city_node("agitator_nodes:perimeter", S("Level-Mauer"), "agitator_wall.png", {
	groups = { cracky = 0, level = 3, unbreakable = 1 },
})

-- Fassaden sind die Spruehflaechen: Graffiti per on_rightclick/on_use der
-- Dose (pointed_thing.type == "node") – keine Extralogik noetig.
