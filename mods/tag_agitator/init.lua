-- TagAgitator – Einstiegspunkt
-- Laedt die Module in fester Reihenfolge, stellt die globale API-Tabelle
-- TagAgitator bereit und kuemmert sich um Persistenz der Graffiti.

-- rawget statt direktem Lesezugriff: Letzteres loest die
-- Engine-Warnung "Undeclared global variable" beim Start aus.
TagAgitator = rawget(_G, "TagAgitator") or {}

local modpath = minetest.get_modpath("tag_agitator")

dofile(modpath .. "/src/config.lua")
dofile(modpath .. "/src/detection.lua")
dofile(modpath .. "/src/police_move.lua")
dofile(modpath .. "/src/police_perception.lua")
dofile(modpath .. "/src/police.lua")
dofile(modpath .. "/src/graffiti.lua")
dofile(modpath .. "/src/painter_path.lua")
dofile(modpath .. "/src/painter.lua")
dofile(modpath .. "/src/hud.lua")
dofile(modpath .. "/src/sprint.lua")
dofile(modpath .. "/src/cop_ai.lua")
dofile(modpath .. "/src/captured.lua")
dofile(modpath .. "/src/commands.lua")

TagAgitator.graffiti.load()
TagAgitator.graffiti.respawn_all()

minetest.register_on_shutdown(function()
	TagAgitator.graffiti.persist()
end)

minetest.log("action", "[tag_agitator] geladen")
