-- TagAgitator – Sprint
-- Haelt der Spieler die Sprint-Taste (Standard: E = aux1), laeuft er
-- schneller. Umgesetzt als physics_override-Speed; beim Loslassen und
-- beim Verlassen des Spiels wird der Wert zurueckgesetzt.

local SPRINT_SPEED_DEFAULT = 1.6

local function sprint_speed()
	local value = TagAgitator.config.sprint_speed
	if not value or value < 1.0 then
		return SPRINT_SPEED_DEFAULT
	end
	return value
end

local function apply(player, mult)
	local physics = player:get_physics_override()
	if math.abs((physics.speed or 1.0) - mult) > 0.01 then
		player:set_physics_override({ speed = mult })
	end
end

minetest.register_globalstep(function(_)
	for _, player in ipairs(minetest.get_connected_players()) do
		local controls = player:get_player_control()
		apply(player, controls.aux1 and sprint_speed() or 1.0)
	end
end)

minetest.register_on_leaveplayer(function(player)
	player:set_physics_override({ speed = 1.0 })
end)

TagAgitator.sprint = {
	speed_for = sprint_speed,
}
