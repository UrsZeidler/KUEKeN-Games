-- Agitator – Kern-HUD (Level-Zeile unter dem Alarm-Status)
-- Aus init.lua ausgelagert (Refactoring, Muster wie cop_ai.lua/
-- wander.lua): level_hud_def/hud_for/update_hud/clear_hud samt
-- hud_state und LEVEL_HUD_COLOR. Load-Reihenfolge: dofile oben in
-- init.lua (nach der agitator-Grundtafel und modpath); init.lua
-- greift ueber Aliase auf agitator.core_hud zu, dadurch bleiben
-- alle Aufrufstellen unveraendert. Referenzen nach aussen sind nur
-- Globals (agitator.level/current_level, agitator_mapgen,
-- TagAgitator.hud, minetest) und werden zur Laufzeit lazy aufgeloest.

local S = minetest.get_translator("agitator_core")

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
agitator.core_hud = {
	level_hud_def = level_hud_def,
	hud_for = hud_for,
	update_hud = update_hud,
	clear_hud = clear_hud,
}
