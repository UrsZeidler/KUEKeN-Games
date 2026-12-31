-- TagAgitator – Chatcommands
-- /tag_agitator spawn <x> <y> <z> | cleargraffiti | reload | debug

local S = minetest.get_translator("tag_agitator")
minetest.register_chatcommand("tag_agitator", {
	params = "spawn <x> <y> <z> | cleargraffiti | reload | debug",
	description = S("TagAgitator-Verwaltung (Patrouillen, Graffiti, Konfiguration)"),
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
				return false, S("Benutzung: /tag_agitator spawn <x> <y> <z>")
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
				return false, S("Patrouille konnte nicht gespawnt werden.")
			end
			return true, S("Patrouille gespawnt bei @1, Patrouillen-Rechteck @2x@3 Nodes.",
				minetest.pos_to_string(pos), d, d)

		elseif sub == "cleargraffiti" then
			local removed = TagAgitator.graffiti.clear_all()
			return true, S("@1 Graffiti entfernt.", removed)

		elseif sub == "reload" then
			TagAgitator.config.reload()
			return true, S("Konfiguration neu geladen.")

		elseif sub == "debug" then
			TagAgitator.config.debug = not TagAgitator.config.get("debug", false)
			return true, S("Debug-Modus: @1",
				tostring(TagAgitator.config.get("debug", false)))

		else
			return false, S("Unbekannter Subcommand. Benutzung: /tag_agitator spawn " ..
				"<x> <y> <z> | cleargraffiti | reload | debug")
		end
	end,
})
