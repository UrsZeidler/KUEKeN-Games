-- TagAgitator – HUD
-- Alarm-Statuszeile und Fortschrittsbalken waehrend des Spruehens.

local S = minetest.get_translator("tag_agitator")
TagAgitator.hud = {}

local players = {}

local ALARM_DEFAULT_TEXT = S("GRUEN – Sicher")
local ALARM_DEFAULT_COLOR = 0x55ff55
local ALARM_NPC_TEXT = S("NPC - Sicher")
local ALARM_NPC_COLOR = 0x5599ff

local function alarm_def(text, color)
	return {
		type = "text",
		name = "tag_agitator_alarm",
		position = { x = 0, y = 0 },
		offset = { x = 20, y = 20 },
		alignment = { x = 1, y = 1 },
		size = { x = 2, y = 2 },
		number = color,
		text = text,
		z_index = 0,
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

-- Alarm zurueck auf den sicheren Zustand (z. B. nach der Freilassung,
-- damit der rote Verfolgungs-Alarm nicht haengen bleibt).
function TagAgitator.hud.reset_alarm(player)
	TagAgitator.hud.set_alarm(player, ALARM_DEFAULT_TEXT, ALARM_DEFAULT_COLOR)
end

-- Gefangener Spieler (Passanten-Tarnung): blauer NPC-Status, damit die
-- Zustaende GRUEN (frei) und NPC (gefangen) klar getrennt sind.
function TagAgitator.hud.npc_alarm(player)
	TagAgitator.hud.set_alarm(player, ALARM_NPC_TEXT, ALARM_NPC_COLOR)
end

function TagAgitator.hud.set_alarm(player, text, color)
	if not TagAgitator.config.enable_hud then
		return
	end
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	local state = get_state(name)
	-- HUD-Texte uebersetzt der Client nicht (wie Formspec-Labels, siehe
	-- PR "Formspec-Uebersetzung") – serverseitig in der Client-Sprache
	-- aufloesen, damit kein Markup beim Spieler ankommt.
	local info = minetest.get_player_information(name)
	local lang = info and info.lang_code or ""
	local shown = text
	if minetest.get_translated_string then
		shown = minetest.get_translated_string(lang, text)
	end
	-- Bei Aenderung neu anlegen (Helper set_text, Issue #38): hud_change
	-- auf den Text aktualisierte die Anzeige im Spiel nicht zuverlaessig
	-- (Test 2026-12-18: nur der NPC-Status erschien). Unveraenderte Werte
	-- fuehren zu keinem hud_add (kein Spam aus suspicious_step).
	TagAgitator.hud.set_text(player, state, "alarm",
		alarm_def(shown, color))
end

function TagAgitator.hud.show_progress(player, duration, label, color)
	if not TagAgitator.config.enable_hud then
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
	if TagAgitator.config.debug then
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
	if not TagAgitator.config.enable_hud then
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
	if not TagAgitator.config.enable_hud then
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
	TagAgitator.hud.set_alarm(player, ALARM_DEFAULT_TEXT, ALARM_DEFAULT_COLOR)
end)

minetest.register_on_leaveplayer(function(player)
	TagAgitator.hud.clear(player)
end)
