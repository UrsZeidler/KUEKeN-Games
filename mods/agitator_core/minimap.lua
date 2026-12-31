-- Uebersichtskarte (HUD): statischer Level-Grundriss (aus denselben
-- Level-Textkarten generiert) plus Markierungen fuer Polizisten und andere
-- Spieler im Wahrnehmungsradius. Die Karte folgt dem Spieler: er steht
-- immer in der Mitte. Der eingebaute Minimap-HUD wird ausgeblendet.
--
-- Settings:
--   agitator_minimap_range   Wahrnehmungsradius in Nodes (Default 24)
--   agitator_minimap_ppn     Pixel je Node (Default 3)
--   agitator_minimap_update  Update-Intervall in Sekunden (Default 0.4)

local function setting_int(name, default, minimum, maximum)
	local value = tonumber(minetest.settings:get(name)) or default
	return math.max(minimum, math.min(maximum, math.floor(value)))
end

local RANGE = setting_int("agitator_minimap_range", 24, 8, 64)
local PPN = setting_int("agitator_minimap_ppn", 3, 1, 8)
local BASE_PPN = 3
local UPDATE = tonumber(minetest.settings:get("agitator_minimap_update"))
	or 0.4

local WINDOW_PX = RANGE * 2 * PPN
local HALF_PX = WINDOW_PX / 2

local hud_ids = {}
local acc = UPDATE

local function clamp_axis(pos, origin, size)
	if size <= 2 * RANGE then
		return origin + size / 2
	end
	return math.max(origin + RANGE,
		math.min(origin + size - RANGE, pos))
end

-- Baut die HUD-Textur: Fensterausschnitt der Karten-Draufsicht um die
-- Spielerposition, darueber die Markierungen im Wahrnehmungsradius.
function agitator.minimap_texture(player)
	local level = agitator.current_level
	if not level then
		return nil
	end
	local pos = player:get_pos()
	if not pos then
		return nil
	end
	local origin = agitator_mapgen.level_origin(level)
	local map = agitator_mapgen.LEVELS[level].map
	-- Ausserhalb der Karte (Lobby nach Sieg/Niederlage, Voids) gibt es
	-- nichts abzubilden: lieber keine Karte als den alten Grundriss
	-- weiterzeigen (Issue #49). current_level bleibt bewusst gesetzt -
	-- u. a. braucht /agitator restart nach einer Niederlage die
	-- Level-Nummer, und nach dem finalen Sieg (Spieler bleibt in der
	-- Stadt) ist die Karte dort weiterhin sinnvoll.
	if pos.x < origin.x or pos.x >= origin.x + map.w
			or pos.z < origin.z or pos.z >= origin.z + map.h then
		return nil
	end
	local base = agitator_mapgen.minimap_texture(level)
	if not base then
		return nil
	end
	-- Fenstermitte: Spielerposition, an die Karte begrenzt. Kleine Achsen
	-- werden zentriert, damit der Basis-Ausschnitt in den Texturgrenzen
	-- bleibt und keine Engine-Warnung "out-of-bounds for [combine" entsteht.
	local wx = clamp_axis(pos.x, origin.x, map.w)
	local wz = clamp_axis(pos.z, origin.z, map.h)
	local center = vector.new(wx, pos.y, wz)
	local cx = (wx - origin.x) * PPN
	local cz = (wz - origin.z) * PPN
	local base_image = base
	if PPN ~= BASE_PPN then
		base_image = ("%s\\^[resize\\:%dx%d"):format(base,
			map.w * PPN, map.h * PPN)
	end
	local tex = ("[combine:%dx%d:%d,%d=%s"):format(WINDOW_PX, WINDOW_PX,
		math.floor(HALF_PX - cx), math.floor(HALF_PX - cz), base_image)

	local max_d2 = (RANGE * PPN) * (RANGE * PPN)
	local function add(texname, mark_pos, half, square)
		if not mark_pos then
			return
		end
		local dx = (mark_pos.x - center.x) * PPN
		local dz = (mark_pos.z - center.z) * PPN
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

	-- Patrouillen aus der eigenen Registry (Issue #49) statt aus der
	-- undokumentierten Engine-Tabelle minetest.object_refs.
	local police = TagAgitator and TagAgitator.police
	if police and police.active then
		for obj in pairs(police.active) do
			local opos = obj and obj.get_pos and obj:get_pos()
			if opos then
				add("agitator_core_minimap_dot_police.png", opos, 4)
			else
				-- Selbstheilung: eine Entfernung, bei der on_deactivate
				-- nicht griff, darf keinen Geist auf der Karte
				-- hinterlassen.
				police.active[obj] = nil
			end
		end
	end
	for _, other in ipairs(minetest.get_connected_players()) do
		if other ~= player then
			add("agitator_core_minimap_dot_player.png", other:get_pos(), 4)
		end
	end
	if TagAgitator and TagAgitator.graffiti then
		-- Nur Symbole des aktiven Levels: die Storage ist weltweit
		-- (Persistence), die Karte zeigt das aktuelle Level.
		local x0, z0 = origin.x, origin.z
		local x1 = origin.x + map.w
		local z1 = origin.z + map.h
		for _, entry in pairs(TagAgitator.graffiti.storage) do
			if entry.pos.x >= x0 and entry.pos.x < x1
				and entry.pos.z >= z0 and entry.pos.z < z1 then
				add("agitator_core_minimap_dot_tag.png", entry.pos, 4, true)
			end
		end
	end
	-- Eigener Punkt: relativ zur (moeglicherweise abgeschnittenen)
	-- Fenstermitte, an den Fensterrand geklemmt.
	local sdx = math.max(-(HALF_PX - 8),
		math.min(HALF_PX - 8, (pos.x - center.x) * PPN))
	local sdz = math.max(-(HALF_PX - 8),
		math.min(HALF_PX - 8, (pos.z - center.z) * PPN))
	tex = tex .. ("^[combine:%dx%d:%d,%d=agitator_core_minimap_dot_self.png"):format(
		WINDOW_PX, WINDOW_PX, math.floor(HALF_PX + sdx) - 4,
		math.floor(HALF_PX + sdz) - 4)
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
			-- tex oder "": ausserhalb der Karte (Lobby) wird das
			-- HUD-Bild geleert, statt den letzten Ausschnitt stehen
			-- zu lassen (Issue #49).
			player:hud_change(id, "text",
				agitator.minimap_texture(player) or "")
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
