-- Lunati – Einstiegspunkt
-- Laedt die Module in fester Reihenfolge, stellt die globale API-Tabelle
-- Lunati bereit und kuemmert sich um Persistenz der Graffiti.

Lunati = Lunati or {}

local modpath = minetest.get_modpath("lunati")

dofile(modpath .. "/src/config.lua")
dofile(modpath .. "/src/detection.lua")
dofile(modpath .. "/src/police.lua")
dofile(modpath .. "/src/graffiti.lua")
dofile(modpath .. "/src/hud.lua")
dofile(modpath .. "/src/commands.lua")

Lunati.graffiti.load()
Lunati.graffiti.respawn_all()

minetest.register_on_shutdown(function()
	Lunati.graffiti.persist()
end)

minetest.log("action", "[lunati] geladen")
