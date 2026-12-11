-- Agitator – Stadt-Nodes
-- Einfache, nicht abbaubare Stadt-Bausteine: Strassen, Buergersteige,
-- Fassaden (Spruehflaechen), Hofsboeden und die unueberwindbare Level-Mauer.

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

-- Level-Aussenmauer: unzerstoerbar, unkletterbar (walkable, ohne Climb).
city_node("agitator_nodes:perimeter", "Level-Mauer", "agitator_wall.png", {
	groups = { cracky = 0, level = 3, unbreakable = 1 },
})

-- Fassaden sind die Spruehflaechen: Graffiti per on_rightclick/on_use der
-- Dose (pointed_thing.type == "node") – keine Extralogik noetig.
