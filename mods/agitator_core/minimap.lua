-- Uebersichtskarte (HUD): statischer Level-Grundriss (aus denselben
-- Level-Textkarten generiert) plus Markierungen fuer Polizisten und andere
-- Spieler im Wahrnehmungsradius. Die Karte folgt dem Spieler: er steht
-- immer in der Mitte. Der eingebaute Minimap-HUD wird ausgeblendet.
--
-- Settings:
--   agitator_minimap_range   Wahrnehmungsradius in Nodes (Default 24)
--   agitator_minimap_ppn     Pixel je Node (Default 3)
--   agitator_minimap_update  Update-Intervall in Sekunden (Default 0.4)

local RANGE = tonumber(minetest.settings:get("agitator_minimap_range")) or 24
local PPN = tonumber(minetest.settings:get("agitator_minimap_ppn")) or 3
local UPDATE = tonumber(minetest.settings:get("agitator_minimap_update"))
	or 0.4

local WINDOW_PX = RANGE * 2 * PPN
local HALF_PX = WINDOW_PX / 2

local hud_ids = {}
local acc = UPDATE

-- Baut die HUD-Textur: Fensterausschnitt der Karten-Draufsicht um die
-- Spielerposition, darueber die Markierungen im Wahrnehmungsradius.
function agitator.minimap_texture(player)
	local level = agitator.current_level
	if not level then
		return nil
	end
	local base = agitator_mapgen.minimap_texture(level)
	if not base then
		return nil
	end
	local pos = player:get_pos()
	local pos0 = vector.new(pos.x, pos.y, pos.z)
	local origin = agitator_mapgen.level_origin(level)
	local cx = (pos.x - origin.x) * PPN
	local cz = (pos.z - origin.z) * PPN
	local tex = ("[combine:%dx%d:%d,%d=%s"):format(WINDOW_PX, WINDOW_PX,
		math.floor(HALF_PX - cx), math.floor(HALF_PX - cz), base)

	local max_d2 = (RANGE * PPN) * (RANGE * PPN)
	local function add(texname, pos, half, square)
		if not pos then
			return
		end
		local dx = (pos.x - pos0.x) * PPN
		local dz = (pos.z - pos0.z) * PPN
		if square then
			-- ganze Kartenfenster-Breite nutzen (eigene Tags kennt man)
			if math.abs(dx) > HALF_PX - half
					or math.abs(dz) > HALF_PX - half then
				return
			end
		elseif dx * dx + dz * dz > max_d2 then
			return
		end
		tex = tex .. ("^[combine:%dx%d:%d,%d=%s"):format(WINDOW_PX,
			WINDOW_PX, math.floor(HALF_PX + dx) - half,
			math.floor(HALF_PX + dz) - half, texname)
	end

	for _, obj in pairs(minetest.object_refs or {}) do
		local ent = obj and obj.get_luaentity and obj:get_luaentity()
		if ent and ent.name == "tag_agitator:police" then
			add("agitator_core_minimap_dot_police.png", obj:get_pos(), 4)
		end
	end
	for _, other in ipairs(minetest.get_connected_players()) do
		if other ~= player then
			add("agitator_core_minimap_dot_player.png", other:get_pos(), 4)
		end
	end
	if TagAgitator and TagAgitator.graffiti then
		for _, entry in pairs(TagAgitator.graffiti.storage) do
			add("agitator_core_minimap_dot_tag.png", entry.pos, 4, true)
		end
	end
	tex = tex .. ("^[combine:%dx%d:%d,%d=agitator_core_minimap_dot_self.png"):format(
		WINDOW_PX, WINDOW_PX, HALF_PX - 4, HALF_PX - 4)
	return tex
end

local function hud_def()
	return {
		type = "image",
		name = "agitator_minimap",
		position = { x = 1, y = 0 },
		offset = { x = -WINDOW_PX / 2 - 8, y = WINDOW_PX / 2 + 8 },
		scale = { x = 1, y = 1 },
		size = { x = WINDOW_PX, y = WINDOW_PX },
		alignment = { x = 0, y = 0 },
		text = "",
		z_index = 0,
	}
end

minetest.register_globalstep(function(dt)
	acc = acc + dt
	if acc < UPDATE then
		return
	end
	acc = 0
	for _, player in ipairs(minetest.get_connected_players()) do
		local id = hud_ids[player:get_player_name()]
		if id then
			local tex = agitator.minimap_texture(player)
			if tex then
				player:hud_change(id, "text", tex)
			end
		end
	end
end)

minetest.register_on_joinplayer(function(player)
	player:hud_set_flags({ minimap = false })
	hud_ids[player:get_player_name()] = player:hud_add(hud_def())
end)

minetest.register_on_leaveplayer(function(player)
	hud_ids[player:get_player_name()] = nil
end)
