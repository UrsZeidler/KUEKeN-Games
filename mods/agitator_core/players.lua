-- Agitator – Spieler-Verwaltung
-- Aus init.lua ausgelagert (Refactoring, Stufe 2 der Core-Aufteilung,
-- Muster wie hud.lua/cop_ai.lua/wander.lua): place_newcomer,
-- player_gender/client_lang (oeffentliche API bleibt an der agitator-
-- Table), apply_player_visual/reset_player_anim, Gender-Formspec und
-- die Join/Leave/Newplayer-Handler samt Anim-Globalstep.
-- Load-Reihenfolge: dofile in init.lua an der Stelle der alten Sektion
-- (nach hud.lua oben, direkt vor menu.lua, das fs_text ueber
-- agitator.core_players.fs_text weiter unveraendert nutzt).
-- Referenzen nach aussen: Globals (agitator.*, agitator_mapgen,
-- TagAgitator.*, minetest), agitator.core_hud (per Alias, beim Laden
-- bereits vorhanden, da hud.lua oben in init.lua laedt) und
-- agitator.in_level_area (oeffentliche API, zur Laufzeit lazy).

local S = minetest.get_translator("agitator_core")

local core_hud = agitator.core_hud
local ensure_info_hud = core_hud.ensure_info_hud
local update_hud = core_hud.update_hud
local clear_hud = core_hud.clear_hud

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

local GRASS_ALARM_COOLDOWN = 8
local grass_alarm_state = {}

local function grass_state(name)
	local state = grass_alarm_state[name]
	if not state then
		state = { cooldown = 0, inside = false }
		grass_alarm_state[name] = state
	end
	return state
end

function agitator.reset_grass_alarms(name)
	if name then
		grass_alarm_state[name] = nil
	else
		grass_alarm_state = {}
	end
end

function agitator.grass_alarm_at(pos, name)
	if not agitator.level.running or not pos or not name then
		return 0
	end
	if TagAgitator.captured and TagAgitator.captured.is_captured(name) then
		return 0
	end
	local state = grass_state(name)
	if state.cooldown > 0 then
		return 0
	end
	local def = minetest.registered_nodes[minetest.get_node(pos).name]
	if not (def and def.groups and def.groups.protected_lawn == 1) then
		return 0
	end
	if not (TagAgitator.police and TagAgitator.police.nearest_patrol_alarm_at) then
		return 0
	end
	local target = vector.new(pos.x, pos.y + 1, pos.z)
	local alerted = TagAgitator.police.nearest_patrol_alarm_at(target) or 0
	if alerted > 0 then
		state.cooldown = GRASS_ALARM_COOLDOWN
	end
	return alerted
end

function agitator.check_grass_alarms(dtime)
	if not agitator.level.running then
		agitator.reset_grass_alarms()
		return
	end
	for _, player in ipairs(minetest.get_connected_players()) do
		local name = player:get_player_name()
		local state = grass_state(name)
		state.cooldown = math.max(0, state.cooldown - dtime)
		local pos = player:get_pos()
		local inside = false
		if pos then
			local ground_pos = vector.new(
				math.floor(pos.x + 0.5), math.floor(pos.y + 0.5) - 1,
				math.floor(pos.z + 0.5))
			local def = minetest.registered_nodes[minetest.get_node(ground_pos).name]
			inside = not not (def and def.groups and def.groups.protected_lawn == 1)
			if inside and not state.inside then
				agitator.grass_alarm_at(ground_pos, name)
			end
		end
		state.inside = inside
	end
end

minetest.register_globalstep(agitator.check_grass_alarms)

minetest.register_on_leaveplayer(function(player)
	local name = player:get_player_name()
	player_anim_state[name] = nil
	player_anim_pos[name] = nil
	agitator.reset_grass_alarms(name)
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
	-- Info-Zeile beim Join anlegen, falls noch keine existiert (leer;
	-- update_hud fuellt sie bei laufendem Level) - wie bisher.
	ensure_info_hud(player)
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
		if ppos and (not agitator.in_level_area(ppos)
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
agitator.core_players = {
	fs_text = fs_text,
}
