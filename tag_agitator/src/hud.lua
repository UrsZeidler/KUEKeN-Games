-- TagAgitator – HUD
-- Alarm-Statuszeile und Fortschrittsbalken waehrend des Spruehens.

TagAgitator.hud = {}

local players = {}

local ALARM_DEFAULT_TEXT = "GRUEN – Sicher"
local ALARM_DEFAULT_COLOR = 0x55ff55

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

local function get_state(name)
	local state = players[name]
	if not state then
		state = {}
		players[name] = state
	end
	return state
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
	if not state.alarm_id then
		state.alarm_id = player:hud_add(alarm_def(text, color))
	else
		player:hud_change(state.alarm_id, "text", text)
		player:hud_change(state.alarm_id, "number", color)
	end
end

function TagAgitator.hud.show_progress(player, duration, label, color)
	if not TagAgitator.config.enable_hud then
		return
	end
	if not player or not player:is_player() then
		return
	end
	label = label or "Spruehen"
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
	s.progress_label_id = p:hud_add(progress_label_def(label, color))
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
			pl:hud_change(st.progress_label_id, "text",
				label .. " " .. math.floor(fraction * 100 + 0.5) .. " %")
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
	players[name] = nil
end

minetest.register_on_joinplayer(function(player)
	TagAgitator.hud.set_alarm(player, ALARM_DEFAULT_TEXT, ALARM_DEFAULT_COLOR)
end)

minetest.register_on_leaveplayer(function(player)
	TagAgitator.hud.clear(player)
end)
