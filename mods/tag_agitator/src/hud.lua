-- TagAgitator – HUD
-- Alarm-Status (Icon + Kurzztext unten links, Issue #86) und
-- Fortschrittsbalken waehrend des Spruehens. Icons: SVG-Quellen in
-- textures/, PNG-Exporte fuer das Engine-HUD (Luanti braucht PNG).

local S = minetest.get_translator("tag_agitator")
TagAgitator.hud = {}

local players = {}

-- Alarm-Zustaende: Icon (PNG-Export aus der SVG-Quelle in textures/),
-- Textfarbe und Kurzztext. "verfolgung" pulsiert zwischen zwei Frames.
local ALARM_STATES = {
	sicher = { icon = "agitator_hud_sicher.png",
		color = 0x55ff55, label = S("Sicher") },
	verdacht = { icon = "agitator_hud_verdacht.png",
		color = 0xffaa00, label = S("Verdacht") },
	verfolgung = { icon = "agitator_hud_verfolgung_1.png",
		color = 0xff5555, label = S("Verfolgung!") },
	cop = { icon = "agitator_hud_cop.png",
		color = 0x66aaff, label = S("Cop-Modus") },
	npc = { icon = "agitator_hud_npc.png",
		color = 0x5599ff, label = S("Getarnt") },
}
local PULSE_ICONS = { "agitator_hud_verfolgung_1.png",
	"agitator_hud_verfolgung_2.png" }
local PULSE_INTERVAL = 0.5
local pulse_acc = 0
local pulse_frame = 1

-- Icon unten links (32x32): linke Unterkante an position+offset
-- verankert (alignment x=1: waechst nach rechts, y=-1: nach oben).
local function alarm_icon_def(tex)
	return {
		type = "image",
		name = "tag_agitator_alarm_icon",
		position = { x = 0, y = 1 },
		offset = { x = 20, y = -20 },
		alignment = { x = 1, y = -1 },
		scale = { x = 1, y = 1 },
		text = tex,
		z_index = 100,
	}
end

-- Kurzztext rechts neben dem Icon, vertikal zu ihm zentriert.
local function alarm_def(text, color)
	return {
		type = "text",
		name = "tag_agitator_alarm",
		position = { x = 0, y = 1 },
		offset = { x = 60, y = -36 },
		alignment = { x = 1, y = 0 },
		size = { x = 2, y = 2 },
		number = color,
		text = text,
		z_index = 100,
	}
end

-- Fortschrittsbalken als Bild-Paar (Hintergrund + Vordergrund), Muster wie die
-- XP-Leiste aus Mineclonia (mcl_experience): type "image" mit fester Skalierung,
-- der Fuellstand wird über hud_change("scale", ...) geändert. alignment.x = 1
-- verankert die linke Kante an position+offset – der Balken wächst also nach
-- rechts. Fallstricke: Bei Images skaliert "scale" die Texturgröße (1 =
-- Original in Pixeln, negativ = Prozent der Bildschirmkante); statbar wurde
-- probehalber genutzt, zeigte aber in der Praxis nicht zuverlässig an.
local PROGRESS_BAR_WIDTH = 200
local PROGRESS_BAR_HEIGHT = 16
local PROGRESS_STEPS = 20

local function progress_bg_def()
	return {
		type = "image",
		name = "tag_agitator_progress_bg",
		position = { x = 0.5, y = 0.88 },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = 1, y = 0 },
		scale = { x = PROGRESS_BAR_WIDTH / 8, y = PROGRESS_BAR_HEIGHT / 8 },
		text = "hud_bar.png^[colorize:#333333:180",
		z_index = 10,
	}
end

local function progress_fg_def(color)
	return {
		type = "image",
		name = "tag_agitator_progress_fg",
		position = { x = 0.5, y = 0.88 },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = 1, y = 0 },
		scale = { x = 0, y = PROGRESS_BAR_HEIGHT / 8 },
		text = "hud_bar.png^[colorize:#" ..
			string.format("%06x", color) .. ":255",
		z_index = 11,
	}
end

