-- TagAgitator – Polizei-Patrouillen
-- Entity mit Zustandsmaschine: PATROL -> SUSPICIOUS -> CHASE -> RETURN.

local S = minetest.get_translator("tag_agitator")
TagAgitator.police = {}

-- Eigene Registry aller aktiven Patrouillen (Issue #49): die Minimap
-- iteriert diese statt der undokumentierten Engine-Tabelle
-- minetest.object_refs. Gefuellt in on_activate, geleert in
-- on_deactivate (das die Engine bei remove() wie beim Block-Unload
-- aufruft; dank static_save = false gibt es keine Re-Aktivierung).
TagAgitator.police.active = {}

TagAgitator.police.STATE = {
	PATROL = "PATROL",
	SUSPICIOUS = "SUSPICIOUS",
	CHASE = "CHASE",
	RETURN = "RETURN",
}

local STATE = TagAgitator.police.STATE

-- Verfolgungs-Buchhaltung: Spielername -> Anzahl Patrouillen, die ihn
-- gerade jagen. Der ROT-Alarm im Spieler-HUD darf erst dann auf GRUEN
-- zurueckgehen, wenn die LETZTE jagende Patrouille aufgegeben hat -
-- sonst bliebe er haengen (enter_patrol fand das Ziel der Verfolgung
-- nach dem Verstaerkungsruf nicht mehr vor) oder eine zweite Patrouille
-- wuerde den Alarm einer anderen ueberschreiben.
local chasers = {}

-- Oeffentliche Chase-Buchhaltung (Review PR #64 P2): auch Spieler-
-- Cops (Cop-KI in captured.lua) melden sich hier an/ab, damit der
-- ROT-Alarm erst auf GRUEN geht, wenn die LETZTE jagende Patrouille
-- (NPC oder Spieler) aufgegeben hat.
function TagAgitator.police.chase_begin(name)
	chasers[name] = (chasers[name] or 0) + 1
end

function TagAgitator.police.chase_end(name)
	chasers[name] = math.max(0, (chasers[name] or 1) - 1)
end

function TagAgitator.police.is_chased(name)
	return (chasers[name] or 0) > 0
end

local function add_chase(self, player)
	local name = player and player:get_player_name()
	if not name then
		return
	end
	self.chase_name = name
	TagAgitator.police.chase_begin(name)
end

-- Patrouille gibt die Verfolgung auf: Buchhaltung runterzaehlen und bei
-- null verbleibenden Verfolgern den Alarm des Spielers zuruecksetzen.
local function end_chase(self)
	local name = self.chase_name
	if not name then
		return
	end
	self.chase_name = nil
	TagAgitator.police.chase_end(name)
	if TagAgitator.police.is_chased(name) then
		return
	end
	local player = minetest.get_player_by_name(name)
	if player and not (TagAgitator.captured
			and TagAgitator.captured.is_captured(name)) then
		TagAgitator.hud.reset_alarm(player)
	end
end

local SUSPICION_TIME = 1.5
local SUSPICION_LOST_TIME = 2.0
local CHASE_GIVE_UP_DIST = 20
local CHASE_LOST_TIME = 5.0
local ARREST_DIST = 1.5
local ARREST_MIN_HP = 5
local WAYPOINT_REACH_DIST = 1.0
local STUCK_SKIP_TIME = 1.5
local TURN_SPEED = 6
local DEBUG_INTERVAL = 0.5
local SOUND_MAX_HEAR_DISTANCE = 25
local OBSTACLE_CHECK_DIST = 0.7
local PUNCH_EXTRA_TIME = 60
local ALARM_RADIUS = 60
local ALARM_GRACE = 10
local DETOUR_MAX_TIME = 3.0
local SEARCH_STAND_DIST = 2.0
local SEARCH_WANDER_RADIUS = 4.0
local SEARCH_REPICK_TIME = 3.0

local function cfg(key, default)
	local value = TagAgitator.config[key]
	if value == nil then
		return default
	end
	return value
end

-- Verfuegbare Sounds: Nur .ogg-Dateien im Ordner sounds/ werden von Luanti geladen.
TagAgitator.police.sound_available = {}
-- Weibliche Varianten je Sound-Schluessel (Dateiname <name>_w.ogg).
TagAgitator.police.sound_available_female = {}

-- Setting-Werte sind kommagetrennte Listen von Soundnamen (ohne .ogg).
local function parse_sound_list(value)
	local list = {}
	for name in string.gmatch(value or "", "[^,%s]+") do
		list[#list + 1] = name
	end
	return list
end

local function sound_file_exists(name)
	local path = minetest.get_modpath("tag_agitator") .. "/sounds/" .. name .. ".ogg"
	local file = io.open(path, "rb")
	if file then
		file:close()
		return true
	end
	return false
end

local function register_sound_list(setting_key, default)
	TagAgitator.police.sound_available_female[setting_key] = {}
	for _, name in ipairs(parse_sound_list(cfg(setting_key, default))) do
		if sound_file_exists(name) then
			TagAgitator.police.sound_available[name] = true
		else
			minetest.log("warning", ("[tag_agitator] Sound %q nicht gefunden (sounds/%s.ogg) – " ..
				"Luanti unterstuetzt nur Ogg Vorbis, MP3 wird ignoriert. Sound ist deaktiviert.")
				:format(name, name))
		end
		local female_name = (name:gsub("%-", "_")) .. "_w"
		if sound_file_exists(female_name) then
			local list = TagAgitator.police.sound_available_female[setting_key]
			list[#list + 1] = female_name
			TagAgitator.police.sound_available[female_name] = true
		end
	end
end

-- Spielt einen zufaellig gewaehlten, verfuegbaren Sound aus der Liste,
-- damit nicht immer derselbe abgespielt wird. Weibliche Polizisten
-- nutzen die _w-Varianten, wenn vorhanden, sonst die normalen.
local function play_state_sound(setting_key, default, pos, female)
	local candidates = {}
	if female then
		candidates = TagAgitator.police.sound_available_female[setting_key] or {}
	end
	if #candidates == 0 then
		for _, name in ipairs(parse_sound_list(cfg(setting_key, default))) do
			if TagAgitator.police.sound_available[name] then
				candidates[#candidates + 1] = name
			end
		end
	end
	if #candidates == 0 then
		return
	end
	minetest.sound_play(candidates[math.random(#candidates)], {
		pos = pos,
		gain = cfg("police_sound_gain", 1.0),
		max_hear_distance = SOUND_MAX_HEAR_DISTANCE,
	}, false)
end

local model_file = io.open(minetest.get_modpath("tag_agitator") .. "/models/police.b3d", "r")
local has_model = model_file ~= nil
if model_file then
	model_file:close()
end
if not has_model then
	minetest.log("warning", "[tag_agitator] models/police.b3d fehlt – " ..
		"Patrouille verwendet Fallback-Sprite ohne Animation.")
end

-- Animationen (police.b3d, ein Track): Idle = Engine-Frames 0..24,
-- Gehzyklus = 24..72. set_animation haelt den Zustand und startet nur um.
local ANIM_STAND = { x = 0, y = 24 }
local ANIM_WALK = { x = 24, y = 72 }
local STAND_SPEED = 15
local WALK_SPEED_PATROL = 20
local WALK_SPEED_CHASE = 32

-- Wie oft der Polizist nach Symbolen in Rufweite schaut (Maler-Anruf).
local PAINTER_CHECK_INTERVAL = 0.5

local function set_animation(self, name, speed)
	if not has_model then
		return
	end
	if self.anim_name == name and self.anim_speed == speed then
		return
	end
	self.anim_name = name
	self.anim_speed = speed
	local range = name == "walk" and ANIM_WALK or ANIM_STAND
	self.object:set_animation(range, speed, 0.2, true)
end

function TagAgitator.police.reload_sounds()
	TagAgitator.police.sound_available = {}
	TagAgitator.police.sound_available_female = {}
	register_sound_list("police_suspicion_sound", "was_ist_da,sie_da_stehen_bleiben")
	register_sound_list("police_chase_sound", "halt_stehen_bleiben,wir_kriegen_dich,ich_rufe_meine_kollegen")
	register_sound_list("police_punch_sound", "wiederstand_staatsgewalt")
	register_sound_list("police_painter_sound", "ich_ruf_den_maler")
	register_sound_list("police_call_sound", "ich_rufe_meine_kollegen")
end

TagAgitator.police.reload_sounds()

local function set_state(self, new_state)
	local old_state = self.state
	self.state = new_state
	if old_state ~= new_state and TagAgitator.config.debug then
		local pos = self.object:get_pos()
		minetest.log("action", ("[tag_agitator] Patrouille %s: %s -> %s"):format(
			pos and minetest.pos_to_string(pos, 1) or "?", tostring(old_state),
			tostring(new_state)))
	end
end

local HEAR_TURN_TIME = 3.0

-- Laute Geraeusche (z. B. Dosenschuetteln): Patrouillen im Hör-Radius merken
-- sich die Richtung und drehen sich ueber face_towards dorthin (Blick bleibt
-- fuer HEAR_TURN_TIME Sekunden erhalten, bevor die Patrouille weitergeht).
-- Verfolgende (CHASE) Patrouillen werden nicht abgelenkt.
function TagAgitator.police.hear_sound(pos)
	local radius = cfg("police_hearing_radius", 12)
	if radius <= 0 then
		return 0
	end
	local turned = 0
	for _, obj in ipairs(minetest.get_objects_inside_radius(pos, radius)) do
		local ent = obj and obj:get_luaentity()
		if ent and ent.name == "tag_agitator:police"
			and (ent.state == STATE.PATROL or ent.state == STATE.RETURN) then
			ent.look_target = vector.new(pos.x, pos.y, pos.z)
			ent.look_timer = HEAR_TURN_TIME
			turned = turned + 1
		end
	end
	return turned
end

local STATUS_INTERVAL = 5.0
-- Sichtpruefung (Raycasts gegen alle Spieler) nur in diesem Intervall
-- pro Patrouille statt in jedem Serverstep; das Ergebnis wird bis zur
-- naechsten Pruefung gecacht (0,2 s Verzoegerung beim Sichtkontakt).
local PERCEPTION_INTERVAL = 0.2

local function find_visible_player(self)
	local pos = self.object:get_pos()
	local yaw = self.object:get_yaw()
	local best, best_dist
	for _, player in ipairs(minetest.get_connected_players()) do
		-- Gefangene (Passanten-Tarnung) ignoriert die Polizei.
		if player:get_hp() > 0
				and not (TagAgitator.captured
					and TagAgitator.captured.is_captured(player:get_player_name())) then
			local ppos = player:get_pos()
			if TagAgitator.detection.can_see(pos, yaw, ppos, player) then
				local d = TagAgitator.detection.distance(pos, ppos)
				if not best or d < best_dist then
					best = player
					best_dist = d
				end
			end
		end
	end
	return best, best_dist
end

local function visible_player(self, dtime)
	self.perceive_acc = (self.perceive_acc or 0) + dtime
	local cached = self.perceived_player
	if cached and not cached:get_pos() then
		cached = nil
		self.perceived_player = nil
	end
	if not self.perceive_checked
		or self.perceive_acc >= PERCEPTION_INTERVAL then
		self.perceive_acc = 0
		self.perceive_checked = true
		cached, self.perceived_dist = find_visible_player(self)
		self.perceived_player = cached
	end
	return cached, self.perceived_dist
end

local function normalize_angle_diff(diff)
	while diff > math.pi do
		diff = diff - 2 * math.pi
	end
	while diff < -math.pi do
		diff = diff + 2 * math.pi
	end
	return diff
end

local function face_towards(self, target_pos, dtime)
	-- Gehoerters Geraeusch (look_target) hat bei PATROL/RETURN Vorrang vor
	-- jeder anderen Blickrichtung (z. B. Wegpunkt in move_towards).
	if (self.look_timer or 0) > 0 and self.look_target
		and (self.state == STATE.PATROL or self.state == STATE.RETURN)
		and target_pos ~= self.look_target then
		return
	end
	local pos = self.object:get_pos()
	local dir = vector.subtract(target_pos, pos)
	dir.y = 0
	if vector.length(dir) < 0.01 then
		return
	end
	dir = vector.normalize(dir)
	local target_yaw = math.atan2(-dir.x, dir.z)
	local current = self.object:get_yaw()
	local diff = normalize_angle_diff(target_yaw - current)
	local step = math.min(math.abs(diff), TURN_SPEED * dtime)
	self.object:set_yaw(current + (diff < 0 and -step or step))
end

-- Prueft den Weg vor der Patrouille: "free" oder "blocked" (Wand, Überhang
-- oder Wasser/Lava – Fluessigkeiten werden grundsätzlich gemieden).
-- Ueberspringbare 1-Node-Stufen (z. B. Bordsteine) gelten als frei: die
-- Patrouille springt nicht, sie steigt per stepheight hoch (wie die
-- Passanten, die auch nicht huepfen).
local function check_path(pos, dir)
	local front = vector.round(vector.add(pos, vector.multiply(dir, OBSTACLE_CHECK_DIST)))
	-- Koerper-Basiszelle wie bei den Passanten: Entities ruhen bei
	-- y=0.5 (halb in der Strassenplatte); +0.6 zeigt sicher in die
	-- Luftzelle ueber der Strasse. Mit +0.1 wirkt jede Bordsteinstufe
	-- wie eine Wand – Hauptursache fuer Festhaenger.
	local feet_y = math.floor(pos.y + 0.6)

	local function node_def(x, y, z)
		local node = minetest.get_node(vector.new(x, y, z))
		return minetest.registered_nodes[node.name]
	end

	local feet_def = node_def(front.x, feet_y, front.z)
	if feet_def and feet_def.walkable then
		local head_def = node_def(front.x, feet_y + 1, front.z)
		if head_def and (head_def.walkable or head_def.liquidtype ~= "none") then
			return "blocked"
		end
		return "free"
	end
	if feet_def and feet_def.liquidtype ~= "none" then
		return "blocked"
	end
	-- Loch/Abbruch vor uns: darunter Wasser? Nicht hineinlaufen.
	local below_def = node_def(front.x, feet_y - 1, front.z)
	if below_def and below_def.liquidtype ~= "none" then
		return "blocked"
	end
	local head_def = node_def(front.x, feet_y + 1, front.z)
	if head_def and head_def.walkable then
		return "blocked"
	end
	return "free"
end

-- Eine Drehung nach rechts (aus Sicht der Laufrichtung):
-- Blick +Z (0,1) -> rechts +X (1,0), Blick +X -> rechts -Z.
local function rotate_right(dir)
	return vector.new(dir.z, 0, -dir.x)
end

local function rotate_left(dir)
	return vector.new(-dir.z, 0, dir.x)
end

local function move_towards(self, target_pos, speed, dtime)
	local pos = self.object:get_pos()
	local anchor = self.move_anchor
	-- Umgehung wie bei den Passanten: blockiert die Patrouille, zielt
	-- sie auf einen seitlichen Tangentenpunkt und umgeht so die Wand,
	-- statt jeden Schritt neu aufs Original-Ziel zu steuern (dadurch
	-- pendelte sie frueher an laengeren Waenden).
	local target = target_pos
	if self.detour then
		local ddist = vector.distance(
			vector.new(pos.x, 0, pos.z),
			vector.new(self.detour.x, 0, self.detour.z))
		self.detour_time = (self.detour_time or 0) + dtime
		if ddist < 0.8 or self.detour_time > DETOUR_MAX_TIME then
			self.detour = nil
		else
			target = self.detour
		end
	end
	local dir = vector.subtract(target, pos)
	dir.y = 0
	local dist = vector.length(dir)
	local vel = self.object:get_velocity()
	if dist < 0.1 then
		self.object:set_velocity(vector.new(0, math.max(vel.y, -1), 0))
		return dist
	end
	dir = vector.normalize(dir)

	-- Weg pruefen; bei einer Wand/Wasser seitlich ausweichen
	-- (Rechts-hand-Regel, max. drei 90-Grad-Drehungen). Klemmt die
	-- Patrouille mehrfach hintereinander, wechselt sie die
	-- Ausweichseite (links/rechts), statt ewig in eine Richtung zu
	-- kreisen – das ist die haeufigste Festhaenge-Ursache in Ecken.
	local status = check_path(pos, dir)
	local move_dir = dir
	if status == "blocked" then
		if (self.blocked_cool or 0) > 0 then
			self.avoid_side = self.avoid_side == "left" and "right" or "left"
		end
		self.blocked_cool = 1.5
	end
	self.blocked_cool = math.max((self.blocked_cool or 0) - dtime, 0)
	if status == "blocked" then
		local sides = { self.avoid_side or "right",
			self.avoid_side == "left" and "right" or "left" }
		for _, side in ipairs(sides) do
			move_dir = dir
			for _ = 1, 3 do
				move_dir = side == "left" and rotate_left(move_dir)
					or rotate_right(move_dir)
				status = check_path(pos, move_dir)
				if status ~= "blocked" then
					break
				end
			end
			if status ~= "blocked" then
				break
			end
		end
		if status == "blocked" then
			-- allseitig versperrt: stehenbleiben
			self.object:set_velocity(vector.new(0, math.max(vel.y, -1), 0))
			return dist
		end
		-- Ecken-Erkennung wie bei den Passanten: Umgehungspunkt setzen,
		-- damit die Ausweichrichtung ein paar Schritte haelt.
		if not self.detour then
			self.detour = vector.add(pos, vector.multiply(move_dir, 4))
			self.detour_time = 0
		end
	end

	face_towards(self, vector.add(pos, move_dir), dtime)
	-- Kein Springen (wie die Passanten): Stufen bis 1 Node steigt die
	-- Patrouille per stepheight, alles andere umgeht sie ueber das
	-- Rechts-Ausweichen oben.
	self.object:set_velocity(vector.new(move_dir.x * speed,
		math.max(vel.y, -1), move_dir.z * speed))
	-- Feststecken erkennen: deutlich weniger bewegt als erwartet
	-- (z. B. an einer Laterne o.ae.) -> Timer hochzaehlen; PATROL/RETURN
	-- ueberspringen dann den Wegpunkt, statt ewig zu zappeln.
	local moved = anchor and vector.distance(pos, anchor) or math.huge
	if moved < speed * dtime * 0.5 then
		self.stuck_timer = (self.stuck_timer or 0) + dtime
	else
		self.stuck_timer = 0
	end
	self.move_anchor = pos
	return dist
end

local function enter_patrol(self)
	set_state(self, STATE.PATROL)
	end_chase(self)
	local player = self.target
	if player and player:is_player() then
		local name = player:get_player_name()
		local captured = TagAgitator.captured
			and TagAgitator.captured.is_captured(name)
		if (chasers[name] or 0) == 0 and not captured then
			TagAgitator.hud.reset_alarm(player)
		end
	end
	self.target = nil
	self.last_known = nil
	self.lost_timer = 0
	self.searching = false
	self.search_target = nil
end

local function enter_return(self)
	set_state(self, STATE.RETURN)
	end_chase(self)
	self.target = nil
	self.last_known = nil
	self.lost_timer = 0
	self.searching = false
	self.search_target = nil
	local pos = self.object:get_pos()
	local best_index, best_dist
	for index, wp in ipairs(self.waypoints or {}) do
		local d = vector.distance(pos, wp)
		if not best_dist or d < best_dist then
			best_index = index
			best_dist = d
		end
	end
	self.waypoint_index = best_index or 1
end

local function patrol_step(self, dtime)
	local player = visible_player(self, dtime)
	if player then
		set_state(self, STATE.SUSPICIOUS)
		self.suspicion_timer = 0
		self.lost_timer = 0
		self.target = player
		self.last_known = player:get_pos()
		TagAgitator.hud.set_alarm(player, S("GELB – Verdacht"), 0xffaa00)
		play_state_sound("police_suspicion_sound", "was_ist_da",
			self.object:get_pos(), self.female)
		return
	end
	local wp = self.waypoints and self.waypoints[self.waypoint_index]
	if wp then
		local d = move_towards(self, wp, cfg("police_patrol_speed", 2.0), dtime)
		if d < WAYPOINT_REACH_DIST
			or (self.stuck_timer or 0) > STUCK_SKIP_TIME then
			-- Wegpunkt erreicht oder festhaengend (z. B. an einer
			-- Laterne): weiter zum naechsten Wegpunkt.
			self.stuck_timer = 0
			self.waypoint_index = (self.waypoint_index % #self.waypoints) + 1
		end
	end
	set_animation(self, wp and "walk" or "stand", WALK_SPEED_PATROL)
end

local function suspicious_step(self, dtime)
	set_animation(self, "stand", STAND_SPEED)
	local player = visible_player(self, dtime)
	if player then
		self.suspicion_timer = self.suspicion_timer + dtime
		self.lost_timer = 0
		self.target = player
		self.last_known = player:get_pos()
		face_towards(self, player:get_pos(), dtime)
		if self.suspicion_timer >= SUSPICION_TIME then
			set_state(self, STATE.CHASE)
			self.lost_timer = 0
			add_chase(self, player)
			TagAgitator.hud.set_alarm(player, S("ROT – Verfolgung!"), 0xff5555)
			play_state_sound("police_chase_sound", "halt_stehen_bleiben",
				self.object:get_pos(), self.female)
		end
	else
		self.lost_timer = self.lost_timer + dtime
		if self.lost_timer >= SUSPICION_LOST_TIME then
			enter_patrol(self)
		end
	end
end

-- Aktive Suche an der letzten bekannten Position: statt mit
-- Laufanimation wie eine Statue am Suchpunkt zu stehen (move_towards
-- nullt dort nur die Velocity), schlaendert der Polizist in kleinen
-- Schleifen um den Punkt (zufaellige Ziele im Umkreis), bis die
-- Suche aufgegeben wird (lost_timer >= CHASE_LOST_TIME).
local function search_step(self, dtime)
	-- anchor = self.last_known ist hier garantiert gesetzt: einziger
	-- Aufrufer ist chase_step, das ohne target/last_known vorher in
	-- enter_patrol zurueckkehrt (Dead-Code-Bereinigung).
	local anchor = self.last_known
	self.search_repick = (self.search_repick or 0) - dtime
	local target = self.search_target
	if not target or self.search_repick <= 0 then
		local angle = math.random() * 2 * math.pi
		local r = 1.0 + math.random() * (SEARCH_WANDER_RADIUS - 1.0)
		target = vector.add(anchor, vector.new(
			math.cos(angle) * r, 0, math.sin(angle) * r))
		self.search_target = target
		self.search_repick = SEARCH_REPICK_TIME
	end
	move_towards(self, target, cfg("police_patrol_speed", 2.0), dtime)
	set_animation(self, "walk", WALK_SPEED_PATROL)
	local pos = self.object:get_pos()
	local moved = self.search_anchor
		and vector.distance(pos, self.search_anchor) or math.huge
	if moved < 0.05 then
		self.search_stuck = (self.search_stuck or 0) + dtime
	else
		self.search_stuck = 0
	end
	self.search_anchor = pos
	local dist = vector.distance(pos, target)
	if dist < 0.5 or (self.stuck_timer or 0) > STUCK_SKIP_TIME
			or self.search_stuck > STUCK_SKIP_TIME then
		-- Zwischenziel erreicht oder kein Fortkommen (blockiert):
		-- neues Suchziel waehlen, statt stehenzubleiben.
		self.stuck_timer = 0
		self.search_stuck = 0
		self.search_target = nil
		self.search_repick = 0
	end
end

local function chase_step(self, dtime)
	local player = visible_player(self, dtime)
	if player then
		local name = player:get_player_name()
		if self.chase_name ~= name then
			end_chase(self)
			add_chase(self, player)
			TagAgitator.hud.set_alarm(player, S("ROT – Verfolgung!"), 0xff5555)
		end
		self.lost_timer = 0
		self.target = player
		self.last_known = player:get_pos()
		self.searching = false
	else
		self.lost_timer = self.lost_timer + dtime
	end
	local target = player and player:get_pos() or self.last_known
	if not target then
		enter_patrol(self)
		return
	end
	local pos = self.object:get_pos()
	local dist = vector.distance(pos, target)
	if player and dist < ARREST_DIST then
		-- Verhaftung und Rueckkehr direkt verbinden: ein eigener
		-- ARREST-Zustand wurde sofort von enter_return ueberschrieben
		-- und war nie beobachtbar (Issue #43).
		TagAgitator.police.arrest_player(player)
		enter_return(self)
		return
	end
	if (player and dist > CHASE_GIVE_UP_DIST)
			or (not player and self.lost_timer >= CHASE_LOST_TIME)
			or (not player and (self.stuck_timer or 0) > STUCK_SKIP_TIME) then
		-- Spieler entkommen (aus den Augen verloren): Verstaerkung rufen.
		-- Nur wenn kein Cooldown laeuft und eine letzte Position bekannt ist.
		if not player and (self.call_cd or 0) <= 0 and self.last_known then
			self.call_cd = cfg("police_call_cooldown", 15)
			play_state_sound("police_call_sound", "ich_rufe_meine_kollegen",
				pos, self.female)
			local runner = self.target
			-- Eigenes (erloschenes) Ziel loesen, damit call_reinforcements
			-- den Rufer selbst miterwisst - er sucht an der Stelle weiter.
			self.target = nil
			local call_pos = self.last_known
			local called = TagAgitator.police.call_reinforcements(
				call_pos, nil, nil, self)
			-- Rufer selbst sucht an der Stelle weiter (ohne eigenen
			-- Suchpunkt-Anteil an der Verteilung).
			self.lost_timer = -ALARM_GRACE
			if runner and runner:is_player() then
				minetest.chat_send_player(runner:get_player_name(),
					minetest.colorize("#ff9900",
						S("Der Polizist ruft nach Verstaerkung!")))
			end
			minetest.log("action", ("[tag_agitator] Verstaerkung gerufen " ..
				"bei %s, %d Patrouille(n) brechen auf")
				:format(minetest.pos_to_string(call_pos, 1), called))
			self.search_repick = 0
			self.search_target = nil
			return
		end
		enter_patrol(self)
		return
	end
	if not player and (dist <= SEARCH_STAND_DIST or self.searching) then
		-- Suchpunkt erreicht: in kleinen Schleifen um die letzte
		-- bekannte Position suchen, bis die Suche aufgegeben wird
		-- (lost_timer >= CHASE_LOST_TIME -> Patrouille).
		self.searching = true
		self.stuck_timer = 0
		search_step(self, dtime)
		return
	end
	move_towards(self, target, cfg("police_chase_speed", 3.5), dtime)
	set_animation(self, "walk", WALK_SPEED_CHASE)
end

local function return_step(self, dtime)
	set_animation(self, "walk", WALK_SPEED_PATROL)
	local wp = self.waypoints and self.waypoints[self.waypoint_index]
	if not wp then
		enter_patrol(self)
		return
	end
	local d = move_towards(self, wp, cfg("police_patrol_speed", 2.0), dtime)
	if d < WAYPOINT_REACH_DIST or (self.stuck_timer or 0) > STUCK_SKIP_TIME then
		-- zurueck am Wegpunkt oder festhaengend: Patrouille fortsetzen
		enter_patrol(self)
	end
end

local function debug_step(self, dtime)
	self.debug_timer = (self.debug_timer or 0) + dtime
	if self.debug_timer < DEBUG_INTERVAL then
		return
	end
	self.debug_timer = 0
	local pos = self.object:get_pos()
	local yaw = self.object:get_yaw()
	local fov = math.rad(cfg("police_fov_deg", 140))
	local range = cfg("police_sight_range", 15)
	for _, offset in ipairs({ -fov / 2, fov / 2 }) do
		local dir_yaw = yaw + offset
		local dir = vector.new(-math.sin(dir_yaw), 0, math.cos(dir_yaw))
		minetest.add_particle({
			pos = vector.add(vector.add(pos, vector.new(0, 1.6, 0)),
				vector.multiply(dir, range)),
			velocity = vector.new(0, 0, 0),
			acceleration = vector.new(0, 0, 0),
			expirationtime = DEBUG_INTERVAL,
			size = 2,
			texture = "debug_particle.png",
		})
	end
end

local function on_step(self, dtime)
	local pos = self.object:get_pos()
	if not pos then
		return
	end

	-- Symbol in Reichweite? Polizist ruft den Maler (in jedem Zustand,
	-- auch auf der Verfolgungsjagd geht er daran vorbei).
	self.painter_timer = (self.painter_timer or 0) + dtime
	if self.painter_timer >= PAINTER_CHECK_INTERVAL then
		self.painter_timer = 0
		if TagAgitator.painter and TagAgitator.painter.summon_near
				and TagAgitator.painter.summon_near(pos) then
			play_state_sound("police_painter_sound", "ich_ruf_den_maler",
				pos, self.female)
		end
	end

	if (self.look_timer or 0) > 0 then
		-- Gehoerters Geraeusch: Blickrichtung hat Vorrang. Die Laufrichtung
		-- (inkl. Ausweichen) richtet move_towards; face_towards blockt dort
		-- solange der Timer laeuft.
		self.look_timer = self.look_timer - dtime
		if self.look_target
			and (self.state == STATE.PATROL or self.state == STATE.RETURN) then
			face_towards(self, self.look_target, dtime)
		end
	end

	-- Cooldown des Verstaekkungsrufs runterzaehlen.
	self.call_cd = math.max(0, (self.call_cd or 0) - dtime)

	if self.state == STATE.PATROL then
		patrol_step(self, dtime)
	elseif self.state == STATE.SUSPICIOUS then
		suspicious_step(self, dtime)
	elseif self.state == STATE.CHASE then
		chase_step(self, dtime)
	elseif self.state == STATE.RETURN then
		return_step(self, dtime)
	end

	if TagAgitator.config.debug then
		debug_step(self, dtime)
		self.status_timer = (self.status_timer or 0) + dtime
		if self.status_timer >= STATUS_INTERVAL then
			self.status_timer = 0
			local player = self.target
			minetest.log("action", ("[tag_agitator] Status: state=%s pos=%s yaw=%.2f " ..
				"ziel=%s sichtbar=%s distanz=%s"):format(
				tostring(self.state),
				pos and minetest.pos_to_string(pos, 1) or "?",
				self.object:get_yaw(),
				player and player:get_player_name() or "-",
				tostring(player ~= nil),
				player and ("%.1f"):format(TagAgitator.detection.distance(pos,
					player:get_pos())) or "-"))
		end
	end
end

local visual_properties = has_model and {
	physical = true,
	collide_with_objects = true,
	collisionbox = { -0.3, 0, -0.3, 0.3, 1.9, 0.3 },
	stepheight = 1.1,
	visual = "mesh",
	mesh = "police.b3d",
	textures = { "police_skin.png" },
	visual_size = { x = 0.9, y = 0.9 },
	hp_max = 20,
	static_save = false,
} or {
	physical = true,
	collide_with_objects = true,
	collisionbox = { -0.4, -0.4, -0.4, 0.4, 0.8, 0.4 },
	stepheight = 1.1,
	visual = "sprite",
	textures = { "police_front.png" },
	visual_size = { x = 1, y = 2 },
	hp_max = 20,
	static_save = false,
}

-- Weibliche Uniform-Variante (gleiche Uniform, anderes Haar/Gesicht).
local POLICE_TEXTURE_M = "police_skin.png"
local POLICE_TEXTURE_F = "police_skin_f.png"

minetest.register_entity("tag_agitator:police", {
	initial_properties = visual_properties,

	state = STATE.PATROL,
	waypoints = {},
	waypoint_index = 1,
	suspicion_timer = 0,
	lost_timer = 0,
	target = nil,
	last_known = nil,

	on_activate = function(self)
		self.object:set_acceleration(vector.new(0, -9.81, 0))
		self.object:set_velocity(vector.new(0, 0, 0))
		self.anim_name = nil
		self.anim_speed = nil
		set_animation(self, "stand", STAND_SPEED)
		TagAgitator.police.active[self.object] = true
		local pos = self.object:get_pos()
		minetest.log("action", ("[tag_agitator] Patrouille aktiviert bei %s " ..
			"(visual=%s, modell=%s, texturen=%d): %s"):format(
			pos and minetest.pos_to_string(pos, 1) or "?",
			tostring(visual_properties.visual), tostring(has_model),
			#(visual_properties.textures or {}),
			table.concat(visual_properties.textures or {}, ", ")))
	end,

	on_deactivate = function(self)
		TagAgitator.police.active[self.object] = nil
	end,

	on_step = on_step,

	-- Schlag eines Spielers (Issue #16): statt sofortiger Festnahme
	-- wird der Schlager selbst zum Polizisten (Cop-Modus in
	-- captured.lua: am Schlagort stehen bleiben, nur zuschauen und
	-- Kopf drehen, Dauer wie bisher +60 s, Ende nur nach Zeit).
	-- Der Widerstands-Sound bleibt. Gefangene Schlager sind wie
	-- bisher ausgeschlossen.
	on_punch = function(self, puncher)
		if puncher and puncher:is_player()
			and not (TagAgitator.captured
				and TagAgitator.captured.is_captured(puncher:get_player_name())) then
			play_state_sound("police_punch_sound", "wiederstand_staatsgewalt",
				self.object:get_pos(), self.female)
			if TagAgitator.captured and TagAgitator.captured.start then
				TagAgitator.captured.start(puncher, PUNCH_EXTRA_TIME, "cop")
			end
		end
	end,
})

-- extra_time: verlaengert die Absitzzeit des Gefangenzustands (Sekunden).
-- Verstaerkungs-/Alarm-Ruf: Patrouillen im Radius brechen auf und laufen
-- zur letzten bekannten Position ("aus allen Ecken"). Bereits Verfolgende
-- mit Sichtkontakt und Verhaftende werden nicht umgeleitet; der Rufer
-- selbst (falls im Radius) bleibt in CHASE und sucht dort weiter
-- (lost_timer = -ALARM_GRACE, siehe chase_step).
-- spread: jeder Gerufene bekommt einen eigenen Suchpunkt im Umkreis
-- (Winkel gleichmaessig ueber den Index verteilt, Abstand zufaellig),
-- damit sich die Patrouillen nicht auf einem Punkt sammeln, sondern
-- verstreut suchen. 0 = alle zur exakten Position (Maler-Alarm).
-- exclude: wird nicht gerufen (der Rufer selbst - er sucht weiter,
-- chase_step setzt seinen lost_timer); erst ohne ihn entscheidet sich,
-- ob ueberhaupt ANDERE Patrouillen im Radius sind und der Ruf eskalieren
-- muss (sonst war der Rufer immer "eine Patrouille im Radius" und es
-- kamen nie Kollegen an, beobachtet im Test 2026-12-18).
local function collect_candidates(pos, radius, exclude)
	local candidates = {}
	for _, obj in ipairs(minetest.get_objects_inside_radius(pos, radius)) do
		local ent = obj and obj:get_luaentity()
		if ent and ent ~= exclude and ent.name == "tag_agitator:police"
				and not (ent.state == STATE.CHASE and ent.target) then
			candidates[#candidates + 1] = ent
		end
	end
	return candidates
end

function TagAgitator.police.call_reinforcements(pos, radius, spread, exclude)
	if radius == nil then
		radius = cfg("police_reinforce_radius", 30)
	end
	if radius <= 0 then
		return 0, false
	end
	if spread == nil then
		spread = cfg("police_reinforce_spread", 10)
	end
	local candidates = collect_candidates(pos, radius, exclude)
	if #candidates == 0 and radius < ALARM_RADIUS then
		-- Keine andere Patrouille im Ruf-Radius: ohne Eskalation kaeme
		-- nie Verstärkung an. Ruf dann im Alarm-Radius erneut versuchen.
		candidates = collect_candidates(pos, ALARM_RADIUS, exclude)
		if #candidates > 0 then
			minetest.log("action", ("[tag_agitator] Verstaerkung: Ruf-Radius " ..
				"erweitert auf %d (keine Patrouille im Umkreis %d)")
				:format(ALARM_RADIUS, radius))
		end
	end
	local called, any_female = 0, false
	for index, ent in ipairs(candidates) do
		local anchor = pos
		if spread > 0 and #candidates > 1 then
			local angle = (index / #candidates) * 2 * math.pi
				+ math.random() * 0.5
			local r = spread * (0.3 + 0.7 * math.random())
			anchor = vector.add(pos, vector.new(
				math.cos(angle) * r, 0, math.sin(angle) * r))
		end
		set_state(ent, STATE.CHASE)
		ent.target = nil
		ent.last_known = vector.new(anchor.x, anchor.y, anchor.z)
		ent.lost_timer = -ALARM_GRACE
		ent.search_repick = 0
		ent.search_target = nil
		any_female = any_female or ent.female
		called = called + 1
	end
	return called, any_female
end

-- Alarm (z. B. Angriff auf den Maler): grosser Radius, alle Patrouillen
-- laufen gebuendelt zur Quelle (kein Verteilen).
function TagAgitator.police.alarm_at(pos)
	local called, any_female =
		TagAgitator.police.call_reinforcements(pos, ALARM_RADIUS, 0)
	if called > 0 then
		play_state_sound("police_chase_sound", "halt_stehen_bleiben", pos,
			any_female)
	end
	return called
end

function TagAgitator.police.arrest_player(player, extra_time)
	if not player or not player:is_player() then
		return false
	end
	if player:get_hp() <= 0 then
		return false
	end
	local name = player:get_player_name()
	if TagAgitator.captured and TagAgitator.captured.is_captured(name) then
		return false
	end
	minetest.chat_send_player(name,
		minetest.colorize("#ff5555", S("Verhaftet! Du wurdest von einer Patrouille gestellt.")))
	player:set_pos(TagAgitator.config.spawn_pos)
	player:set_hp(ARREST_MIN_HP)
	TagAgitator.hud.npc_alarm(player)
	if TagAgitator.captured and TagAgitator.captured.start then
		TagAgitator.captured.start(player, extra_time)
	end
	return true
end

-- Levelwechsel/-reset: alle Patrouillen verschwinden, die Buchhaltung
-- und die HUD-Alarme der Spieler muessen zurueck auf GRUEN (der Aufruf
-- erfolgt, nachdem agitator_core die Entities entfernt hat).
function TagAgitator.police.reset_chases()
	for name in pairs(chasers) do
		chasers[name] = nil
		local player = minetest.get_player_by_name(name)
		if player and not (TagAgitator.captured
				and TagAgitator.captured.is_captured(name)) then
			TagAgitator.hud.reset_alarm(player)
		end
	end
	-- Review PR #64 P2 (3. Review): Spieler-Cop-KIs atomar mit
	-- zuruecksetzen. start_level() ruft reset_chases() synchron, das
	-- release_all() erst im asynchronen Build-Callback - ohne diesen
	-- Abgleich jagt ein Spieler-Cop in dem Fenster mit unveraendertem
	-- Ziel weiter, ohne Registry-Eintrag und mit GRUEN-Alarm beim
	-- Opfer (Registrierung/ROT werden nur bei Zielwechsel erneuert).
	-- Guard fuer Lade-Reihenfolge und Gegenprobe gegen Alt-Code.
	if TagAgitator.captured and TagAgitator.captured.reset_cop_chases then
		TagAgitator.captured.reset_cop_chases()
	end
end

function TagAgitator.police.spawn(pos, waypoints)
	waypoints = waypoints or {}
	if #waypoints == 0 then
		minetest.log("warning", "[tag_agitator] spawn(): keine Wegpunkte uebergeben – " ..
			"Patrouille bleibt auf PATROL stehen.")
	end
	local obj = minetest.add_entity(pos, "tag_agitator:police")
	if not obj then
		minetest.log("error", "[tag_agitator] spawn(): Entity konnte nicht erzeugt werden.")
		return nil
	end
	local luaentity = obj:get_luaentity()
	luaentity.waypoints = waypoints
	luaentity.waypoint_index = 1
	-- Geschlecht 50/50: Polizistinnen tragen die _f-Skin-Variante.
	luaentity.female = math.random() < 0.5
	if has_model then
		obj:set_properties({ textures = { luaentity.female
			and POLICE_TEXTURE_F or POLICE_TEXTURE_M } })
	end
	minetest.log("action", ("[tag_agitator] Patrouille gespawnt bei %s (visual=%s, " ..
		"wegpunkte=%d, erster=%s, weiblich=%s)"):format(
		minetest.pos_to_string(pos), tostring(visual_properties.visual),
		#waypoints, waypoints[1] and minetest.pos_to_string(waypoints[1]) or "-",
		tostring(luaentity.female)))
	return obj
end
