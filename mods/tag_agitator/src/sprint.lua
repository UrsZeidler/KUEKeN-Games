-- TagAgitator – Sprint mit Ausdauer
-- Haelt der Spieler die Sprint-Taste (Standard: E = aux1), laeuft er
-- schneller. Die Ausdauer wird in Bloecken gemessen: wer rennt, verbraucht
-- rennweg proportional; ist sie aufgebraucht, ist Sprint gesperrt, bis
-- wieder ein Teil erholt ist. Rennbalken wie der Spruehbalken, nur
-- runterzaehlend. Umgesetzt als physics_override-Speed.

local S = minetest.get_translator("tag_agitator")
local SPRINT_SPEED_DEFAULT = 1.6
local STAMINA_DEFAULT = 50
local RECOVER_TIME_DEFAULT = 15
-- Nach Erschoepfung wird der Sprint erst wieder frei, wenn dieser Anteil
-- erholt ist (verhindert Flackern an der 0-Grenze).
local RESTART_FRACTION = 0.2
local HUD_INTERVAL = 0.1

local function sprint_speed()
	local value = TagAgitator.config.sprint_speed
	if not value or value < 1.0 then
		return SPRINT_SPEED_DEFAULT
	end
	return value
end

local function stamina_max()
	local value = TagAgitator.config.sprint_stamina
	if not value or value <= 0 then
		return STAMINA_DEFAULT
	end
	return value
end

local function recover_rate()
	local t = TagAgitator.config.sprint_recover_time
	if not t or t <= 0 then
		t = RECOVER_TIME_DEFAULT
	end
	return stamina_max() / t
end

local function apply(player, mult)
	local physics = player:get_physics_override()
	if math.abs((physics.speed or 1.0) - mult) > 0.01 then
		player:set_physics_override({ speed = mult })
	end
end

-- name -> { stamina, exhausted, last_pos, hud_acc }
local runners = {}

local function get_runner(name)
	local st = runners[name]
	if not st then
		st = { stamina = stamina_max(), exhausted = false }
		runners[name] = st
	end
	return st
end

minetest.register_globalstep(function(dtime)
	for _, player in ipairs(minetest.get_connected_players()) do
		local name = player:get_player_name()
		-- Waehrend des Spruehens (Speed 0) greift der Sprint nicht ein,
		-- sonst wuerde dieser Globalstep die Immobilitaet aufheben.
		local job = TagAgitator.graffiti.active and TagAgitator.graffiti.active[name]
		-- Gefangen (Passant-Tarnung, Speed 0): Sprint-Logik aussetzen,
		-- sonst wuerde sie die Immobilitaet des Gefangenen aufheben.
		local captured = TagAgitator.captured
			and TagAgitator.captured.is_captured(name)
		if not captured and job and not job.finished then
			apply(player, 0)
		elseif not captured then
			local st = get_runner(name)
			local pos = player:get_pos()
			local controls = player:get_player_control()
			local sprinting = controls.aux1 and not st.exhausted
			apply(player, sprinting and sprint_speed() or 1.0)
			if sprinting and st.last_pos then
				-- Verbrauch = tatsaechlich gerannter Weg (xz), kein Verbrauch
				-- beim Stillstehen mit gedrueckter Taste. Teleports/Lag-Spruenge
				-- (Levelstart) zaehlen nicht: Verbrauch pro Schritt begrenzen.
				local moved = vector.distance(
					vector.new(pos.x, 0, pos.z),
					vector.new(st.last_pos.x, 0, st.last_pos.z))
				moved = math.min(moved, dtime * 10)
				st.stamina = math.max(0, st.stamina - moved)
				if st.stamina <= 0 then
					st.exhausted = true
				end
			else
				if st.stamina < stamina_max() then
					st.stamina = math.min(stamina_max(),
						st.stamina + recover_rate() * dtime)
				end
				if st.exhausted
					and st.stamina >= stamina_max() * RESTART_FRACTION then
					st.exhausted = false
				end
			end
			st.last_pos = pos
			st.hud_acc = (st.hud_acc or 0) + dtime
			if st.hud_acc >= HUD_INTERVAL then
				st.hud_acc = 0
				local frac = st.stamina / stamina_max()
				if frac < 1 then
					TagAgitator.hud.show_stamina(player, frac,
						st.exhausted and S("Erschoepft") or S("Rennen"))
				else
					TagAgitator.hud.hide_stamina(player)
				end
			end
		end
	end
end)

minetest.register_on_leaveplayer(function(player)
	runners[player:get_player_name()] = nil
	player:set_physics_override({ speed = 1.0 })
end)

TagAgitator.sprint = {
	speed_for = sprint_speed,
	stamina_max = stamina_max,
	stamina_of = function(name)
		local st = runners[name]
		return st and st.stamina or stamina_max()
	end,
	exhausted = function(name)
		local st = runners[name]
		return st and st.exhausted or false
	end,
}