local function progress_label_def(label, color)
	return {
		type = "text",
		name = "tag_agitator_progress_label",
		position = { x = 0.5, y = 0.88 },
		offset = { x = 0, y = -24 },
		alignment = { x = 0, y = 0 },
		size = { x = 1, y = 1 },
		number = color,
		text = label,
		z_index = 12,
	}
end

-- Rennbalken (Ausdauer): gleiche Balken-Optik, eine Zeile ueber dem
-- Spruehbalken, fuellt sich mit dem verbleibenden Rennweg.
local STAMINA_BAR_Y = 0.82

local function stamina_bg_def()
	return {
		type = "image",
		name = "tag_agitator_stamina_bg",
		position = { x = 0.5, y = STAMINA_BAR_Y },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = 1, y = 0 },
		scale = { x = PROGRESS_BAR_WIDTH / 8, y = PROGRESS_BAR_HEIGHT / 8 },
		text = "hud_bar.png^[colorize:#333333:180",
		z_index = 10,
	}
end

local function stamina_fg_def(color)
	return {
		type = "image",
		name = "tag_agitator_stamina_fg",
		position = { x = 0.5, y = STAMINA_BAR_Y },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = 1, y = 0 },
		scale = { x = 0, y = PROGRESS_BAR_HEIGHT / 8 },
		text = "hud_bar.png^[colorize:#" ..
			string.format("%06x", color) .. ":255",
		z_index = 11,
	}
end

local function stamina_label_def(label, color)
	return {
		type = "text",
		name = "tag_agitator_stamina_label",
		position = { x = 0.5, y = STAMINA_BAR_Y },
		offset = { x = 0, y = -24 },
		alignment = { x = 0, y = 0 },
		size = { x = 1, y = 1 },
		number = color,
		text = label,
		z_index = 12,
	}
end

-- Gefangen-Balken: Absitzzeit runterzaehlend, eine Zeile ueber dem
-- Rennbalken, blaue Farbe.
local CAPTURED_BAR_Y = 0.74
local CAPTURED_COLOR = 0x66aaff

local function captured_bg_def()
	return {
		type = "image",
		name = "tag_agitator_captured_bg",
		position = { x = 0.5, y = CAPTURED_BAR_Y },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = 1, y = 0 },
		scale = { x = PROGRESS_BAR_WIDTH / 8, y = PROGRESS_BAR_HEIGHT / 8 },
		text = "hud_bar.png^[colorize:#333333:180",
		z_index = 10,
	}
end

local function captured_fg_def()
	return {
		type = "image",
		name = "tag_agitator_captured_fg",
		position = { x = 0.5, y = CAPTURED_BAR_Y },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = 1, y = 0 },
		scale = { x = 0, y = PROGRESS_BAR_HEIGHT / 8 },
		text = "hud_bar.png^[colorize:#" ..
			string.format("%06x", CAPTURED_COLOR) .. ":255",
		z_index = 11,
	}
end

local function captured_label_def(label)
	return {
		type = "text",
		name = "tag_agitator_captured_label",
		position = { x = 0.5, y = CAPTURED_BAR_Y },
		offset = { x = 0, y = -24 },
		alignment = { x = 0, y = 0 },
		size = { x = 1, y = 1 },
		number = CAPTURED_COLOR,
		text = label,
		z_index = 12,
	}
end

local function get_state(name)
	local state = players[name]
	if not state then
		state = {}
		players[name] = state
	end
	return state
end

