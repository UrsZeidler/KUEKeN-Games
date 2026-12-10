-- Lunati – Konfiguration
-- Lädt alle Settings aus minetest.settings in die Tabelle Lunati.config.

Lunati.config = Lunati.config or {}

local settings = minetest.settings

local function get_int(key, default)
	local raw = settings:get(key)
	if raw ~= nil then
		local value = tonumber(raw)
		if value then
			return math.floor(value)
		end
		minetest.log("warning", ("[lunati] Ungueltiger Wert fuer %s: %q – nutze Default %s")
			:format(key, raw, tostring(default)))
	end
	return default
end

local function get_float(key, default)
	local raw = settings:get(key)
	if raw ~= nil then
		local value = tonumber(raw)
		if value then
			return value
		end
		minetest.log("warning", ("[lunati] Ungueltiger Wert fuer %s: %q – nutze Default %s")
			:format(key, raw, tostring(default)))
	end
	return default
end

local function get_bool(key, default)
	local raw = settings:get(key)
	if raw ~= nil then
		return raw == "true" or raw == "1"
	end
	return default
end

local function get_string(key, default)
	return settings:get(key) or default
end

local function parse_pos(str, fallback)
	local x, y, z = str:match("^%s*(-?[%d%.]+)%s*,%s*(-?[%d%.]+)%s*,%s*(-?[%d%.]+)%s*$")
	if x then
		return vector.new(tonumber(x), tonumber(y), tonumber(z))
	end
	minetest.log("warning", ("[lunati] Ungueltige Position %q – nutze Default %s")
		:format(str, fallback))
	return vector.new(0, 10, 0)
end

local function load_config()
	local c = Lunati.config
	c.police_sight_range = get_int("lunati.police_sight_range", 15)
	c.police_fov_deg = get_int("lunati.police_fov_deg", 90)
	c.police_patrol_speed = get_float("lunati.police_patrol_speed", 2.0)
	c.police_chase_speed = get_float("lunati.police_chase_speed", 3.5)
	c.spray_duration = get_float("lunati.spray_duration", 3.0)
	c.spray_cooldown = get_float("lunati.spray_cooldown", 1.0)
	c.enable_hud = get_bool("lunati.enable_hud", true)
	c.debug = get_bool("lunati.debug", false)
	c.spawn_pos = parse_pos(get_string("lunati.spawn_pos", "0,10,0"), "0,10,0")
	c.police_suspicion_sound = get_string("lunati.police_suspicion_sound", "was-ist-da")
	c.police_chase_sound = get_string("lunati.police_chase_sound", "halt-stehenbleiben")
	c.police_sound_gain = get_float("lunati.police_sound_gain", 1.0)
	c.patrol_rect_size = get_int("lunati.patrol_rect_size", 10)
end

function Lunati.config.reload()
	load_config()
end

load_config()
