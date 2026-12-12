-- TagAgitator – Chatcommands
-- /tag_agitator spawn <x> <y> <z> | cleargraffiti | reload | debug

minetest.register_chatcommand("tag_agitator", {
	params = "spawn <x> <y> <z> | cleargraffiti | reload | debug",
	description = "TagAgitator-Verwaltung (Patrouillen, Graffiti, Konfiguration)",
	privs = { server = true },

	func = function(name, param)
		local sub = param:match("^(%S*)%s*")
		sub = (sub or ""):lower()
		local args = param:sub(#sub + 1):match("^%s*(.-)%s*$")

		if sub == "spawn" then
			local x, y, z = args:match("^(-?[%d%.]+)%s+(-?[%d%.]+)%s+(-?[%d%.]+)$")
			if not x then
				return false, "Benutzung: /tag_agitator spawn <x> <y> <z>"
			end
			local pos = vector.new(tonumber(x), tonumber(y), tonumber(z))
			local d = TagAgitator.config.patrol_rect_size or 10
			local waypoints = {
				vector.offset(pos, d, 0, 0),
				vector.offset(pos, d, 0, d),
				vector.offset(pos, 0, 0, d),
				pos,
			}
			local obj = TagAgitator.police.spawn(pos, waypoints)
			if not obj then
				return false, "Patrouille konnte nicht gespawnt werden."
			end
			return true, ("Patrouille gespawnt bei %s, Patrouillen-Rechteck %dx%d Nodes.")
				:format(minetest.pos_to_string(pos), d, d)

		elseif sub == "cleargraffiti" then
			local removed = TagAgitator.graffiti.clear_all()
			return true, ("%d Graffiti entfernt."):format(removed)

		elseif sub == "reload" then
			TagAgitator.config.reload()
			return true, "Konfiguration neu geladen."

		elseif sub == "debug" then
			TagAgitator.config.debug = not TagAgitator.config.debug
			return true, "Debug-Modus: " .. tostring(TagAgitator.config.debug)

		else
			return false, "Unbekannter Subcommand. Benutzung: " ..
				"/tag_agitator spawn <x> <y> <z> | cleargraffiti | reload | debug"
		end
	end,
})
