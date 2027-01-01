-- TagAgitator – Chatcommands
-- /tag_agitator spawn <x> <y> <z> | cleargraffiti | reload | debug

local S = minetest.get_translator("tag_agitator")
minetest.register_chatcommand("tag_agitator", {
	params = "spawn <x> <y> <z> | cleargraffiti | reload | debug",
	description = S("TagAgitator administration (patrols, graffiti, configuration)"),
	privs = { server = true },

	func = function(_, param)
		local sub = param:match("^(%S*)%s*")
		sub = (sub or ""):lower()
		local args = param:sub(#sub + 1):match("^%s*(.-)%s*$")

		if sub == "spawn" then
			local xs, ys, zs = args:match("^(-?[%d%.]+)%s+(-?[%d%.]+)%s+(-?[%d%.]+)$")
			-- Das Pattern allein reicht nicht: "1.2.3" besteht nur aus
			-- Ziffern und Punkten, ist aber keine Zahl — ohne tonumber-
			-- Pruefung wuerde vector.new(nil, ...) stillschweigend eine
			-- Patrouille an falscher Position spawnen (Review PR #65 P2).
			local x, y, z = tonumber(xs), tonumber(ys), tonumber(zs)
			if not x or not y or not z then
				return false, S("Usage: /tag_agitator spawn <x> <y> <z>")
			end
			local pos = vector.new(x, y, z)
			local d = TagAgitator.config.get("patrol_rect_size", 10,
				{ allow_zero = false })
			local waypoints = {
				vector.offset(pos, d, 0, 0),
				vector.offset(pos, d, 0, d),
				vector.offset(pos, 0, 0, d),
				pos,
			}
			local obj = TagAgitator.police.spawn(pos, waypoints)
			if not obj then
				return false, S("Could not spawn patrol.")
			end
			return true, S("Patrol spawned at @1, patrol rectangle @2x@3 nodes.",
				minetest.pos_to_string(pos), d, d)

		elseif sub == "cleargraffiti" then
			local removed = TagAgitator.graffiti.clear_all()
			return true, S("Removed @1 graffiti.", removed)

		elseif sub == "reload" then
			TagAgitator.config.reload()
			return true, S("Configuration reloaded.")

		elseif sub == "debug" then
			TagAgitator.config.debug = not TagAgitator.config.get("debug", false)
			return true, S("Debug mode: @1",
				tostring(TagAgitator.config.get("debug", false)))

		else
			return false, S("Unknown subcommand. Usage: /tag_agitator spawn " ..
				"<x> <y> <z> | cleargraffiti | reload | debug")
		end
	end,
})
