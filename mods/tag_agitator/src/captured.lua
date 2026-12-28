-- TagAgitator – Gefangenenzustand
-- Wird ein Spieler von einer Patrouille geschnappt, wird er zum Passanten:
-- Passanten-Optik (person.b3d, traurige Textur), keine eigene Steuerung
-- (physics speed 0, die KI bewegt ihn mit set_pos durch die Strassen).
-- Er wird wieder Spieler, wenn die Absitzzeit abgelaufen ist oder er
-- an einem gespruehten Symbol vorbeikommt.
-- Cop-KI und Bewegungs-Helper ausgelagert nach cop_ai.lua
-- (Refactoring, Muster wie police_move/painter_path/wander.lua).

local S = minetest.get_translator("tag_agitator")
TagAgitator.captured = {}

-- Cop-KI und Bewegungs-Helper liegen in cop_ai.lua (laedt vor
-- dieser Datei in init.lua). Die Aliase halten die Aufrufstellen
-- in wander_step und start() unveraendert.
local cop_ai = TagAgitator.cop_ai
local ground_y_at = cop_ai.ground_y_at
local free_spot = cop_ai.free_spot
local pick_target = cop_ai.pick_target
local TARGET_TIMEOUT = cop_ai.TARGET_TIMEOUT

local CAPTURED_TIME_DEFAULT = 180
local SYMBOL_RADIUS_DEFAULT = 3.0
local WANDER_SPEED_DEFAULT = 1.2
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

-- Alle Spieler-Cop-KIs aus Verdacht/Verfolgung zuruecksetzen (Review
-- PR #64 P2, 3. Review): police.reset_chases() leert die gemeinsame
-- Registry und ruft diese Funktion auf, damit der Reset atomar ist -
-- sonst liefe ein Spieler-Cop im Levelstart-Fenster (bis release_all
-- im Build-Callback) mit altem Ziel ohne Registry-Eintrag und mit
-- GRUEN-Alarm weiter. Danach kann die KI das Opfer bei Sicht neu
-- akquirieren (Verdacht -> Verfolgung mit frischer Registrierung).
function TagAgitator.captured.reset_cop_chases()
	for _, st in pairs(captured) do
		if st.mode == "cop" and st.ai and st.ai.state ~= "patrol" then
			cop_ai.end_chase(st.ai)
		end
	end
end

function TagAgitator.captured.is_captured(name)
	return captured[name] ~= nil
end

-- Issue #84: Ist der Spieler ein Spieler-Polizist (Cop-Modus aus
-- Issue #16)? Nur der Cop-Modus loest die Schlag-Regel aus (Schlag
-- auf einen Spieler-Cop macht den Schlager selbst zum Cop), der
-- Passanten-Modus (Verhaftung) nicht.
function TagAgitator.captured.is_cop(name)
	local st = captured[name]
	return st ~= nil and st.mode == "cop"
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
		TagAgitator.hud.set_alarm(player, "cop")
		minetest.chat_send_player(name, minetest.colorize("#66aaff",
			S("Du bist jetzt Polizist! Keine eigene Bewegung – die Dienst-KI führt dich " ..
				"inkl. Blick, Springen bleibt möglich – Dienst endet in @1:@2 Minuten.",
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
	cop_ai.discard_state(st)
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
			cop_ai.discard_state(captured[name])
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
		cop_ai.discard_state(captured[name])
		captured[name] = { until_ts = until_ts,
			duration = math.max(1, until_ts - os.time()),
			check_acc = 0, hud_acc = 0, mode = mode }
		if mode == "cop" then
			apply_cop_look(player)
			TagAgitator.hud.set_alarm(player, "cop")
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
					cop_ai.ai_step(player, st, dtime)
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
					-- Bug PR #93: Capture-Alarm periodisch bestaetigen.
					-- Er wurde nur einmal bei Verhaftung/Start gesetzt
					-- und konnte von Cops ueberschrieben werden (siehe
					-- police_perception.visible_player). Damit gilt die
					-- Invariante "waehrend der Capture zeigt der Alarm
					-- den Capture-Zustand" ueber die ganze Absitzzeit.
					if st.mode == "cop" then
						TagAgitator.hud.set_alarm(player, "cop")
					else
						TagAgitator.hud.npc_alarm(player)
					end
				end
			end
		elseif now >= st.until_ts then
			-- Offline-Spieler mit abgelaufener Absitzzeit: Eintrag
			-- entfernen, sonst bliebe is_captured(name) dauerhaft true
			-- (Ghost-Zustand + Speicher-Leak, Issue #44). force_release
			-- vermerkt den Fall fuer den Rejoin (Spieler-Meta kann
			-- offline nicht geleert werden) - Muster wie in release_all.
			-- Review PR #64 P1 (Re-Review): Cop-KI vorher aufraeumen.
			cop_ai.discard_state(st)
			captured[name] = nil
			force_release[name] = true
		end
	end
	for _, r in ipairs(releases) do
		TagAgitator.captured.release(r.player, r.reason)
	end
end)
