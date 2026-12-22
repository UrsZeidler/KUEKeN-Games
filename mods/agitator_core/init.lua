-- Agitator – Kern
-- Level-Zustandsmaschine: Level bauen, Spieler teleportieren, Polizei und
-- Passanten spawnen, Zeitlimit und Symbol-Ziel ueberwachen, HUD-Anzeige,
-- Sieg und Niederlage. Nutzt tag_agitator (Dose, Graffiti, Polizei) und
-- agitator_mapgen (Level-Inseln).

agitator = { level = {} }

agitator.current_level = nil
agitator.level.time_left = 0
agitator.level.symbols = 0
agitator.level.running = false
-- Ist die Tageszeit an ein Level gebunden? true ab dem Levelstart
-- (auch waehrend des asynchronen Baus) bis zur Lobby-Rueckkehr; nach
-- dem finalen Sieg bleibt sie bewusst gebunden (freies Weiterspruehen
-- im Levellicht). Ein Join darf die Zeit nur im ungebundenen Zustand
-- auf die Grundstellung stellen - 'not running' reicht dafuer NICHT
-- aus (Review PR #30, P1).
agitator.level.time_locked = false
-- Zaehler der Levelstarts: der Auto-Advance nach dem Sieg darf einen
-- zwischenzeitlich manuell gestarteten Level (/agitator start/restart)
-- nicht ueberschreiben, und der Bau-Guard in start_level verwirft
-- ueberholte asynchrone Levelbaeume (Issue #40).
agitator.level.start_seq = 0

local modpath = minetest.get_modpath("agitator_core")
local S = minetest.get_translator("agitator_core")

-- Tageszeit: 0.5 = Mittag (Engine-Skala 0..1). Die Zeit steht still
-- (time_speed = 0, siehe minetest.conf), damit das Blocklicht
-- konstant bleibt - sonst "zieht" das Licht unter dem konstanten
-- plain-Himmel scheinbar grundlos um (Issue #29). Level koennen ihre
-- eigene Tageszeit im Meta "! tageszeit" mitgeben.
agitator.DAY_TIME = 0.5

local function log(msg)
	minetest.log("action", "[agitator] " .. msg)
end

-- ---------------------------------------------------------------------------
-- HUD: Level-Zeile unter dem Alarm-Status (Eigenes text-Element pro Spieler).
-- ---------------------------------------------------------------------------

local LEVEL_HUD_COLOR = 0xffffff
local hud_state = {}

local function level_hud_def(text)
	return {
		type = "text",
		name = "agitator_level",
		position = { x = 0, y = 0 },
		offset = { x = 20, y = 44 },
		alignment = { x = 1, y = 1 },
		size = { x = 2, y = 2 },
		number = LEVEL_HUD_COLOR,
		text = text or "",
		z_index = 0,
	}
end

local function hud_for(player)
	local name = player:get_player_name()
	local st = hud_state[name]
	if not st then
		st = {}
		hud_state[name] = st
	end
	return st
end

local function update_hud(player)
	if not agitator.level.running then
		return
	end
	local cfg = agitator_mapgen.LEVELS[agitator.current_level]
	local minutes = math.floor(agitator.level.time_left / 60)
	local seconds = math.floor(agitator.level.time_left % 60)
	-- HUD-Texte uebersetzt der Client nicht (siehe tag_agitator/hud.lua):
	-- serverseitig in der Client-Sprache aufloesen.
	local name = player:get_player_name()
	local info = minetest.get_player_information(name)
	local lang = info and info.lang_code or ""
	local text = S("Level @1 | Symbole @2/@3 | Zeit @4:@5",
		agitator.current_level, agitator.level.symbols,
		cfg.required_symbols, minutes, string.format("%02d", seconds))
	if minetest.get_translated_string then
		text = minetest.get_translated_string(lang, text)
	end
	-- Text-Element bei Aenderung neu anlegen statt hud_change("text"):
	-- das aktualisierte die Anzeige im Spiel nicht zuverlaessig
	-- (Playtest 2026-12-18, Issue #38; Helper in tag_agitator/hud.lua).
	TagAgitator.hud.set_text(player, hud_for(player), "level",
		level_hud_def(text))
end

local function clear_hud(player)
	local name = player:get_player_name()
	local st = hud_state[name]
	if st and st.level_id then
		player:hud_remove(st.level_id)
	end
	hud_state[name] = nil
end

-- ---------------------------------------------------------------------------
-- Symbole zaehlen: place_graffiti wird wrappt (der Mod ruft es ueber die
-- Tabelle auf, daher greift der Wrapper auch fuer den Dosen-Use).
-- ---------------------------------------------------------------------------

local function in_level_area(pos)
	if not agitator.current_level then
		return false
	end
	local origin = agitator_mapgen.level_origin(agitator.current_level)
	-- Tatsaechliche Kartenmasse statt der LEVEL_SIZE-Konstante
	-- (Issue #49): bei abweichenden Kartenformaten waere die Pruefung
	-- gegen 128 sonst falsch.
	local w, h = agitator_mapgen.level_size(agitator.current_level)
	return pos.x >= origin.x and pos.x < origin.x + w
		and pos.z >= origin.z and pos.z < origin.z + h
end

-- Fuer Tests/Debug sichtbar (Muster wie agitator_mapgen.rng_for).
agitator.in_level_area = in_level_area

-- Bereits GEZAEHLTE Symbolpositionen (Key = pos_to_string): Basis fuer
-- den Mindestabstand und die Score-Buchhaltung beim Entfernen.
agitator.counted_symbols = {}

local function reset_counted_symbols()
	agitator.counted_symbols = {}
end

-- Symbol aus dem Level-Score nehmen (der Maler hat es uebertuencht).
-- Nur Symbole, die tatsaechlich gezaehlt wurden, senken den Score.
function agitator.remove_symbol(pos)
	local key = minetest.pos_to_string(pos)
	if not agitator.counted_symbols[key] then
		return
	end
	agitator.counted_symbols[key] = nil
	if agitator.level.running and in_level_area(pos)
			and agitator.level.symbols > 0 then
		agitator.level.symbols = agitator.level.symbols - 1
		log(("Symbol in Level %d entfernt (%d/%d)"):format(
			agitator.current_level, agitator.level.symbols,
			agitator_mapgen.LEVELS[agitator.current_level].required_symbols))
	end
end

-- Symbole, die zu nah an einem gezaehlten Symbol spruehten, zaehlen
-- nicht (Meta "! abstand" im Level-File). Decal und alle anderen
-- Effekte bleiben unberuehrt - nur der Score ignoriert sie.
local orig_place_graffiti = TagAgitator.graffiti.place_graffiti
TagAgitator.graffiti.place_graffiti = function(pos, dir, player_name)
	local ok = orig_place_graffiti(pos, dir, player_name)
	if ok and agitator.level.running and in_level_area(pos) then
		local abstand = agitator_mapgen.symbol_abstand(agitator.current_level)
		if abstand > 0 then
			for _, spos in pairs(agitator.counted_symbols) do
				if vector.distance(spos, pos) <= abstand then
					log(("Symbol in Level %d zu nah an einem gezaehlten " ..
						"(< %d Nodes) - nicht gezaehlt (%d/%d)"):format(
						agitator.current_level, abstand,
						agitator.level.symbols,
						agitator_mapgen.LEVELS[agitator.current_level].required_symbols))
					if player_name then
						minetest.chat_send_player(player_name,
							S("Symbol zu nah an einem gezaehlten Symbol " ..
							"(mindestens @1 Nodes Abstand) - es zaehlt nicht!",
							abstand))
					end
					return ok
				end
			end
		end
		agitator.counted_symbols[minetest.pos_to_string(pos)] =
			vector.new(pos.x, pos.y, pos.z)
		agitator.level.symbols = agitator.level.symbols + 1
		log(("Symbol in Level %d gezaehlt (%d/%d)"):format(
			agitator.current_level, agitator.level.symbols,
			agitator_mapgen.LEVELS[agitator.current_level].required_symbols))
	end
	return ok
end

-- Levelstart/-reset und /tag_agitator cleargraffiti raeumen die gezaehlten
-- Positionen UND den Score: Nach clear_all sind keine Symbole mehr auf der
-- Karte - bliebe der Zaehler auf dem alten Stand, zaehlten neu gespruehte
-- Symbole doppelt und loesten einen vorzeitigen Sieg aus (Issue #37).
-- Eine Verhaftung fasst die Liste bewusst NICHT an: der Score bleibt,
-- und die Zone um die alte Stelle bleibt gesperrt.
local orig_clear_all = TagAgitator.graffiti.clear_all
TagAgitator.graffiti.clear_all = function()
	reset_counted_symbols()
	agitator.level.symbols = 0
	return orig_clear_all()
end

-- ---------------------------------------------------------------------------
-- Level starten / beenden
-- ---------------------------------------------------------------------------

local function remove_old_level_entities(old_origin)
	if not old_origin then
		return
	end
	local center = vector.offset(old_origin, agitator_mapgen.LEVEL_SIZE / 2, 0,
		agitator_mapgen.LEVEL_SIZE / 2)
	for _, obj in ipairs(minetest.get_objects_inside_radius(center,
			agitator_mapgen.LEVEL_SIZE)) do
		local ent = obj and obj:get_luaentity()
		if ent and (ent.name == "tag_agitator:police"
				or ent.name == "agitator_npcs:passant"
				or ent.name == "tag_agitator:painter") then
			-- Maler-Buchhaltung: ohne clear_summon bliebe der Key
			-- fuer immer als "unterwegs" markiert.
			if ent.name == "tag_agitator:painter" and ent.key
				and TagAgitator.painter
				and TagAgitator.painter.clear_summon then
				TagAgitator.painter.clear_summon(ent.key)
			end
			obj:remove()
		end
	end
end

local function spawn_cops(level_index, cfg)
	local points = agitator_mapgen.cop_spawns(level_index)
	if #points == 0 then
		minetest.log("warning", ("[agitator] Level %d: keine Polizei-Spawnpunkte")
			:format(level_index))
		return 0
	end
	for i = 1, cfg.cops do
		local pos = points[(i - 1) % #points + 1]
		-- Route entlang der Strassen (Breitensuche ueber die Karte);
		-- nur wenn keine Route berechenbar ist, Quadrat als Fallback.
		local waypoints = agitator_mapgen.patrol_route(level_index, pos,
				i * 131 + 7)
		if not waypoints then
			local d = 12
			waypoints = {
				vector.offset(pos, d, 0, 0),
				vector.offset(pos, d, 0, d),
				vector.offset(pos, 0, 0, d),
				pos,
			}
		end
		TagAgitator.police.spawn(pos, waypoints)
	end
end

local function cancel_all_sprays()
	for _, player in ipairs(minetest.get_connected_players()) do
		TagAgitator.graffiti.cancel_spray(player)
	end
end

function agitator.start_level(level_index)
	if not agitator_mapgen.LEVELS[level_index] then
		return false, "Unbekanntes Level: " .. tostring(level_index)
	end
	cancel_all_sprays()
	agitator.level.start_seq = agitator.level.start_seq + 1

	local old_origin = agitator.current_level
		and agitator_mapgen.level_origin(agitator.current_level) or nil
	remove_old_level_entities(old_origin)
	-- Jagende Patrouillen sind mit den Entities weg: Verfolgungs-
	-- Buchhaltung und HUD-Alarme zuruecksetzen (haengende ROT-Anzeige).
	if TagAgitator.police and TagAgitator.police.reset_chases then
		TagAgitator.police.reset_chases()
	end
	TagAgitator.graffiti.clear_all()

	agitator.current_level = level_index
	agitator.level.symbols = 0
	agitator.level.running = false

	local cfg = agitator_mapgen.LEVELS[level_index]
	-- Tageszeit des Levels setzen (Issue #29): Das Blocklicht wird
	-- damit Level-abhaengig - ein Nachtlevel bekommt sein Licht aus
	-- Laternen und erleuchteten Fenstern. Zeit steht still
	-- (time_speed = 0), sie bleibt bis zur Lobby-Rueckkehr. Ab hier
	-- ist die Zeit an das Level gebunden - auch waehrend des
	-- asynchronen Baus darf kein Join sie zuruecksetzen.
	agitator.level.time_locked = true
	if cfg.tageszeit then
		minetest.set_timeofday(cfg.tageszeit)
	end
	-- Guard gegen ueberholte Baeume (Issue #40): Hat seit diesem Start
	-- ein neuerer start_level begonnen (start_seq erhoeht sich), verwirft
	-- der Mapgen-Callback diesen Bau komplett - last write wins, wie
	-- beim Auto-Advance-Schutz. Ohne Guard wuerden bei zwei Starts im
	-- Bau-Fenster beide on_done laufen: doppelte Cops/Passanten,
	-- doppelte Teleports und Entities zweier Level gleichzeitig.
	local build_seq = agitator.level.start_seq
	agitator_mapgen.build_level(level_index, function(spawn)
		agitator.level.spawn_pos = spawn
		TagAgitator.config.spawn_pos = spawn
		if TagAgitator.captured then
			TagAgitator.captured.release_all()
		end
		agitator.level.time_left = cfg.time_limit
		agitator.level.running = true

		for _, player in ipairs(minetest.get_connected_players()) do
			player:set_pos(spawn)
			player:set_hp(20)
			if not player:get_inventory():contains_item("main",
					"tag_agitator:spray_can") then
				player:get_inventory():add_item("main", "tag_agitator:spray_can")
			end
			update_hud(player)
		end

		spawn_cops(level_index, cfg)
		agitator_npcs.spawn_civilians(level_index, cfg.civilians)

		minetest.chat_send_all(minetest.colorize("#55ff55",
			S("Level @1: Spruehe @2 Symbole in @3:@4 Minuten!",
				level_index, cfg.required_symbols,
				math.floor(cfg.time_limit / 60),
				string.format("%02d", cfg.time_limit % 60))))

		-- Fuer wie viele Spieler die Karte ausgelegt ist (spieler_min/max)
		local players = #minetest.get_connected_players()
		if cfg.players_max > 0 then
			minetest.chat_send_all(minetest.colorize("#ffff88",
				S("Karte fuer @1 bis @2 Spieler ausgelegt.",
					cfg.players_min, cfg.players_max)))
		else
			minetest.chat_send_all(minetest.colorize("#ffff88",
				S("Karte fuer mindestens @1 Spieler ausgelegt.",
					cfg.players_min)))
		end
		if players < cfg.players_min then
			minetest.chat_send_all(minetest.colorize("#ff9900",
				S("Nur @1 Spieler anwesend - Karte ist fuer mindestens @2 ausgelegt.",
					players, cfg.players_min)))
		elseif cfg.players_max > 0 and players > cfg.players_max then
			minetest.chat_send_all(minetest.colorize("#ff9900",
				S("@1 Spieler anwesend - Karte ist fuer hoechstens @2 ausgelegt.",
					players, cfg.players_max)))
		end

		log(("Level %d gestartet, Spawn %s"):format(level_index,
			minetest.pos_to_string(spawn)))
	end, function()
		return agitator.level.start_seq == build_seq
	end)
	return true
end

-- Sieg-Jingle: zufaelliger Theme-Song aus den menu/-Songs. Luanti laedt
-- Mod-Sounds nur aus sounds/ des Mods, deshalb liegen Kopien dort
-- (win_theme, win_theme_1, win_theme_2).
local win_sound_candidates = {}
for i, base in ipairs({ "win_theme", "win_theme_1", "win_theme_2" }) do
	local path = modpath .. "/sounds/" .. base .. ".ogg"
	local file = io.open(path, "rb")
	if file then
		file:close()
		win_sound_candidates[#win_sound_candidates + 1] = base
	end
end

local function play_win_sound()
	if #win_sound_candidates == 0 then
		return
	end
	local name = win_sound_candidates[math.random(#win_sound_candidates)]
	minetest.sound_play(name, { gain = 0.7 }, true)
end

local function cleanup_level(return_to_lobby)
	cancel_all_sprays()
	local origin = agitator.current_level
		and agitator_mapgen.level_origin(agitator.current_level) or nil
	remove_old_level_entities(origin)
	if TagAgitator.police and TagAgitator.police.reset_chases then
		TagAgitator.police.reset_chases()
	end
	if TagAgitator.captured then
		TagAgitator.captured.release_all()
	end
	for _, player in ipairs(minetest.get_connected_players()) do
		TagAgitator.hud.reset_alarm(player)
		if return_to_lobby then
			player:set_pos(agitator_mapgen.lobby_spawn())
			player:set_hp(20)
		end
	end
	if return_to_lobby then
		-- Lobby ist neutral-hell; ein evtl. dunkles Level hat damit
		-- ausgedient. Bindung loesen, damit Joins danach wieder die
		-- Grundstellung sichern duerfen.
		agitator.level.time_locked = false
		minetest.set_timeofday(agitator.DAY_TIME)
	end
end

function agitator.win_level()
	agitator.level.running = false
	local level_index = agitator.current_level
	for _, player in ipairs(minetest.get_connected_players()) do
		clear_hud(player)
	end
	play_win_sound()
	if level_index >= #agitator_mapgen.LEVELS then
		-- Finaler Sieg: die Stadt gehoert den Spielern. Polizei und
		-- Passanten verschwinden, gefangene Spieler werden frei -
		-- nach dem Sieg gibt es keine Verhaftungen und keine Maler
		-- mehr, weiteres Spruehen ist risikofrei.
		cleanup_level(false)
		minetest.chat_send_all(minetest.colorize("#55ff55",
			S("Alle Level geschafft! Die Stadt ist voller Symbole. Sieg!")))
		log("Sieg: alle Level geschafft")
		return
	end
	cleanup_level(true)
	minetest.chat_send_all(minetest.colorize("#55ff55",
		S("Level @1 geschafft! Weiter geht's ...", level_index)))
	local seq = agitator.level.start_seq
	minetest.after(4, function()
		-- Zwischenzeitlich manuell gestartet (restart/start)? Dann
		-- nicht automatisch in das naechste Level ueberschreiben.
		if agitator.level.start_seq ~= seq then
			return
		end
		agitator.start_level(level_index + 1)
	end)
end

function agitator.lose_level(reason)
	agitator.level.running = false
	cleanup_level(true)
	for _, player in ipairs(minetest.get_connected_players()) do
		clear_hud(player)
		minetest.chat_send_player(player:get_player_name(),
			minetest.colorize("#ff5555",
				S("Level verloren: @1 – Nochmal mit /agitator restart", reason)))
	end
	log("Level verloren: " .. reason)
end

-- ---------------------------------------------------------------------------
-- Timer-Globalstep
-- ---------------------------------------------------------------------------

local hud_timer = 0

minetest.register_globalstep(function(dtime)
	-- Auffangnetz (immer aktiv, Issue #39): wer unter y = -20 faellt
	-- (Voids, uebersprungener Lobby-Rand), landet wieder auf festem
	-- Boden - im laufenden Level am Level-Spawn, sonst auf der Lobby.
	for _, player in ipairs(minetest.get_connected_players()) do
		local ppos = player:get_pos()
		if ppos and ppos.y < -20 then
			if agitator.level.running and agitator.level.spawn_pos then
				player:set_pos(agitator.level.spawn_pos)
			else
				player:set_pos(agitator_mapgen.lobby_spawn())
			end
			player:set_hp(20)
		end
	end
	if not agitator.level.running then
		return
	end
	agitator.level.time_left = agitator.level.time_left - dtime
	if agitator.level.time_left <= 0 then
		agitator.level.time_left = 0
		agitator.lose_level(S("Zeit abgelaufen"))
		return
	end

	local cfg = agitator_mapgen.LEVELS[agitator.current_level]
	if agitator.level.symbols >= cfg.required_symbols then
		agitator.win_level()
		return
	end

	hud_timer = hud_timer - dtime
	if hud_timer <= 0 then
		hud_timer = 1.0
		for _, player in ipairs(minetest.get_connected_players()) do
			update_hud(player)
		end
	end
end)

-- ---------------------------------------------------------------------------
-- Spieler-Verwaltung: Dose geben, Himmel/Atmosphaere, HUD neu aufbauen
-- ---------------------------------------------------------------------------

-- Lobby: vor dem Levelstart sammeln sich alle Spieler auf der Lobby-
-- Plattform (Singlenode hat sonst keinen Boden). Laeuft bereits ein
-- Level, landen Neulinge direkt am Level-Spawn.
local function place_newcomer(player)
	if agitator.level.running and agitator.level.spawn_pos then
		player:set_pos(agitator.level.spawn_pos)
	else
		player:set_pos(agitator_mapgen.lobby_spawn())
	end
	player:set_hp(20)
end

minetest.register_on_newplayer(function(player)
	player:get_inventory():add_item("main", "tag_agitator:spray_can")
	place_newcomer(player)
end)

-- Geschlecht des Charakters: beim ersten Join per Formspec waehlen,
-- danach in der Spieler-Meta gespeichert ("m"/"f", Default "m").
function agitator.player_gender(player)
	if not player or not player:is_player() then
		return "m"
	end
	return player:get_meta():get_string("agitator_gender") == "f"
		and "f" or "m"
end

-- Formspec-Texte: label[]-Elemente uebersetzt der Client nicht (nur
-- button/checkbox/dropdown, siehe guiFormSpecMenu.cpp parseLabel),
-- deshalb server-seitig in der vom Client gemeldeten Sprache
-- uebersetzen (get_translated_string + get_player_information).
function agitator.client_lang(name)
	local info = minetest.get_player_information(name)
	return info and info.lang_code or ""
end

local function fs_text(name, str)
	return minetest.get_translated_string(agitator.client_lang(name), str)
end

local function apply_player_visual(player, gender)
	player:set_properties({
		visual = "mesh",
		mesh = "agitator_player.b3d",
		textures = { gender == "f"
			and "agitator_player_hoodie_f.png"
			or "agitator_player_hoodie.png" },
		visual_size = { x = 0.9, y = 0.9 },
	})
end

-- Serverseitige Spieler-Animation (Issue #32): set_local_animation
-- wirkt nur auf den Client des Spielers selbst, Beobachter brauchen
-- player:set_animation (wie bei den NPCs). Frame-Layout wie person.b3d:
-- stehen 0..24, laufen 24..72.
local PLAYER_ANIM_STAND = { x = 0, y = 24 }
local PLAYER_ANIM_WALK = { x = 24, y = 72 }
local PLAYER_ANIM_SPEED = 30
local player_anim_state = {}
local player_anim_pos = {}

-- Animationszustand neu setzen: nach jedem set_properties-Wechsel
-- (Tarnung, Rueckverwandlung, Geschlechtswahl), da der Beobachter-
-- Client den Szenenknoten dabei neu aufbaut.
function agitator.reset_player_anim(player)
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	player_anim_state[name] = "stand"
	player_anim_pos[name] = player:get_pos()
	player:set_animation(PLAYER_ANIM_STAND, PLAYER_ANIM_SPEED, 0.2, true)
end

local anim_timer = 0
minetest.register_globalstep(function(dtime)
	anim_timer = anim_timer + dtime
	if anim_timer < 0.2 then
		return
	end
	anim_timer = 0
	for _, player in ipairs(minetest.get_connected_players()) do
		local name = player:get_player_name()
		local v = player:get_velocity()
		local moving = v and (v.x * v.x + v.z * v.z) > 0.25
		-- set_pos-Bewegung (Captured-KI wandert Gefangene per set_pos)
		-- meldet keine Geschwindigkeit: das Positionsdelta seit dem
		-- letzten Tick erkennt sie. Grosse Spruenge (Teleport, Spawn)
		-- zaehlen nicht als Laufen (Issue #32).
		local pos = player:get_pos()
		local last = player_anim_pos[name]
		player_anim_pos[name] = pos
		if not moving and pos and last then
			local dx, dz = pos.x - last.x, pos.z - last.z
			local d2 = dx * dx + dz * dz
			moving = d2 > 0.01 and d2 < 16
		end
		local state = moving and "walk" or "stand"
		if player_anim_state[name] ~= state then
			player_anim_state[name] = state
			player:set_animation(
				state == "walk" and PLAYER_ANIM_WALK or PLAYER_ANIM_STAND,
				PLAYER_ANIM_SPEED, 0.2, true)
		end
	end
end)

minetest.register_on_leaveplayer(function(player)
	local name = player:get_player_name()
	player_anim_state[name] = nil
	player_anim_pos[name] = nil
end)

local function show_gender_formspec(name)
	local t = function(s) return fs_text(name, s) end
	minetest.show_formspec(name, "agitator:gender",
		"size[7,3.5]" ..
		"label[0.5,0.5;" .. t(S("Willkommen in der Stadt!")) .. "]" ..
		"label[0.5,1;" .. t(S("Waehle deinen Charakter:")) .. "]" ..
		"button[0.5,2;2.5,1;male;" .. t(S("Maennlich")) .. "]" ..
		"button[3.5,2;2.5,1;female;" .. t(S("Weiblich")) .. "]")
end

minetest.register_on_player_receive_fields(function(player, formname, fields)
	if formname ~= "agitator:gender" then
		return false
	end
	local gender
	if fields.male then
		gender = "m"
	elseif fields.female then
		gender = "f"
	end
	if not gender or not player or not player:is_player() then
		return true
	end
	local name = player:get_player_name()
	player:get_meta():set_string("agitator_gender", gender)
	-- Gefangene behalten ihre Passanten-Tarnung (Meta wird trotzdem
	-- gesetzt, die naechste Tarnung nutzt das neue Geschlecht).
	if not (TagAgitator.captured
			and TagAgitator.captured.is_captured(name)) then
		apply_player_visual(player, gender)
		agitator.reset_player_anim(player)
	end
	minetest.chat_send_player(name, gender == "f"
		and S("Charakter: weiblich.") or S("Charakter: maennlich."))
	-- Dialog nach der Wahl schliessen: die Engine schliesst Formspecs
	-- bei Button-Klicks nicht von selbst (der Spieler musste sonst
	-- neben das Fenster klicken, damit es verschwindet).
	if minetest.close_formspec then
		minetest.close_formspec(name, "agitator:gender")
	end
	-- Erstanmeldung im Server-Betrieb: direkt nach der Charakter-Wahl das
	-- Level-Menue anbieten, wenn der Spieler starten darf und kein Level
	-- laeuft (der Join-Handler hat es wegen des Gender-Dialogs geskippt).
	if minetest.check_player_privs
		and minetest.check_player_privs(name, { server = true })
		and not agitator.level.running then
		agitator.show_level_menu(name)
	end
	return true
end)

minetest.register_on_joinplayer(function(player)
	player:set_sky({
		base_color = "#3a3f4a",
		type = "plain",
		clouds = false,
	})
	player:set_clouds({ density = 0 })
	player:set_moon({ visible = false })
	player:set_sun({ visible = true, sunrise_visible = false })
	player:set_stars({ visible = false })
	-- Speed steuert ausschliesslich sprint.lua (Sprint-Multiplikator bzw.
	-- 1.0): ein hier gesetzter Basis-Speed wuerde im naechsten Globalstep
	-- vom Sprint-Modul ueberschrieben (toter Code).
	-- Spieler-Figur: Mesh-Charakter im gewaehlten Geschlecht
	-- (singlenode hat kein player_api; person.b3d-Layout: stehen
	-- 0..24, laufen 24..72). set_local_animation animiert nur den
	-- eigenen Client, Beobachter bekommen die serverseitige Animation
	-- aus dem Globalstep oben (Issue #32).
	apply_player_visual(player, agitator.player_gender(player))
	player:set_local_animation(
		{ x = 0, y = 24 },
		{ x = 24, y = 72 },
		{ x = 24, y = 72 },
		{ x = 24, y = 72 },
		30)
	agitator.reset_player_anim(player)
	-- Gefangenenzustand nach Rejoin wiederherstellen (nach unserer Optik,
	-- sonst wuerde diese die Passanten-Tarnung ueberschreiben).
	if TagAgitator.captured then
		TagAgitator.captured.reapply(player)
	end
	-- Noch kein Geschlecht gewaehlt? Auswahl beim ersten Join anzeigen.
	local name = player:get_player_name()
	if player:get_meta():get_string("agitator_gender") == "" then
		minetest.after(1, function()
			local p = minetest.get_player_by_name(name)
			if p and p:get_meta():get_string("agitator_gender") == "" then
				show_gender_formspec(name)
			end
		end)
	end
	-- Server-Betrieb: Wer Level starten darf (Privileg server), bekommt
	-- das Level-Menue beim Join automatisch angezeigt, solange kein Level
	-- laeuft - das Eintippen von /agitator entfaellt. Erst nach der
	-- Charakter-Wahl, sonst wuerde das Menue den Gender-Dialog
	-- ueberschreiben (Erstanmeldung verkettet im Feld-Handler).
	if minetest.check_player_privs
		and minetest.check_player_privs(name, { server = true })
		and player:get_meta():get_string("agitator_gender") ~= ""
		and not agitator.level.running then
		minetest.after(1.5, function()
			local p = minetest.get_player_by_name(name)
			if p and not agitator.level.running
				and minetest.check_player_privs(name, { server = true }) then
				agitator.show_level_menu(name)
			end
		end)
	end
	-- Tageszeit-Grundstellung nur im UNGEBUNDENEN Zustand sichern
	-- (kein Level gebaut/gestartet, Lobby nach Win/Lose). 'not
	-- running' allein reicht nicht: waehrend des asynchronen
	-- Levelbaus und nach dem finalen Sieg ist running ebenfalls
	-- false, die Level-Zeit darf dann aber nicht ueberschrieben
	-- werden (Review PR #30, P1).
	if not agitator.level.time_locked then
		minetest.set_timeofday(agitator.DAY_TIME)
	end
	-- Level-Zeile beim Join anlegen, falls noch keine existiert (leer;
	-- update_hud fuellt sie bei laufendem Level) - wie bisher.
	local lst = hud_for(player)
	if not lst.level_id then
		TagAgitator.hud.set_text(player, lst, "level", level_hud_def(""))
	end
	-- Dose nachreichen, wenn sie verloren ging (gedroppt/despawnt):
	-- ohne Dose kann der Spieler bis zum naechsten Levelstart nicht
	-- mitsprühen (Issue #45). contains_item verhindert Duplikate.
	if not player:get_inventory():contains_item("main", "tag_agitator:spray_can") then
		player:get_inventory():add_item("main", "tag_agitator:spray_can")
	end
	if agitator.level.running then
		update_hud(player)
		-- Rejoiner mitten im Level (Issue #39): Liegt die gespeicherte
		-- Position ausserhalb der Level-Area (Lobby, altes Level,
		-- Voids), waere der Spieler ohne Teleport vom Level
		-- abgeschnitten - die Level liegen 300 Nodes auseinander.
		local ppos = player:get_pos()
		if ppos and (not in_level_area(ppos)
				or ppos.y < agitator_mapgen.GROUND_Y) then
			player:set_pos(agitator.level.spawn_pos
				or agitator_mapgen.lobby_spawn())
			player:set_hp(20)
		end
	else
		-- Kein Level aktiv: gespeicherte Position koennte im Leeren
		-- liegen (Level abgelaufen, Server-Neustart) -> auf die Lobby.
		if player:get_pos().y < agitator_mapgen.GROUND_Y + 1 then
			player:set_pos(agitator_mapgen.lobby_spawn())
			player:set_hp(20)
		end
	end
end)

minetest.register_on_leaveplayer(function(player)
	clear_hud(player)
end)

-- ---------------------------------------------------------------------------
-- Level-Menue: Formspec mit Levelauswahl, Meta-Infos und Minimap
-- ---------------------------------------------------------------------------

local menu_sel = {}

-- Klartext-Label zur Level-Tageszeit (Engine-Skala 0..1,
-- Sonnenauf-/untergang um 0.25/0.75).
local function level_tageszeit_label(cfg)
	local t = cfg.tageszeit or 0.5
	if t < 0.2 or t >= 0.8 then
		return S("Nacht")
	elseif t < 0.3 or t >= 0.7 then
		return S("Daemmerung")
	end
	return S("Tag")
end

local function level_players_label(cfg)
	if cfg.players_max > 0 then
		return S("Karte fuer @1 bis @2 Spieler ausgelegt.",
			cfg.players_min, cfg.players_max)
	end
	return S("Karte fuer mindestens @1 Spieler ausgelegt.",
		cfg.players_min)
end

function agitator.show_level_menu(name)
	local count = #agitator_mapgen.LEVELS
	if count == 0 then
		return false
	end
	local sel = menu_sel[name] or agitator.current_level or 1
	if sel < 1 or sel > count then
		sel = 1
	end
	menu_sel[name] = sel
	local cfg = agitator_mapgen.LEVELS[sel]

	local items = {}
	for i = 1, count do
		-- Absichtlich ohne S(): der Client sendet den Item-Text ohne
		-- Uebersetzung zurueck, Markup wuerde die Auswahl unlesbar machen.
		-- "Level 1" ist in beiden Sprachen identisch.
		items[#items + 1] = "Level " .. i
	end

	local t = function(s) return fs_text(name, s) end
	local fs = {
		"size[11,8]",
		"label[0.5,0.5;" .. t(S("Level auswaehlen:")) .. "]",
		"dropdown[0.5,1;3,1;level_sel;"
			.. table.concat(items, ",") .. ";" .. sel .. "]",
		"label[0.5,2.3;" .. t(S("Zeit: @1", string.format("%d:%02d",
			math.floor(cfg.time_limit / 60), cfg.time_limit % 60))) .. "]",
		"label[0.5,2.9;" .. t(S("Symbole: @1", cfg.required_symbols)) .. "]",
		"label[0.5,3.5;" .. t(S("Cops: @1", cfg.cops)) .. "]",
		"label[0.5,4.1;" .. t(S("Passanten: @1", cfg.civilians)) .. "]",
		"label[0.5,4.7;" .. t(level_players_label(cfg)) .. "]",
		"label[0.5,5.3;" .. t(S("Tageszeit: @1", level_tageszeit_label(cfg))) .. "]",
		"button[0.5,6.2;3,1;start;" .. t(S("Starten")) .. "]",
	}
	local mm = agitator_mapgen.minimap_texture(sel)
	if mm then
		fs[#fs + 1] = "image[4,1;6.5,6.5;" .. mm .. "]"
	end
	minetest.show_formspec(name, "agitator:levels", table.concat(fs))
	return true
end

minetest.register_on_player_receive_fields(function(player, formname, fields)
	if formname ~= "agitator:levels" then
		return false
	end
	local name = player:get_player_name()
	-- Wichtig: Beim Klick auf "Starten" sendet der Client den aktuellen
	-- Dropdown-Wert mit; deshalb zunaechst den Button pruefen. Beim
	-- Schliessen (Esc) nur aufräumen, nicht neu anzeigen.
	if fields.start then
		-- Das Menue kann ohne den Chatcommand erscheinen (Auto-Anzeige
		-- beim Join): Das Privileg muss der Klick selbst pruefen, das
		-- Kommando /agitator ist ebenfalls server-geschuetzt.
		if not minetest.check_player_privs(name, { server = true }) then
			return true
		end
		local n = menu_sel[name] or agitator.current_level or 1
		if agitator.start_level(n) then
			menu_sel[name] = nil
			-- Menue nach dem Start schliessen: die Engine schliesst
			-- Formspecs bei Button-Klicks nicht von selbst (der Spieler
			-- musste sonst neben das Fenster klicken).
			if minetest.close_formspec then
				minetest.close_formspec(name, "agitator:levels")
			end
		end
		return true
	end
	if fields.quit then
		menu_sel[name] = nil
		return true
	end
	if fields.level_sel then
		local n = tonumber(fields.level_sel)
			or tonumber(fields.level_sel:match("(%d+)"))
		if n then
			menu_sel[name] = n
			agitator.show_level_menu(name)
		end
		return true
	end
	return true
end)

-- ---------------------------------------------------------------------------
-- Chatcommands: /agitator menu | start <1-3> | restart | status
-- ---------------------------------------------------------------------------

-- Grundstellung erst, wenn alle Mods geladen sind.
minetest.register_on_mods_loaded(function()
	minetest.set_timeofday(agitator.DAY_TIME)
end)

minetest.register_chatcommand("agitator", {
	params = "menu | start <1-3> | restart | status | lightdebug",
	description = S("K-Agitator-Level steuern"),
	privs = { server = true },

	func = function(name, param)
		local sub = param:match("^(%S*)%s*")
		sub = (sub or ""):lower()
		local args = param:sub(#sub + 1):match("^%s*(.-)%s*$")

		if sub == "" or sub == "menu" then
			return agitator.show_level_menu(name)

		elseif sub == "start" then
			local n = tonumber(args)
			if not n then
				return false, S("Benutzung: /agitator start <1-3>")
			end
			local ok, err = agitator.start_level(n)
			return ok, ok and S("Level @1 wird gebaut ...", n) or err

		elseif sub == "restart" then
			local n = agitator.current_level or 1
			local ok, err = agitator.start_level(n)
			return ok, ok and S("Level @1 wird neu gebaut ...", n) or err

		elseif sub == "lightdebug" then
			-- Licht-/Positions-Diagnose: ohne Argument die eigene
			-- Position (Issue #29), mit Spielername die exakte
			-- Server-Position des Ziels samt Boden-Node (Issue #27:
			-- schwebt eine getarnte Figur fuer Beobachter, entscheidet
			-- der Vergleich, ob der Server sie am Boden sieht -
			-- falsche Position vs. Engine-Darstellung). Kuenstliches
			-- Licht = Lichtwert mit Tageslicht 0 (Nacht-Simulation);
			-- get_artificial_light nimmt in der Engine KEINEN
			-- Positions-Vektor als erstes Argument (ServerError
			-- 'number expected', Spiel-Test 2026-12-20) -
			-- get_node_light ist die stabile dokumentierte API.
			local target_name = args ~= "" and args or name
			local player = minetest.get_player_by_name(target_name)
			if not player then
				return false, S("Spieler nicht gefunden.")
			end
			local level = agitator.current_level
			local cfg = agitator_mapgen.LEVELS[level]
			local day_time = cfg and cfg.tageszeit or agitator.DAY_TIME
			local pos = player:get_pos()
			local feet = math.floor(pos.y + 0.5)
			local ground = minetest.get_node(vector.new(
				math.floor(pos.x + 0.5), feet - 1, math.floor(pos.z + 0.5)))
			local full = minetest.get_node_light(pos) or -1
			local artificial = minetest.get_node_light(pos, 0) or -1
			return true, S("Licht @1: aktuell @2, kuenstlich @3 | Zeit @4 (Level @5: @6)",
				minetest.pos_to_string(pos),
				string.format("%.1f", full),
				string.format("%.1f", artificial),
				string.format("%.2f", minetest.get_timeofday() or -1),
				tostring(level), string.format("%.2f", day_time))
				.. "\n" .. S("Server-Position @1 (Fuesse @2), Boden-Node @3, gefangen @4",
					string.format("(%.2f, %.2f, %.2f)", pos.x, pos.y, pos.z),
					string.format("%.2f", pos.y), ground.name,
					tostring(TagAgitator.captured
						and TagAgitator.captured.is_captured(target_name) or false))
				.. "\n" .. S("Client-Sprache: @1",
					(minetest.get_player_information(name) or {}).lang_code or "?")

		elseif sub == "status" then
			local info = minetest.get_player_information(name)
			local lang = info and info.lang_code or "?"
			if not agitator.level.running then
				return true, S("Kein Level aktiv. (/agitator start 1)")
					.. "\n" .. S("Client-Sprache: @1", lang)
			end
			return true, S("Level @1, Symbole @2, Zeit @3s",
				agitator.current_level, agitator.level.symbols,
				string.format("%.0f", agitator.level.time_left))
				.. "\n" .. S("Client-Sprache: @1", lang)
		end
		return false, S("Benutzung: /agitator menu | start <1-3> | restart | status | lightdebug")
	end,
})

-- Lobby bauen: emerge_area ist waehrend des Script-Init nicht erlaubt
-- (Luanti-Warning "Calling this function during script init is
-- disallowed"), deshalb nach dem Laden der Mods + einem Tick bauen.
minetest.register_on_mods_loaded(function()
	minetest.after(0, function()
		agitator_mapgen.build_lobby(function()
			log(("Lobby gebaut, Spawn %s"):format(
				minetest.pos_to_string(agitator_mapgen.lobby_spawn())))
		end)
	end)
end)

dofile(modpath .. "/minimap.lua")

log("geladen")
