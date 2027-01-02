-- TagAgitator – Konfiguration
-- Lädt alle Settings aus minetest.settings in die Tabelle TagAgitator.config.

TagAgitator.config = TagAgitator.config or {}

function TagAgitator.config.get(key, default, opts)
	local value = TagAgitator.config[key]
	if value == nil then
		return default
	end
	if type(value) == "number" then
		if value < 0 then
			return default
		end
		if value == 0 and not (opts and opts.allow_zero == true) then
			return default
		end
		if opts and opts.min ~= nil and value < opts.min then
			return default
		end
	end
	return value
end

local settings = minetest.settings

local function get_int(key, default)
	local raw = settings:get(key)
	if raw ~= nil then
		local value = tonumber(raw)
		if value then
			return math.floor(value)
		end
		minetest.log("warning", ("[agitator_tag] Ungueltiger Wert fuer %s: %q – nutze Default %s")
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
		minetest.log("warning", ("[agitator_tag] Ungueltiger Wert fuer %s: %q – nutze Default %s")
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

-- Parst "x,y,z" (int oder float, whitespace-tolerant) in einen Vektor.
-- Das Pattern akzeptiert fuehrende/abschliessende Punkte wie tonumber
-- (".5", "-.5", "5."); das Sicherheitsnetz ist die tonumber-Pruefung:
-- alles Unparsebare ("1.2.3", "", ".", "-") faellt auf den
-- Fallback-String zurueck; ist auch der ungueltig, auf die harte
-- Notfall (0,10,0).
local function parse_pos(str, fallback)
	local function to_vec(s)
		if type(s) ~= "string" then
			return nil
		end
		local x, y, z = s:match("^%s*(-?%d*%.?%d*)%s*,%s*(-?%d*%.?%d*)%s*,%s*(-?%d*%.?%d*)%s*$")
		local fx, fy, fz = tonumber(x), tonumber(y), tonumber(z)
		if fx and fy and fz then
			return vector.new(fx, fy, fz)
		end
		return nil
	end
	local pos = to_vec(str)
	if pos then
		return pos
	end
	minetest.log("warning", ("[agitator_tag] Ungueltige Position %q – nutze Default %s")
		:format(str, fallback))
	return to_vec(fallback) or vector.new(0, 10, 0)
end

-- Fuer Tests/Debug sichtbar (Muster wie TagAgitator.painter.find_path).
TagAgitator.config.parse_pos = parse_pos

local function load_config()
	local c = TagAgitator.config
	c.police_sight_range = get_int("agitator_tag.police_sight_range", 15)
	c.police_sneak_range_factor = get_float("agitator_tag.police_sneak_range_factor", 0.4)
	c.police_fov_deg = get_int("agitator_tag.police_fov_deg", 140)
	c.police_patrol_speed = get_float("agitator_tag.police_patrol_speed", 2.0)
	c.police_chase_speed = get_float("agitator_tag.police_chase_speed", 3.5)
	c.spray_duration = get_float("agitator_tag.spray_duration", 3.0)
	c.spray_cooldown = get_float("agitator_tag.spray_cooldown", 1.0)
	c.spray_shake_duration = get_float("agitator_tag.spray_shake_duration", 3.0)
	c.spray_shake_sound = get_string("agitator_tag.spray_shake_sound", "shake_can")
	c.spray_sound = get_string("agitator_tag.spray_sound", "spray_hiss")
	c.enable_hud = get_bool("agitator_tag.enable_hud", true)
	c.debug = get_bool("agitator_tag.debug", false)
	c.spawn_pos = parse_pos(get_string("agitator_tag.spawn_pos", "0,10,0"), "0,10,0")
	c.police_suspicion_sound = get_string("agitator_tag.police_suspicion_sound",
		"was_ist_da,sie_da_stehen_bleiben")
	c.police_chase_sound = get_string("agitator_tag.police_chase_sound",
		"halt_stehen_bleiben,wir_kriegen_dich,ich_rufe_meine_kollegen")
	c.police_punch_sound = get_string("agitator_tag.police_punch_sound",
		"wiederstand_staatsgewalt")
	c.police_painter_sound = get_string("agitator_tag.police_painter_sound",
		"ich_ruf_den_maler")
	c.police_hearing_radius = get_int("agitator_tag.police_hearing_radius", 12)
	-- Verstaerkungs-Ruf: verliert ein Verfolger den Spieler aus den Augen,
	-- ruft er (Ruf-Sound) Kollegen im Radius zur letzten bekannten Position;
	-- nach dem Ruf sucht er dort selbst weiter. Cooldown pro Patrouille.
	c.police_reinforce_radius = get_float("agitator_tag.police_reinforce_radius", 30)
	-- Verteilung: jeder gerufene Polizist bekommt einen eigenen Suchpunkt
	-- im Umkreis dieser Groesse (0 = alle zur exakten Position).
	c.police_reinforce_spread = get_float("agitator_tag.police_reinforce_spread", 10)
	c.police_call_cooldown = get_float("agitator_tag.police_call_cooldown", 15)
	c.police_call_sound = get_string("agitator_tag.police_call_sound",
		"ich_rufe_meine_kollegen")
	c.sprint_speed = get_float("agitator_tag.sprint_speed", 1.6)
	-- Ausdauer: so viele Bloecke kann am Stueck gesprintet werden,
	-- danach (und bis zur Erholung auf 20 %) ist Sprint gesperrt.
	c.sprint_stamina = get_float("agitator_tag.sprint_stamina", 50)
	c.sprint_recover_time = get_float("agitator_tag.sprint_recover_time", 15)
	-- Gefangenenzustand: Absitzzeit in Sekunden, Freikauf-Radius an einem
	-- Symbol (Bloecke), Wander-Tempo des Passanten.
	c.captured_time = get_float("agitator_tag.captured_time", 180)
	c.captured_symbol_radius = get_float("agitator_tag.captured_symbol_radius", 3.0)
	c.captured_speed = get_float("agitator_tag.captured_speed", 1.2)
	-- Maler: Polizist ruft ihn, wenn er einem Symbol so nahe kommt;
	-- Tempo beim Gehen und Dauer des UeberTuenchens (20 s).
	c.painter_call_radius = get_float("agitator_tag.painter_call_radius", 3.0)
	c.painter_speed = get_float("agitator_tag.painter_speed", 1.6)
	c.painter_paint_time = get_float("agitator_tag.painter_paint_time", 20.0)
	c.police_sound_gain = get_float("agitator_tag.police_sound_gain", 1.0)
	c.patrol_rect_size = get_int("agitator_tag.patrol_rect_size", 10)
end

function TagAgitator.config.reload()
	load_config()
	if TagAgitator.police and TagAgitator.police.reload_sounds then
		TagAgitator.police.reload_sounds()
	end
end

load_config()
