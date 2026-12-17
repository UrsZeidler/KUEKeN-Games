-- Agitator – Stadt-Nodes
-- Einfache, nicht abbaubare Stadt-Bausteine: Strassen, Buergersteige,
-- Fassaden (Spruehflaechen), Hofboeden und die unueberwindbare Level-Mauer.

local function city_node(name, desc, texture, opts)
	local def = {
		description = desc,
		tiles = { texture },
		groups = { cracky = 1, level = 2, oddly_breakable_by_hand = 0 },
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

city_node("agitator_nodes:asphalt", "Asphalt", "agitator_asphalt.png")
city_node("agitator_nodes:sidewalk", "Buergersteig", "agitator_sidewalk.png")
city_node("agitator_nodes:street_line", "Strassenmarkierung",
	"agitator_street_line.png")
city_node("agitator_nodes:facade", "Fassade", "agitator_facade.png")
city_node("agitator_nodes:facade2", "Fassade (hell)", "agitator_facade2.png")
city_node("agitator_nodes:courtyard", "Hofboden", "agitator_courtyard.png")
city_node("agitator_nodes:base", "Fundament", "agitator_base.png")

-- Altstadt-Detailnodes (Amenaza-Stil): Bordsteine, Pflaster, Fenster,
-- Gesimse, Fassaden-Palette, Laternen, Baeume.
city_node("agitator_nodes:curb", "Bordstein", "agitator_curb.png")
city_node("agitator_nodes:cobble", "Kopfsteinpflaster", "agitator_cobble.png")
city_node("agitator_nodes:cobble_trim", "Pflasterring",
	"agitator_cobble_trim.png")
city_node("agitator_nodes:window", "Fenster", "agitator_window.png")
city_node("agitator_nodes:window_lit", "Fenster (erleuchtet)",
	"agitator_window_lit.png", { light_source = 6 })
city_node("agitator_nodes:cornice", "Gesims", "agitator_cornice.png")
city_node("agitator_nodes:wall_cream", "Fassade (creme)",
	"agitator_wall_cream.png")
city_node("agitator_nodes:wall_ochre", "Fassade (ocker)",
	"agitator_wall_ochre.png")
city_node("agitator_nodes:wall_terra", "Fassade (terracotta)",
	"agitator_wall_terra.png")
city_node("agitator_nodes:wall_slate", "Fassade (schiefer)",
	"agitator_wall_slate.png")
city_node("agitator_nodes:rusticated", "Sockel", "agitator_rusticated.png")
city_node("agitator_nodes:roof", "Dach", "agitator_roof.png")
-- Mast wieder begehbar (Spieler laufen sonst durch): schmale node_box
-- fuer den Pfosten-Look, aber breitere, explizite collision_box –
-- duenne Boxen werden beim Sprint sonst durchlaufen (Tunneling).
-- Entities umgehen ihn ueber ihre Sonden bzw. die Stuck-Erkennung.
city_node("agitator_nodes:lantern_post", "Laternenmast",
	"agitator_lantern_post.png", {
	walkable = true,
	node_box = { type = "fixed",
		fixed = { { -0.12, -0.5, -0.12, 0.12, 0.5, 0.12 } } },
	collision_box = { type = "fixed",
		fixed = { { -0.3, -0.5, -0.3, 0.3, 0.5, 0.3 } } },
})
city_node("agitator_nodes:lantern_on", "Laterne", "agitator_lantern_on.png",
	{ light_source = 9 })
city_node("agitator_nodes:grass", "Rasen", "agitator_grass.png")
city_node("agitator_nodes:tree_trunk", "Stamm", "agitator_tree_trunk.png")
city_node("agitator_nodes:tree_leaves", "Laub", "agitator_tree_leaves.png")

-- Propaganda-Werbetafeln: doppelseitiges Poster auf zwei Pfosten
-- (Poster auf Vorder- und Rueckseite, Pfosten/Rahmen im Holz-Tile).
-- Kollision wie beim Laternenmast etwas breiter, damit der Sprint
-- nicht durch die duenne Paneel-Box tunnelt.
local function billboard(name, desc, poster)
	city_node(name, desc, "agitator_billboard_frame.png", {
		drawtype = "nodebox",
		node_box = { type = "fixed", fixed = {
			{ -0.42, -0.5, -0.04, -0.34, 0.34, 0.04 },
			{ 0.34, -0.5, -0.04, 0.42, 0.34, 0.04 },
			{ -0.46, 0.3, -0.03, 0.46, 0.92, 0.03 },
		} },
		collision_box = { type = "fixed",
			fixed = { { -0.46, -0.5, -0.12, 0.46, 0.5, 0.12 } } },
		selection_box = { type = "fixed",
			fixed = { { -0.46, -0.5, -0.12, 0.46, 0.5, 0.12 } } },
		tiles = { "agitator_billboard_frame.png",
			"agitator_billboard_frame.png",
			"agitator_billboard_frame.png",
			"agitator_billboard_frame.png",
			poster, poster },
	})
end

billboard("agitator_nodes:billboard_regierung", "Werbetafel (Regierung)",
	"agitator_billboard_regierung.png")
billboard("agitator_nodes:billboard_melden", "Werbetafel (Meldung)",
	"agitator_billboard_melden.png")
billboard("agitator_nodes:billboard_spray", "Werbetafel (Spruehwarnung)",
	"agitator_billboard_spray.png")

-- Level-Aussenmauer: unzerstoerbar, unkletterbar (walkable, ohne Climb).
city_node("agitator_nodes:perimeter", "Level-Mauer", "agitator_wall.png", {
	groups = { cracky = 0, level = 3, unbreakable = 1 },
})

-- Fassaden sind die Spruehflaechen: Graffiti per on_rightclick/on_use der
-- Dose (pointed_thing.type == "node") – keine Extralogik noetig.
