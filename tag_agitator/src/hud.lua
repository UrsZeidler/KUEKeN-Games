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

local function progress_def()
	return {
		type = "image",
		name = "tag_agitator_progress",
		position = { x = 0.5, y = 0.9 },
		alignment = { x = 1, y = 1 },
		scale = { x = 0, y = 0.02 },
		text = "hud_bar.png",
		z_index = 0,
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

function TagAgitator.hud.show_progress(player, duration)
	if not TagAgitator.config.enable_hud then
		return
	end
	if not player or not player:is_player() then
		return
	end
	local name = player:get_player_name()
	local state = get_state(name)
	state.progress_gen = (state.progress_gen or 0) + 1
	local gen = state.progress_gen
	local steps = 20
	for i = 0, steps do
		minetest.after(duration * i / steps, function()
			local s = players[name]
			if not s or s.progress_gen ~= gen then
				return
			end
			local p = minetest.get_player_by_name(name)
			if not p then
				return
			end
			if i == 0 then
				if not s.progress_id then
					s.progress_id = p:hud_add(progress_def())
				end
			elseif s.progress_id then
				local fraction = i / steps
				p:hud_change(s.progress_id, "scale", { x = fraction, y = 0.02 })
			end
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
