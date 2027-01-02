-- TagAgitator – Detektion
-- Sichtkegel (FOV), Sichtlinie und Distanz-Pruefungen fuer Polizei-Patrouillen.

TagAgitator.detection = {}

local function add_eye_height(pos)
	return vector.add(pos, vector.new(0, 1.6, 0))
end

function TagAgitator.detection.distance(pos1, pos2)
	return vector.distance(pos1, pos2)
end

-- Prueft die Sichtlinie auf Augenhoehe (Observer + 1.6 -> Ziel + 1.6).
function TagAgitator.detection.has_line_of_sight(pos1, pos2)
	if vector.distance(pos1, pos2) < 0.001 then
		return false
	end
	return core.line_of_sight(add_eye_height(pos1), add_eye_height(pos2))
end

-- Prueft, ob target_pos im horizontalen Sichtkegel liegt.
-- Minetest-Konvention: yaw = 0 blickt nach +Z (wie minetest.yaw_to_dir),
-- Blickrichtung = (-sin(yaw), 0, cos(yaw)).
function TagAgitator.detection.in_fov(observer_pos, observer_yaw, target_pos, fov_deg)
	local to_target = vector.subtract(target_pos, observer_pos)
	to_target.y = 0
	if vector.length(to_target) < 0.001 then
		return true
	end
	to_target = vector.normalize(to_target)
	local look = vector.new(-math.sin(observer_yaw), 0, math.cos(observer_yaw))
	local dot = vector.dot(look, to_target)
	dot = math.max(-1, math.min(1, dot))
	local angle = math.deg(math.acos(dot))
	return angle <= fov_deg / 2 + 1e-9
end

-- Kombiniert Distanz, FOV und Sichtlinie. Deckung (Solide Nodes zwischen
-- Observer und Ziel) unterbricht die Sichtlinie. Duckt sich das Ziel
-- (target_player uebergeben, control.sneak), verkuerzt sich die effektive
-- Sichtweite – geduckte Spieler sind deutlich spaeter zu erkennen.
function TagAgitator.detection.can_see(observer_pos, observer_yaw, target_pos,
		target_player)
	local range = TagAgitator.config.get("police_sight_range", 15,
		{ allow_zero = false })
	if target_player and target_player:get_player_control()
		and target_player:get_player_control().sneak then
		local factor = TagAgitator.config.get("police_sneak_range_factor", 0.4,
			{ allow_zero = false })
		range = range * factor
	end
	if TagAgitator.detection.distance(observer_pos, target_pos) > range then
		return false
	end
	local fov = TagAgitator.config.get("police_fov_deg", 140,
		{ allow_zero = false })
	if not TagAgitator.detection.in_fov(observer_pos, observer_yaw, target_pos, fov) then
		return false
	end
	return TagAgitator.detection.has_line_of_sight(observer_pos, target_pos)
end
