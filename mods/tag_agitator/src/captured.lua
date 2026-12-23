-- TagAgitator – Gefangenenzustand
-- Wird ein Spieler von einer Patrouille geschnappt, wird er zum Passanten:
-- Passanten-Optik (person.b3d, traurige Textur), keine eigene Steuerung
-- (physics speed 0, die KI bewegt ihn mit set_pos durch die Strassen).
-- Er wird wieder Spieler, wenn die Absitzzeit abgelaufen ist oder er
-- an einem gespruehten Symbol vorbeikommt.

local S = minetest.get_translator("tag_agitator")
TagAgitator.captured = {}

local CAPTURED_TIME_DEFAULT = 180
local SYMBOL_RADIUS_DEFAULT = 3.0
local WANDER_SPEED_DEFAULT = 1.2
local WANDER_RADIUS = 8
local TARGET_TIMEOUT = 8
local CHECK_INTERVAL = 0.5

-- name -> { until_ts, target, target_age, check_acc, hud_acc }
local captured = {}
-- Namen von offline freigegebenen Spielern: deren Meta kann ohne
-- ObjectRef nicht geleert werden - reapply nimmt den Vermerk ab und
-- verhindert das Wieder-Einsperren beim Rejoin.
local force_release = {}

local PLAYER_MESH = "agitator_player.b3d"
-- Skin je nach gewaehltem Geschlecht (agitator.player_gender)
local PLAYER_TEXTURE_M = "agitator_player_hoodie.png"
local PLAYER_TEXTURE_F = "agitator_player_hoodie_f.png"
local PASSANT_MESH = "person.b3d"
local PASSANT_TEXTURES = {
	"agitator_person_sad_1.png",
	"agitator_person_sad_2.png",
	"agitator_person_sad_3.png",
	"agitator_person_sad_4.png",
	"agitator_person_sad_5.png",
}
local PASSANT_TEXTURES_F = {
	"agitator_person_sad_f_1.png",
	"agitator_person_sad_f_2.png",
	"agitator_person_sad_f_3.png",
	"agitator_person_sad_f_4.png",
	"agitator_person_sad_f_5.png",
}
-- Cop-Modus (Issue #16): Schlag auf einen Polizisten macht den Spieler
-- selbst zum Polizisten. Optik wie die NPC-Patrouillen (police.b3d +
-- police_skin), Alarmfarbe eigenstaendig zu GRUEN/ROT/NPC-Blau.
local COP_MESH = "police.b3d"
local COP_TEXTURE_M = "police_skin.png"
local COP_TEXTURE_F = "police_skin_f.png"
local COP_ALARM_COLOR = 0x66aaff
local COP_ALARM_TEXT = S("Cop - auf der Suche ...")

local function captured_time()
	local value = TagAgitator.config.captured_time
	if not value or value <= 0 then
		return CAPTURED_TIME_DEFAULT
	end
	return value
end

local function symbol_radius()
	local value = TagAgitator.config.captured_symbol_radius
	if not value or value <= 0 then
		return SYMBOL_RADIUS_DEFAULT
	end
	return value
end

local function wander_speed()
	local value = TagAgitator.config.captured_speed
	if not value or value <= 0 then
		return WANDER_SPEED_DEFAULT
	end
	return value
end

local function node_walkable(pos)
	local def = minetest.registered_nodes[minetest.get_node(pos).name]
	return (def and def.walkable) or false
end

-- Spieler-Anker-Hoehe auf der begehbaren Flaeche an (x, z), gesucht
-- ab einer Anker-Hoehe nach unten (max. GROUND_SEARCH_DEPTH Nodes).
-- Issue #27: Die Engine verankert die SPIELER-Position einen halben
-- Node unter den visuellen Fuessen (lightdebug 2026-12-21: stehender
-- Spieler auf vollem Bordstein-Node meldet Fuesse 0.50, Oberflaeche
-- ist 1.00 - visuelle Fuesse = Position + 0.5). Die alte Suche
-- lieferte die Oberflaechen-Hoehe als set_pos-Ziel - fuer Spieler
-- 0.5 Nodes zu hoch, die getarnte Figur schwebte sichtbar fuer
-- andere (Beobachter sehen +0.5 versetzt, der eigene Client faellt
-- nur fuer sich selbst). Rueckgabe nil = kein Boden im Fenster.
local GROUND_SEARCH_DEPTH = 32
local PLAYER_ANCHOR_OFFSET = 0.5

local function ground_y_at(anchor_y, x, z)
	local base = math.floor(anchor_y + 0.5)
	for fy = base, base - GROUND_SEARCH_DEPTH, -1 do
		if not node_walkable({ x = x, y = fy, z = z })
			and not node_walkable({ x = x, y = fy + 1, z = z })
			and node_walkable({ x = x, y = fy - 1, z = z }) then
			-- Oberflaeche = fy (Node-Decke); Spieler-Anker liegt
			-- einen halben Node darunter.
			return fy - PLAYER_ANCHOR_OFFSET
		end
	end
	return nil
end

-- Freie Stelle: Fuss und Kopf in Luft, Boden begehbar. Spieler stehen
-- auf der Node-Oberkante (pos.y = ganze Zahl), daher +0.5 runden.
local function free_spot(pos)
	local fx, fy, fz = math.floor(pos.x + 0.5), math.floor(pos.y + 0.5),
		math.floor(pos.z + 0.5)
	if node_walkable({ x = fx, y = fy, z = fz })
			or node_walkable({ x = fx, y = fy + 1, z = fz }) then
		return false
	end
	return node_walkable({ x = fx, y = fy - 1, z = fz })
end

local function pick_target(pos)
	for _ = 1, 8 do
		local angle = math.random() * math.pi * 2
		local dist = 3 + math.random() * (WANDER_RADIUS - 3)
		local cx = pos.x + math.cos(angle) * dist
		local cz = pos.z + math.sin(angle) * dist
		-- Kandidaten auf die begehbare Flaeche ziehen: ein haengender
		-- Server-Standort (Issue #27) darf keine haengenden Ziele
		-- erzeugen.
		local gy = ground_y_at(pos.y, cx, cz)
		if gy and free_spot({ x = cx, y = gy, z = cz }) then
			return vector.new(cx, gy, cz)
		end
	end
	return nil
end

local function near_symbol(pos)
	local storage = TagAgitator.graffiti and TagAgitator.graffiti.storage
	if not storage then
		return false
	end
	local radius = symbol_radius()
	for _, entry in pairs(storage) do
		if vector.distance(
				vector.new(entry.pos.x, entry.pos.y, entry.pos.z), pos) <= radius then
			return true
		end
	end
	return false
end

-- Weibliche Spieler bekommen weibliche Passanten-Skins (Fehlt die
-- f-Variante, greift der Fallback auf die Maenner-Skins).
local function apply_passant_look(player)
	local female = agitator and agitator.player_gender
		and agitator.player_gender(player) == "f"
	local list = female and PASSANT_TEXTURES_F or PASSANT_TEXTURES
	player:set_properties({
		visual = "mesh",
		mesh = PASSANT_MESH,
		textures = { list[math.random(#list)] },
		visual_size = { x = 0.9, y = 0.9 },
	})
	-- Properties-Wechsel baut den Beobachter-Client neu auf und
	-- verwirft den Animationszustand: serverseitig neu setzen (Issue #32).
	if agitator and agitator.reset_player_anim then
		agitator.reset_player_anim(player)
	end
end

local function apply_player_look(player)
	local female = agitator and agitator.player_gender
		and agitator.player_gender(player) == "f"
	player:set_properties({
		visual = "mesh",
		mesh = PLAYER_MESH,
		textures = { female and PLAYER_TEXTURE_F or PLAYER_TEXTURE_M },
		visual_size = { x = 0.9, y = 0.9 },
	})
	if agitator and agitator.reset_player_anim then
		agitator.reset_player_anim(player)
	end
end

-- Cop-Optik (Issue #16): gleiches Mesh/Skin-Schema wie die NPC-
-- Patrouillen (police.lua), visual_size wie Spieler/Passanten.
local function apply_cop_look(player)
	local female = agitator and agitator.player_gender
		and agitator.player_gender(player) == "f"
	player:set_properties({
		visual = "mesh",
		mesh = COP_MESH,
		textures = { female and COP_TEXTURE_F or COP_TEXTURE_M },
		visual_size = { x = 0.9, y = 0.9 },
	})
	if agitator and agitator.reset_player_anim then
		agitator.reset_player_anim(player)
	end
end

local function wander_step(player, st, dtime)
	local pos = player:get_pos()
	local flat_pos = vector.new(pos.x, 0, pos.z)
	local target = st.target
	if not target
			or (st.target_age or 0) > TARGET_TIMEOUT
			or vector.distance(
				vector.new(target.x, 0, target.z), flat_pos) < 0.6 then
		target = pick_target(pos)
		st.target = target
		st.target_age = 0
		if not target then
			return
		end
	end
	st.target_age = (st.target_age or 0) + dtime
	local dir = vector.subtract(
		vector.new(target.x, 0, target.z), flat_pos)
	if vector.length(dir) < 0.01 then
		return
	end
	dir = vector.normalize(dir)
	local step = wander_speed() * dtime
	local new = vector.add(flat_pos, vector.multiply(dir, step))
	-- Y auf die begehbare Flaeche ziehen statt pos.y zu pinnen
	-- (Issue #27): Eine einmal ueber den Boden abgewichene Server-
	-- Position blieb sonst bei jedem set_pos haengen - der Client
	-- korrigiert nur fuer sich selbst, andere Spieler sahen die
	-- getarnte Figur schweben.
	local gy = ground_y_at(pos.y, new.x, new.z)
	if not gy or not free_spot({ x = new.x, y = gy, z = new.z }) then
		st.target = nil
		return
	end
	new.y = gy
	player:set_pos(new)
	player:set_yaw(math.atan2(-dir.x, dir.z))
end

-- ---------------------------------------------------------------------------
-- Cop-KI (Issue #16, User-Entscheid): Im Cop-Modus uebernimmt die KI den
-- Spieler-Charakter wie ein NPC-Polizist - patrouilliert, erkennt Spieler
-- im Sichtkegel (Verdacht -> Verfolgung), verhaftet bei Kontakt und ruft
-- bei entkommenem Opfer Verstaerkung. Der besitzende Spieler schaut nur
-- zu (speed 0, Kamera frei). Bewegung wie bei der Passanten-Tarnung ueber
-- set_pos-Schritte auf begehbarem Boden (Anker-Hoehe Issue #27).
-- Vereinfacht gegenueber police.lua (keine Stuck-Erkennung, keine
-- Suchpunkt-Verteilung), dafuer direkte Wiederverwendung von detection,
-- arrest_player und call_reinforcements.
-- ---------------------------------------------------------------------------

local COP_ARREST_DIST = 1.5
local COP_SUSPICION_TIME = 1.5
local COP_SUSPICION_LOST = 2.0
local COP_CHASE_LOST = 5.0
local COP_GIVE_UP_DIST = 20
local COP_WAYPOINT_REACH = 1.0
local COP_SOUND_DIR = minetest.get_modpath("tag_agitator") .. "/sounds"

local function cop_cfg(key, default)
	local v = TagAgitator.config[key]
	return (v and v > 0) and v or default
end

local function cop_sound(name, pos)
	local f = io.open(COP_SOUND_DIR .. "/" .. name .. ".ogg", "rb")
	if not f then
		return
	end
	f:close()
	minetest.sound_play(name, {
		pos = pos, gain = 1.0, max_hear_distance = 25,
	}, false)
end

-- Sichtbares Opfer wie bei den NPC-Cops: naechster lebender, nicht
-- gefangener Spieler im Sichtkegel (Distanz/FOV/Sichtlinie via detection).
local function cop_visible_victim(player, ai)
	local pos = player:get_pos()
	local name = player:get_player_name()
	local best, best_dist = nil, nil
	for _, other in ipairs(minetest.get_connected_players()) do
		local oname = other:get_player_name()
		if oname ~= name and other:get_hp() > 0 and not captured[oname] then
			local opos = other:get_pos()
			if opos and TagAgitator.detection.can_see(pos, ai.yaw, opos, other) then
				local d = vector.distance(pos, opos)
				if not best or d < best_dist then
					best, best_dist = other, d
				end
			end
		end
	end
	return best
end

-- set_pos-Schritt auf begehbaren Boden, dreht den Charakter in
-- Laufrichtung. Rueckgabe: verbleibende Flachdistanz zum Ziel.
local function cop_move_towards(player, ai, target, speed, dtime)
	local pos = player:get_pos()
	local flat = vector.new(pos.x, 0, pos.z)
	local dir = vector.subtract(vector.new(target.x, 0, target.z), flat)
	local dist = vector.length(dir)
	if dist < 0.01 then
		return 0
	end
	dir = vector.normalize(dir)
	ai.yaw = math.atan2(-dir.x, dir.z)
	player:set_yaw(ai.yaw)
	local new = vector.add(flat, vector.multiply(dir, speed * dtime))
	local gy = ground_y_at(pos.y, new.x, new.z)
	if not gy or not free_spot({ x = new.x, y = gy, z = new.z }) then
		return dist
	end
	-- Review PR #64 P1/P2 (User-Entscheid "Springen fixen"): Die KI
	-- haelt die Hoehe, sobald der Spieler springt (Control), nach
	-- oben Bewegung hat (Velocity, erfasst den Absprung auch nach
	-- losgelassenem Jump-Knopf) oder spuerbar in der Luft ist. Nur am
	-- ruhenden Boden snappt sie auf die Oberflaeche - so wird der
	-- Absprung nicht mehr weggesnappt (Re-Review: Schwellwert allein
	-- griff erst ab 0.6 Nodes, der erste Physik-Schritt liegt bei
	-- ~0.585 darunter). In der Luft setzt die KI nur x/z (Koerper-
	-- nodes muessen frei sein) und laesst der Engine-Gravitation das
	-- y. Bewusst Abweichung vom Tarnungs-Template (snappt weiter).
	local ctrl = player:get_player_control()
	local vel = player:get_velocity()
	local airborne = (ctrl and ctrl.jump) or (vel and vel.y > 0.5)
		or pos.y > gy + 0.6
	if airborne then
		local fy = math.floor(pos.y + 0.5)
		if node_walkable({ x = new.x, y = fy, z = new.z })
				or node_walkable({ x = new.x, y = fy + 1, z = new.z }) then
			return dist
		end
		new.y = pos.y
	else
		new.y = gy
	end
	player:set_pos(new)
	return math.max(0, dist - speed * dtime)
end

-- Chase-Buchhaltung gegenueber der gemeinsamen Registry in police.lua
-- (Review PR #64 P2): Spieler-Cops melden sich wie NPC-Patrouillen an
-- und ab, damit der ROT-Alarm erst auf GRUEN geht, wenn die LETZTE
-- jagende Patrouille (NPC oder Spieler) aufgegeben hat. Guards halten
-- die Gegenprobe gegen Alt-Code ohne die oeffentliche API crash-frei.
local function cop_chase_register(ai, name)
	if TagAgitator.police and TagAgitator.police.chase_begin then
		TagAgitator.police.chase_begin(name)
		ai.chase_name = name
	end
end

local function cop_chase_unregister(ai)
	if ai.chase_name and TagAgitator.police
			and TagAgitator.police.chase_end then
		TagAgitator.police.chase_end(ai.chase_name)
	end
	ai.chase_name = nil
end

local function cop_is_chased(name)
	return TagAgitator.police and TagAgitator.police.is_chased
		and TagAgitator.police.is_chased(name) or false
end

-- Alarm eines Opfers zuruecksetzen, aber nur wenn keine andere
-- Patrouille (NPC oder Spieler-Cop) ihn noch jagt und er nicht selbst
-- gefangen ist (dann bleibt der Blau-Alarm von arrest_player stehen).
local function cop_reset_victim_alarm(name)
	local old = name and minetest.get_player_by_name(name)
	if old and not captured[name] and not cop_is_chased(name) then
		TagAgitator.hud.reset_alarm(old)
	end
end

-- Chase beenden wie end_chase bei NPC-Cops: eigene Registrierung
-- abmelden, Alarm des Opfers zuruecksetzen (Guard siehe oben) und in
-- die Patrouille zurueckkehren.
local function cop_end_chase(ai)
	cop_chase_unregister(ai)
	cop_reset_victim_alarm(ai.target_name)
	ai.state = "patrol"
	ai.target_name = nil
	ai.last_known = nil
end

-- Zielwechsel innerhalb Verdacht/Verfolgung wie bei NPC-Cops
-- (end_chase/add_chase, Review PR #64 P1): eigene Chase-Registrierung
-- am alten Opfer abmelden, dessen Alarm aufraeumen (Guard siehe oben),
-- Timer und letzte Position fuer das neue Opfer initialisieren.
-- Verhindert verwaiste Dauer-Alarme (GELB/ROT) bei frueheren Opfern.
local function cop_set_target(ai, player)
	local name = player:get_player_name()
	if ai.target_name == name then
		return
	end
	local old_name = ai.target_name
	cop_chase_unregister(ai)
	cop_reset_victim_alarm(old_name)
	ai.target_name = name
	ai.last_known = player:get_pos()
	ai.suspicion_timer = 0
	ai.lost_timer = 0
end

-- Cop-KI-Zustand aufraeumen, wenn der Gefangenen-Zustand verworfen
-- wird (Review PR #64 P1 Re-Review): Release, Offline-Expiry,
-- Release_all und Rejoin ersetzen/loeschen captured[name] - ohne
-- diesen Aufruf bliebe der ROT-Alarm des Opfers haengen und die
-- Chase-Buchhaltung liefen lassen. An JEDEM Verwerf-Pfad aufrufen.
local function cop_discard_state(st)
	if st and st.mode == "cop" and st.ai then
		cop_end_chase(st.ai)
	end
end

-- Alle Spieler-Cop-KIs aus Verdacht/Verfolgung zuruecksetzen (Review
-- PR #64 P2, 3. Review): police.reset_chases() leert die gemeinsame
-- Registry und ruft diese Funktion auf, damit der Reset atomar ist -
-- sonst liefe ein Spieler-Cop im Levelstart-Fenster (bis release_all
-- im Build-Callback) mit altem Ziel ohne Registry-Eintrag und mit
-- GRUEN-Alarm weiter. Danach kann die KI das Opfer bei Sicht neu
-- akquirieren (Verdacht -> Verfolgung mit frischer Registrierung).
function TagAgitator.captured.reset_cop_chases()
	for name, st in pairs(captured) do
		if st.mode == "cop" and st.ai and st.ai.state ~= "patrol" then
			cop_end_chase(st.ai)
		end
	end
end

local function cop_ai_step(player, st, dtime)
	local ai = st.ai
	if not ai then
		ai = {
			state = "patrol", yaw = player:get_look_horizontal() or 0,
			wp_index = 1, lost_timer = 0, suspicion_timer = 0,
			target_name = nil, last_known = nil, target = nil, target_age = 0,
		}
		st.ai = ai
		-- Patrouillenroute wie NPC-Cops, wenn ein Level laeuft.
		if agitator and agitator.level and agitator.level.running
				and agitator.current_level and agitator_mapgen
				and agitator_mapgen.patrol_route then
			ai.waypoints = agitator_mapgen.patrol_route(
				agitator.current_level, player:get_pos(), math.random(1000))
		end
	end
	local pos = player:get_pos()
	local victim = cop_visible_victim(player, ai)

	if ai.state == "patrol" then
		if victim then
			ai.state = "suspicious"
			cop_set_target(ai, victim)
			TagAgitator.hud.set_alarm(victim, S("GELB – Verdacht"), 0xffaa00)
			cop_sound("was_ist_da", pos)
			return
		end
		if ai.waypoints and #ai.waypoints > 0 then
			local target = ai.waypoints[ai.wp_index]
			if cop_move_towards(player, ai, target,
					cop_cfg("police_patrol_speed", 2.0), dtime) < COP_WAYPOINT_REACH then
				ai.wp_index = (ai.wp_index % #ai.waypoints) + 1
			end
		else
			-- Kein Level/keine Route: zufaellige Ziele wie beim Wandern.
			if not ai.target or (ai.target_age or 0) > TARGET_TIMEOUT
					or vector.distance(
						vector.new(ai.target.x, 0, ai.target.z),
						vector.new(pos.x, 0, pos.z)) < 0.6 then
				ai.target = pick_target(pos)
				ai.target_age = 0
			end
			ai.target_age = (ai.target_age or 0) + dtime
			if ai.target then
				cop_move_towards(player, ai, ai.target,
					cop_cfg("police_patrol_speed", 2.0), dtime)
			end
		end
	elseif ai.state == "suspicious" then
		if victim then
			-- Naechster Sichtbarer kann ein anderes Opfer sein: sauber
			-- wechseln (alter Alarm weg, Verdachtszeit neu starten).
			if ai.target_name ~= victim:get_player_name() then
				cop_set_target(ai, victim)
				TagAgitator.hud.set_alarm(victim, S("GELB – Verdacht"), 0xffaa00)
			end
			ai.suspicion_timer = ai.suspicion_timer + dtime
			ai.lost_timer = 0
			ai.last_known = victim:get_pos()
			local dir = vector.subtract(victim:get_pos(), pos)
			ai.yaw = math.atan2(-dir.x, dir.z)
			player:set_yaw(ai.yaw)
			if ai.suspicion_timer >= COP_SUSPICION_TIME then
				ai.state = "chase"
				ai.lost_timer = 0
				TagAgitator.hud.set_alarm(victim, S("ROT – Verfolgung!"), 0xff5555)
				cop_chase_register(ai, ai.target_name)
				cop_sound("halt_stehen_bleiben", pos)
			end
		else
			ai.lost_timer = ai.lost_timer + dtime
			if ai.lost_timer >= COP_SUSPICION_LOST then
				-- Nur Verdacht (keine Chase-Registrierung): Alarm
				-- aufraeumen, aber fremde Verfolger nicht stoeren.
				cop_reset_victim_alarm(ai.target_name)
				ai.state = "patrol"
				ai.target_name = nil
			end
		end
	else
		-- chase (Spiegelung von police.lua chase_step, ohne Stuck-
		-- Erkennung/Suchschleifen): sichtbares Opfer wird verfolgt,
		-- sonst der letzte bekannte Ort (kein Tracking durch Waende).
		local target_player = victim
		if target_player then
			if ai.target_name ~= target_player:get_player_name() then
				-- Wechsel wie NPC-add_chase: alte Registrierung abmelden
				-- und Alarm aufraeumen (cop_set_target), neues Opfer
				-- bekommt ROT und eine eigene Registrierung.
				cop_set_target(ai, target_player)
				TagAgitator.hud.set_alarm(target_player,
					S("ROT – Verfolgung!"), 0xff5555)
				cop_chase_register(ai, ai.target_name)
			end
			ai.lost_timer = 0
			ai.last_known = target_player:get_pos()
		else
			ai.lost_timer = ai.lost_timer + dtime
		end
		local target_pos = target_player and target_player:get_pos()
			or ai.last_known
		if not target_pos then
			cop_end_chase(ai)
			return
		end
		local dist = vector.distance(pos, target_pos)
		if target_player and dist < COP_ARREST_DIST then
			TagAgitator.police.arrest_player(target_player)
			cop_sound("wir_kriegen_dich", pos)
			cop_end_chase(ai)
			return
		end
		if (target_player and dist > COP_GIVE_UP_DIST)
				or (not target_player and ai.lost_timer >= COP_CHASE_LOST) then
			-- Wie NPC-Cops: Verstaerkung nur rufen, wenn das Opfer aus
			-- den Augen verloren wurde (nicht bei sichtbarer Distanz).
			if not target_player and ai.last_known and TagAgitator.police
					and TagAgitator.police.call_reinforcements then
				cop_sound("ich_rufe_meine_kollegen", pos)
				TagAgitator.police.call_reinforcements(ai.last_known)
			end
			cop_end_chase(ai)
			return
		end
		cop_move_towards(player, ai, target_pos,
			cop_cfg("police_chase_speed", 3.5), dtime)
	end
end

function TagAgitator.captured.is_captured(name)
	return captured[name] ~= nil
end

-- Interner Zustand fuer Debug/Tests (z. B. Absitzzeit vorspulen).
function TagAgitator.captured.debug_state(name)
	return captured[name]
end

-- extra_seconds: Verlaengerung der Absitzzeit (z. B. +60 fuer Widerstand
-- gegen einen Polizisten).
-- mode: "passant" (Default, Verhaftung) oder "cop" (Issue #16: Schlag
-- auf einen Polizisten macht den Spieler selbst zum Polizisten).
function TagAgitator.captured.start(player, extra_seconds, mode)
	if not player or not player:is_player() then
		return false
	end
	local name = player:get_player_name()
	if captured[name] then
		return false
	end
	mode = mode == "cop" and "cop" or "passant"
	if TagAgitator.graffiti and TagAgitator.graffiti.cancel_spray then
		TagAgitator.graffiti.cancel_spray(player)
	end
	force_release[name] = nil
	local duration = captured_time() + (extra_seconds or 0)
	local until_ts = os.time() + duration
	-- Dauer merken: der HUD-Balken muss auch bei verlaengerter
	-- Absitzzeit (z. B. +60 s Widerstand) richtig skalieren.
	captured[name] = { until_ts = until_ts, duration = duration,
		check_acc = 0, hud_acc = 0, mode = mode }
	player:get_meta():set_string("tag_agitator_captured", tostring(until_ts))
	player:get_meta():set_string("tag_agitator_captured_mode", mode)
	if mode == "cop" then
		apply_cop_look(player)
	else
		apply_passant_look(player)
	end
	-- Fuesse sofort auf die Spieler-Anker-Hoehe ziehen: Der Verhaftungs-
	-- Teleport (Level-Spawn, Node-Decke) steht fuer die Spieler-Kon-
	-- vention 0.5 Nodes ueber dem Boden - ohne Snap schwebte die Figur
	-- bis zum ersten Wanderschritt (Issue #27).
	local pos = player:get_pos()
	local gy = ground_y_at(pos.y, pos.x, pos.z)
	if gy and math.abs(gy - pos.y) > 0.01 then
		player:set_pos(vector.new(pos.x, gy, pos.z))
	end
	player:set_physics_override({ speed = 0 })
	if mode == "cop" then
		-- Issue #16: Start am Schlagort (kein Festnahme-Teleport,
		-- User-Entscheid); die Cop-KI uebernimmt ab dem naechsten
		-- Globalstep die Bewegung, der Spieler ist nur Zuschauer.
		TagAgitator.hud.set_alarm(player, COP_ALARM_TEXT, COP_ALARM_COLOR)
		minetest.chat_send_player(name, minetest.colorize("#66aaff",
			S("Du bist jetzt Polizist! Keine eigene Bewegung – die Dienst-KI führt dich inkl. Blick, Springen bleibt möglich – Dienst endet in @1:@2 Minuten.",
				math.floor(duration / 60),
				string.format("%02d", math.floor(duration % 60)))))
	else
		minetest.chat_send_player(name, minetest.colorize("#ff5555",
			S("Gefangen! Als Passant getarnt – frei in @1:@2 Minuten oder an einem Symbol vorbei.",
				math.floor(duration / 60), string.format("%02d", math.floor(duration % 60)))))
	end
	minetest.log("action", ("[tag_agitator] Spieler %s im Zustand %s bis %d")
		:format(name, mode, until_ts))
	return true
end

local RELEASE_TEXT = {
	time = S("Absitzzeit vorbei – du bist wieder du selbst."),
	symbol = S("Ein Symbol hat dich befreit! Du bist wieder Spieler."),
	reset = S("Neues Level – du bist wieder Spieler."),
}

function TagAgitator.captured.release(player, reason)
	if not player or not player:is_player() then
		return false
	end
	local name = player:get_player_name()
	local st = captured[name]
	if not st then
		return false
	end
	-- Review PR #64 P1 (Re-Review): Cop-KI aufraeumen, bevor der
	-- Zustand verworfen wird (Opfer-Alarm + Chase-Buchhaltung).
	cop_discard_state(st)
	captured[name] = nil
	force_release[name] = nil
	player:get_meta():set_string("tag_agitator_captured", "")
	player:get_meta():set_string("tag_agitator_captured_mode", "")
	apply_player_look(player)
	player:set_physics_override({ speed = 1.0 })
	TagAgitator.hud.hide_captured(player)
	TagAgitator.hud.reset_alarm(player)
	local text = RELEASE_TEXT[reason] or RELEASE_TEXT.time
	if st.mode == "cop" and reason == "time" then
		text = S("Dienst vorbei – du bist wieder du selbst.")
	end
	minetest.chat_send_player(name, minetest.colorize("#55ff55", text))
	minetest.log("action", ("[tag_agitator] Spieler %s wieder frei (%s)")
		:format(name, reason or "?"))
	return true
end

function TagAgitator.captured.release_all()
	local names = {}
	for name in pairs(captured) do
		names[#names + 1] = name
	end
	for _, name in ipairs(names) do
		local player = minetest.get_player_by_name(name)
		if player then
			TagAgitator.captured.release(player, "reset")
		else
			-- Review PR #64 P1 (Re-Review): Cop-KI vorher aufraeumen.
			cop_discard_state(captured[name])
			captured[name] = nil
			force_release[name] = true
		end
	end
end

-- Nach Rejoin: Meta haelt den Zustand fest (agitator_core ruft das im
-- on_joinplayer NACH seiner eigenen Spieler-Optik auf).
function TagAgitator.captured.reapply(player)
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	local raw = player:get_meta():get_string("tag_agitator_captured")
	if force_release[name] then
		force_release[name] = nil
		if raw ~= "" then
			player:get_meta():set_string("tag_agitator_captured", "")
			player:get_meta():set_string("tag_agitator_captured_mode", "")
		end
		return
	end
	local until_ts = tonumber(raw)
	if until_ts and os.time() < until_ts then
		-- Issue #16: der Modus ueberlebt den Rejoin ueber ein zweites
		-- Meta-Feld (Default "passant" fuer alte Eintraege).
		local mode = player:get_meta():get_string("tag_agitator_captured_mode")
		mode = mode == "cop" and "cop" or "passant"
		-- Review PR #64 P1 (Re-Review): alten Zustand (mit Cop-KI)
		-- aufraeumen, bevor er ersetzt wird - sonst bliebe der
		-- Opfer-Alarm aus der vorige Sitzung haengen.
		cop_discard_state(captured[name])
		captured[name] = { until_ts = until_ts,
			duration = math.max(1, until_ts - os.time()),
			check_acc = 0, hud_acc = 0, mode = mode }
		if mode == "cop" then
			apply_cop_look(player)
			TagAgitator.hud.set_alarm(player, COP_ALARM_TEXT, COP_ALARM_COLOR)
		else
			apply_passant_look(player)
			TagAgitator.hud.npc_alarm(player)
		end
		player:set_physics_override({ speed = 0 })
		minetest.log("action", ("[tag_agitator] Spieler %s nach Rejoin weiter im Zustand %s")
			:format(name, mode))
	elseif raw ~= "" then
		player:get_meta():set_string("tag_agitator_captured", "")
		player:get_meta():set_string("tag_agitator_captured_mode", "")
	end
end

minetest.register_globalstep(function(dtime)
	if next(captured) == nil then
		return
	end
	local now = os.time()
	local releases = {}
	for name, st in pairs(captured) do
		local player = minetest.get_player_by_name(name)
		if player then
			local reason
			st.check_acc = (st.check_acc or 0) + dtime
			if st.check_acc >= CHECK_INTERVAL then
				st.check_acc = 0
				-- Issue #16: der Cop-Modus endet nur nach Zeit (und
				-- Level-Reset), nicht an Symbolen (User-Entscheid).
				if st.mode ~= "cop" and near_symbol(player:get_pos()) then
					reason = "symbol"
				end
			end
			if not reason and now >= st.until_ts then
				reason = "time"
			end
			if reason then
				releases[#releases + 1] = { player = player, reason = reason }
			else
				-- Issue #16: im Cop-Modus uebernimmt die Cop-KI den
				-- Charakter (Patrouille/Jagd/Verhaftung), der Spieler
				-- schaut nur zu. Passanten-Tarnung wandert wie bisher.
				if st.mode == "cop" then
					cop_ai_step(player, st, dtime)
				else
					wander_step(player, st, dtime)
				end
				st.hud_acc = (st.hud_acc or 0) + dtime
				if st.hud_acc >= CHECK_INTERVAL then
					st.hud_acc = 0
					local remaining = math.max(0, st.until_ts - now)
					local fraction = math.max(0, math.min(1,
						remaining / (st.duration or captured_time())))
					local label
					if st.mode == "cop" then
						label = S("Dienst @1:@2",
							math.floor(remaining / 60),
							string.format("%02d", remaining % 60))
					else
						label = S("Gefangen @1:@2",
							math.floor(remaining / 60),
							string.format("%02d", remaining % 60))
					end
					TagAgitator.hud.show_captured(player, fraction, label)
				end
			end
		elseif now >= st.until_ts then
			-- Offline-Spieler mit abgelaufener Absitzzeit: Eintrag
			-- entfernen, sonst bliebe is_captured(name) dauerhaft true
			-- (Ghost-Zustand + Speicher-Leak, Issue #44). force_release
			-- vermerkt den Fall fuer den Rejoin (Spieler-Meta kann
			-- offline nicht geleert werden) - Muster wie in release_all.
			-- Review PR #64 P1 (Re-Review): Cop-KI vorher aufraeumen.
			cop_discard_state(st)
			captured[name] = nil
			force_release[name] = true
		end
	end
	for _, r in ipairs(releases) do
		TagAgitator.captured.release(r.player, r.reason)
	end
end)