-- Text-HUD-Elemente bei geaendertem Text/Farbe neu anlegen statt
-- hud_change("text", ...): das aktualisierte die Anzeige im Spiel
-- nicht zuverlaessig (Playtest 2026-12-18, Issue #38). Konvention:
-- der State traegt "<key>_id", "<key>_text" und "<key>_color"; bei
-- unveraenderten Werten passiert nichts (kein HUD-Spam). Wer das
-- Element ausserhalb des Helpers entfernt, muss "<key>_text" und
-- "<key>_color" zuruecksetzen, sonst legt die naechste Anzeige bei
-- gleichem Text kein Element mehr an. Gibt die Element-ID zurueck.
function TagAgitator.hud.set_text(player, state, key, def)
	local id_key = key .. "_id"
	if state[key .. "_text"] == def.text
			and state[key .. "_color"] == def.number then
		return state[id_key]
	end
	if state[id_key] then
		player:hud_remove(state[id_key])
	end
	state[id_key] = player:hud_add(def)
	state[key .. "_text"] = def.text
	state[key .. "_color"] = def.number
	return state[id_key]
end

-- Icon neu anlegen statt hud_change (Issue #38). Wird nur bei
-- Zustandswechsel oder Puls-Framewechsel aufgerufen (die Aufrufer
-- pruefen das; die Textur unterscheidet sich dann immer), daher
-- immer neu anlegen - der State traegt nur "alarm_icon_id".
local function set_alarm_icon(player, state, tex)
	if state.alarm_icon_id then
		player:hud_remove(state.alarm_icon_id)
	end
	state.alarm_icon_id = player:hud_add(alarm_icon_def(tex))
	return state.alarm_icon_id
end

-- Alarm auf einen Zustandsschluessel setzen (sicher/verdacht/
-- verfolgung/cop/npc). Bei unveraendertem Zustand bleibt das Icon
-- unangetastet, damit eine laufende Verfolgungs-Pulse nicht
-- zurueckgesetzt wird.
function TagAgitator.hud.set_alarm(player, key)
	if not TagAgitator.config.get("enable_hud", true) then
		return
	end
	if not player or not player:is_player() then
		return
	end
	local def = ALARM_STATES[key]
	if not def then
		return
	end
	local name = player:get_player_name()
	local state = get_state(name)
	-- HUD-Texte uebersetzt der Client nicht (wie Formspec-Labels) –
	-- serverseitig in der Client-Sprache aufloesen.
	local info = minetest.get_player_information(name)
	local lang = info and info.lang_code or ""
	local shown = def.label
	if minetest.get_translated_string then
		shown = minetest.get_translated_string(lang, def.label)
	end
	-- Bei Aenderung neu anlegen (Helper set_text, Issue #38).
	-- Unveraenderte Werte fuehren zu keinem hud_add (kein Spam).
	TagAgitator.hud.set_text(player, state, "alarm",
		alarm_def(shown, def.color))
	if state.alarm_key ~= key or not state.alarm_icon_id then
		local icon = def.icon
		if key == "verfolgung" then
			icon = PULSE_ICONS[pulse_frame]
		end
		set_alarm_icon(player, state, icon)
	end
	state.alarm_key = key
end

-- Alarm zurueck auf den sicheren Zustand (z. B. nach der Freilassung,
-- damit der rote Verfolgungs-Alarm nicht haengen bleibt).
function TagAgitator.hud.reset_alarm(player)
	TagAgitator.hud.set_alarm(player, "sicher")
end

-- Gefangener Spieler (Passanten-Tarnung): blauer NPC-Status, damit die
-- Zustaende sicher (frei) und npc (gefangen) klar getrennt sind.
function TagAgitator.hud.npc_alarm(player)
	TagAgitator.hud.set_alarm(player, "npc")
end

-- Puls der Verfolgungs-Anzeige: wechselt das rote Icon zwischen den
-- beiden Frames, solange ein Spieler den Zustand "verfolgung" hat.
-- Als globalstep registriert; ueber TagAgitator.hud.pulse_step auch
-- direkt aufrufbar (Tests).
local function pulse_step(dtime)
	if not TagAgitator.config.get("enable_hud", true) then
		return
	end
	pulse_acc = pulse_acc + dtime
	if pulse_acc < PULSE_INTERVAL then
		return
	end
	pulse_acc = 0
	pulse_frame = 3 - pulse_frame
	local tex = PULSE_ICONS[pulse_frame]
	for name, state in pairs(players) do
		if state.alarm_key == "verfolgung" and state.alarm_icon_id then
			local p = minetest.get_player_by_name(name)
			if p then
				set_alarm_icon(p, state, tex)
			end
		end
	end
end
minetest.register_globalstep(pulse_step)
TagAgitator.hud.pulse_step = pulse_step


function TagAgitator.hud.show_progress(player, duration, label, color)
	if not TagAgitator.config.get("enable_hud", true) then
		return
	end
	if not player or not player:is_player() then
		return
	end
	label = label or S("Spruehen")
	color = color or 0x3cdc3c
	local name = player:get_player_name()
	-- Alte Anzeige entfernen (Phasenwechsel: sonst bleibt der alte Balken stehen)
	TagAgitator.hud.hide_progress(player)
	local state = get_state(name)
	state.progress_gen = (state.progress_gen or 0) + 1
	local gen = state.progress_gen
	local p = minetest.get_player_by_name(name)
	if not p then
		return
	end
	local s = players[name]
	s.progress_bg_id = p:hud_add(progress_bg_def())
	s.progress_id = p:hud_add(progress_fg_def(color))
	TagAgitator.hud.set_text(p, s, "progress_label",
		progress_label_def(label, color))
	if TagAgitator.config.get("debug", false) then
		minetest.log("action", "[tag_agitator] HUD-Fortschritt fuer " .. name ..
			" angezeigt (Phase: " .. label .. ", " .. duration .. "s)")
	end
	for i = 1, PROGRESS_STEPS do
		minetest.after(duration * i / PROGRESS_STEPS, function()
			local st = players[name]
			if not st or st.progress_gen ~= gen then
				return
			end
			local pl = minetest.get_player_by_name(name)
			if not pl or not st.progress_id then
				return
			end
			local fraction = i / PROGRESS_STEPS
			pl:hud_change(st.progress_id, "scale", {
				x = (PROGRESS_BAR_WIDTH / 8) * fraction,
				y = PROGRESS_BAR_HEIGHT / 8,
			})
			-- Label wie alle Text-Elemente bei Aenderung neu anlegen
			-- (Helper set_text, Issue #38).
			TagAgitator.hud.set_text(pl, st, "progress_label",
				progress_label_def(label .. " "
					.. math.floor(fraction * 100 + 0.5) .. " %", color))
		end)
	end
end

function TagAgitator.hud.hide_progress(player)
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	local state = players[name]
	if not state then
		return
	end
	state.progress_gen = (state.progress_gen or 0) + 1
	if state.progress_id then
		player:hud_remove(state.progress_id)
		state.progress_id = nil
	end
	if state.progress_bg_id then
		player:hud_remove(state.progress_bg_id)
		state.progress_bg_id = nil
	end
	if state.progress_label_id then
		player:hud_remove(state.progress_label_id)
		state.progress_label_id = nil
	end
	-- Tracking zuruecksetzen, sonst legt der Helper bei gleichem Text
	-- nach dem naechsten show_progress kein Element mehr an (Issue #38).
	state.progress_label_text = nil
	state.progress_label_color = nil
end

-- Rennbalken: kontinuierlich gefuehrt (sprint.lua ruft dies ~10x/s auf).
-- Farbe gruen/gelb/rot je nach Rest-Ausdauer.
function TagAgitator.hud.show_stamina(player, fraction, label)
	if not TagAgitator.config.get("enable_hud", true) then
		return
	end
	if not player or not player:is_player() then
		return
	end
	fraction = math.max(0, math.min(1, fraction or 0))
	local name = player:get_player_name()
	local state = get_state(name)
	local color = fraction > 0.5 and 0x3cdc3c
		or (fraction > 0.2 and 0xffcc00 or 0xff5555)
	if not state.stamina_id then
		state.stamina_bg_id = player:hud_add(stamina_bg_def())
		state.stamina_id = player:hud_add(stamina_fg_def(color))
		state.stamina_color = color
	elseif state.stamina_color ~= color then
		player:hud_remove(state.stamina_id)
		state.stamina_id = player:hud_add(stamina_fg_def(color))
		state.stamina_color = color
	end
	player:hud_change(state.stamina_id, "scale", {
		x = (PROGRESS_BAR_WIDTH / 8) * fraction,
		y = PROGRESS_BAR_HEIGHT / 8,
	})
	-- Label-Text serverseitig in der Client-Sprache aufloesen (HUD-Texte
	-- uebersetzt der Client nicht, wie Formspec-Labels) und bei Aenderung
	-- ueber den Helper set_text neu anlegen (Issue #38): hud_change auf
	-- den Text zeigte im Spiel keine Wirkung (Test 2026-12-18:
	-- Prozentanzeige fehlte beim Rennen).
	local info = minetest.get_player_information(name)
	local lang = info and info.lang_code or ""
	local base = label or S("Rennen")
	if minetest.get_translated_string then
		base = minetest.get_translated_string(lang, base)
	end
	local shown = base .. " "
		.. math.floor(fraction * 100 + 0.5) .. " %"
	TagAgitator.hud.set_text(player, state, "stamina_label",
		stamina_label_def(shown, color))
end

function TagAgitator.hud.hide_stamina(player)
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	local state = players[name]
	if not state then
		return
	end
	if state.stamina_id then
		player:hud_remove(state.stamina_id)
		state.stamina_id = nil
		state.stamina_color = nil
	end
	if state.stamina_bg_id then
		player:hud_remove(state.stamina_bg_id)
		state.stamina_bg_id = nil
	end
	if state.stamina_label_id then
		player:hud_remove(state.stamina_label_id)
		state.stamina_label_id = nil
	end
	state.stamina_label_text = nil
	state.stamina_label_color = nil
end

function TagAgitator.hud.show_captured(player, fraction, label)
	if not TagAgitator.config.get("enable_hud", true) then
		return
	end
	if not player or not player:is_player() then
		return
	end
	fraction = math.max(0, math.min(1, fraction or 0))
	local name = player:get_player_name()
	local state = get_state(name)
	if not state.captured_id then
		state.captured_bg_id = player:hud_add(captured_bg_def())
		state.captured_id = player:hud_add(captured_fg_def())
	end
	player:hud_change(state.captured_id, "scale", {
		x = (PROGRESS_BAR_WIDTH / 8) * fraction,
		y = PROGRESS_BAR_HEIGHT / 8,
	})
	-- Label bei Aenderung neu anlegen (Helper set_text, Issue #38);
	-- der Fallback "Gefangen" gilt jetzt auch beim ersten Anlegen.
	TagAgitator.hud.set_text(player, state, "captured_label",
		captured_label_def(label or S("Gefangen")))
end

function TagAgitator.hud.hide_captured(player)
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	local state = players[name]
	if not state then
		return
	end
	if state.captured_id then
		player:hud_remove(state.captured_id)
		state.captured_id = nil
	end
	if state.captured_bg_id then
		player:hud_remove(state.captured_bg_id)
		state.captured_bg_id = nil
	end
	if state.captured_label_id then
		player:hud_remove(state.captured_label_id)
		state.captured_label_id = nil
	end
	-- Tracking zuruecksetzen wie in hide_progress (Issue #38).
	state.captured_label_text = nil
	state.captured_label_color = nil
end

function TagAgitator.hud.clear(player)
	local name = player:get_player_name()
	local state = players[name]
	if not state then
		return
	end
	if state.progress_id then
		player:hud_remove(state.progress_id)
	end
	if state.progress_bg_id then
		player:hud_remove(state.progress_bg_id)
	end
	if state.progress_label_id then
		player:hud_remove(state.progress_label_id)
	end
	if state.alarm_id then
		player:hud_remove(state.alarm_id)
	end
	if state.alarm_icon_id then
		player:hud_remove(state.alarm_icon_id)
	end
	if state.stamina_id then
		player:hud_remove(state.stamina_id)
	end
	if state.stamina_bg_id then
		player:hud_remove(state.stamina_bg_id)
	end
	if state.stamina_label_id then
		player:hud_remove(state.stamina_label_id)
	end
	if state.captured_id then
		player:hud_remove(state.captured_id)
	end
	if state.captured_bg_id then
		player:hud_remove(state.captured_bg_id)
	end
	if state.captured_label_id then
		player:hud_remove(state.captured_label_id)
	end
	players[name] = nil
end

minetest.register_on_joinplayer(function(player)
	TagAgitator.hud.set_alarm(player, "sicher")
end)

minetest.register_on_leaveplayer(function(player)
	TagAgitator.hud.clear(player)
end)
