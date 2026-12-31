-- Agitator – Level-Menue
-- Aus init.lua ausgelagert (Refactoring, Stufe 3 der Core-Aufteilung,
-- Muster wie hud.lua/players.lua/cop_ai.lua/wander.lua):
-- level_tageszeit_label/level_players_label, agitator.show_level_menu
-- (oeffentliche API bleibt an der agitator-Table) und der
-- receive_fields-Handler fuer "agitator:levels" samt menu_sel-State.
-- Load-Reihenfolge: dofile in init.lua an der Stelle der alten Sektion
-- (direkt nach players.lua, hud.lua laedt oben); fs_text kommt ueber
-- agitator.core_players.fs_text, die uebrige API (agitator.start_level/
-- current_level, agitator_mapgen.*) ist oeffentlich bzw. global.
-- Referenzen nach aussen: Globals (agitator.*, agitator_mapgen.,
-- minetest) und agitator.core_players (per Alias, beim Laden bereits
-- vorhanden, da players.lua direkt davor laedt).

local S = minetest.get_translator("agitator_core")

local fs_text = agitator.core_players.fs_text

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
		return false, S("Keine Level verfuegbar.")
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
			math.floor(cfg.time_limit / 60), math.floor(cfg.time_limit % 60)))) .. "]",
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
