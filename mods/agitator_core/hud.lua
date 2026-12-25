-- Agitator – Kern-HUD (Info-Zeile unten links: Symbole/Zeit/Level)
-- Aus init.lua ausgelagert (Refactoring, Muster wie cop_ai.lua/
-- wander.lua): ensure_info_hud/update_hud/clear_hud samt hud_state.
-- Issue #86: grafische Info-Zeile (Dosen-/Uhr-Icon plus Zahlen) unten
-- links ueber der Alarm-Zeile statt Textzeile oben links. Icons:
-- SVG-Quellen in textures/, PNG-Exporte fuer das Engine-HUD.
-- Load-Reihenfolge: dofile oben in init.lua (nach der agitator-
-- Grundtafel und modpath); init.lua und players.lua greifen ueber
-- Aliase auf agitator.core_hud zu. Referenzen nach aussen sind nur
-- Globals (agitator.level/current_level, agitator_mapgen,
-- TagAgitator.hud, minetest) und werden zur Laufzeit lazy aufgeloest.

local S = minetest.get_translator("agitator_core")

local INFO_HUD_COLOR = 0xffffff
local hud_state = {}

-- Info-Icons (24x24) und Texte in festen Slots ueber der Alarm-Zeile
-- (die Alarm-Zeile von tag_agitator belegt y-Offset -20 bis -52).
local function dose_icon_def()
	return {
		type = "image",
		name = "agitator_hud_dose_icon",
		position = { x = 0, y = 1 },
		offset = { x = 20, y = -60 },
		alignment = { x = 1, y = -1 },
		scale = { x = 1, y = 1 },
		text = "agitator_hud_dose.png",
		z_index = 100,
	}
end

local function uhr_icon_def()
	return {
		type = "image",
		name = "agitator_hud_uhr_icon",
		position = { x = 0, y = 1 },
		offset = { x = 120, y = -60 },
		alignment = { x = 1, y = -1 },
		scale = { x = 1, y = 1 },
		text = "agitator_hud_uhr.png",
		z_index = 100,
	}
end

local function info_text_def(name, x, text)
	return {
		type = "text",
		name = name,
		position = { x = 0, y = 1 },
		offset = { x = x, y = -72 },
		alignment = { x = 1, y = 0 },
		size = { x = 2, y = 2 },
		number = INFO_HUD_COLOR,
		text = text,
		z_index = 100,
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

-- Info-Zeile anlegen (Icons + leere Texte), falls noch nicht
-- vorhanden; update_hud fuellt die Texte bei laufendem Level.
local function ensure_info_hud(player)
	local st = hud_for(player)
	if not st.dose_icon_id then
		st.dose_icon_id = player:hud_add(dose_icon_def())
	end
	if not st.uhr_icon_id then
		st.uhr_icon_id = player:hud_add(uhr_icon_def())
	end
	if not st.symbols_id then
		TagAgitator.hud.set_text(player, st, "symbols",
			info_text_def("agitator_hud_symbols", 50, ""))
	end
	if not st.time_id then
		TagAgitator.hud.set_text(player, st, "time",
			info_text_def("agitator_hud_time", 150, ""))
	end
	if not st.level_id then
		TagAgitator.hud.set_text(player, st, "level",
			info_text_def("agitator_level", 230, ""))
	end
end

local function update_hud(player)
	local cfg = agitator_mapgen.LEVELS[agitator.current_level]
	ensure_info_hud(player)
	local st = hud_for(player)
	local minutes = math.floor(agitator.level.time_left / 60)
	local seconds = math.floor(agitator.level.time_left % 60)
	-- Zahlen sind sprachneutral; nur das Level-Label wird serverseitig
	-- in der Client-Sprache aufgeloest (HUD-Texte uebersetzt der
	-- Client nicht, siehe tag_agitator/hud.lua).
	local name = player:get_player_name()
	local info = minetest.get_player_information(name)
	local lang = info and info.lang_code or ""
	local level_text = S("Level @1", agitator.current_level)
	if minetest.get_translated_string then
		level_text = minetest.get_translated_string(lang, level_text)
	end
	TagAgitator.hud.set_text(player, st, "symbols",
		info_text_def("agitator_hud_symbols", 50,
			agitator.level.symbols .. "/" .. cfg.required_symbols))
	TagAgitator.hud.set_text(player, st, "time",
		info_text_def("agitator_hud_time", 150,
			string.format("%d:%02d", minutes, seconds)))
	TagAgitator.hud.set_text(player, st, "level",
		info_text_def("agitator_level", 230, level_text))
end

local function clear_hud(player)
	local name = player:get_player_name()
	local st = hud_state[name]
	if not st then
		return
	end
	for _, k in ipairs({ "dose_icon_id", "uhr_icon_id", "symbols_id",
			"time_id", "level_id" }) do
		if st[k] then
			player:hud_remove(st[k])
		end
	end
	hud_state[name] = nil
end

agitator.core_hud = {
	ensure_info_hud = ensure_info_hud,
	update_hud = update_hud,
	clear_hud = clear_hud,
}
