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

-- Fortschrittsbalken als statbar-Paar (Vordergrund + Hintergrund).
-- Fallstrick: Bei HUD-Images skaliert "scale" die Texturgröße (1 = Original in
-- Pixeln), kein Fortschritt möglich. Ein statbar zeichnet "number" Halb-Texturen
-- nebeneinander – der Balken wächst also segmentweise von links nach rechts.
local PROGRESS_MAX_HALF = 40
local PROGRESS_STEPS = 20
local PROGRESS_SIZE = 10
local PROGRESS_BAR_WIDTH = (PROGRESS_MAX_HALF / 2) * PROGRESS_SIZE
local PROGRESS_BG_TEX = "hud_bar.png^[colorize:#333333:180"

local function progress_fg_tex(color)
	return "hud_bar.png^[colorize:#" .. string.format("%06x", color) .. ":255"
end

local function progress_bar_def(texture, z_index)
	return {
		type = "statbar",
		name = "tag_agitator_progress",
		position = { x = 0.5, y = 0.88 },
		offset = { x = -PROGRESS_BAR_WIDTH / 2, y = 0 },
		alignment = { x = -1, y = 0 },
		direction = 0,
		size = { x = PROGRESS_SIZE, y = PROGRESS_SIZE },
		text = texture,
		number = 0,
		z_index = z_index,
	}
end

local function progress_label_def(label, color)
	return {
		type = "text",
		name = "tag_agitator_progress_label",
		position = { x = 0.5, y = 0.88 },
		offset = { x = 0, y = -20 },
		alignment = { x = 0, y = 0 },
		size = { x = 1, y = 1 },
		number = color,
		text = label,
		z_index = 1,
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
	s.progress_bg_id = p:hud_add(progress_bar_def(PROGRESS_BG_TEX, 0))
	p:hud_change(s.progress_bg_id, "number", PROGRESS_MAX_HALF)
	s.progress_id = p:hud_add(progress_bar_def(progress_fg_tex(color), 1))
	s.progress_label_id = p:hud_add(progress_label_def(label, color))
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
			pl:hud_change(st.progress_id, "number",
				math.floor(fraction * PROGRESS_MAX_HALF + 0.5))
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
