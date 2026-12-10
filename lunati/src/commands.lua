-- Lunati – Chatcommands
-- /lunati spawn <x> <y> <z> | cleargraffiti | reload | debug

minetest.register_chatcommand("lunati", {
	params = "spawn <x> <y> <z> | cleargraffiti | reload | debug",
	description = "Lunati-Verwaltung (Patrouillen, Graffiti, Konfiguration)",
	privs = { server = true },

	func = function(name, param)
		local sub = param:match("^(%S*)%s*")
		sub = (sub or ""):lower()
		local args = param:sub(#sub + 1):match("^%s*(.-)%s*$")

		if sub == "spawn" then
			local x, y, z = args:match("^(-?[%d%.]+)%s+(-?[%d%.]+)%s+(-?[%d%.]+)$")
			if not x then
				return false, "Benutzung: /lunati spawn <x> <y> <z>"
			end
			local pos = vector.new(tonumber(x), tonumber(y), tonumber(z))
			local d = Lunati.config.patrol_rect_size or 10
			local waypoints = {
				vector.offset(pos, d, 0, 0),
				vector.offset(pos, d, 0, d),
				vector.offset(pos, 0, 0, d),
				pos,
			}
			local obj = Lunati.police.spawn(pos, waypoints)
			if not obj then
				return false, "Patrouille konnte nicht gespawnt werden."
			end
			return true, ("Patrouille gespawnt bei %s, Patrouillen-Rechteck %dx%d Nodes.")
				:format(minetest.pos_to_string(pos), d, d)

		elseif sub == "cleargraffiti" then
			local removed = Lunati.graffiti.clear_all()
			return true, ("%d Graffiti entfernt."):format(removed)

		elseif sub == "reload" then
			Lunati.config.reload()
			return true, "Konfiguration neu geladen."

		elseif sub == "debug" then
			Lunati.config.debug = not Lunati.config.debug
			return true, "Debug-Modus: " .. tostring(Lunati.config.debug)

		else
			return false, "Unbekannter Subcommand. Benutzung: " ..
				"/lunati spawn <x> <y> <z> | cleargraffiti | reload | debug"
		end
	end,
})
