-- TagAgitator – Maler-Wegfindung
-- Aus painter.lua ausgelagert (Refactoring-Schritt der Qualitaetsoffensive):
-- node_walkable/free_spot, find_path (BFS ueber begehbare Zellen) und
-- find_spawn_pos inklusive der Spawn-Distanz-Konstanten. Reine Funktionen
-- ohne eigenen Modul-Zustand. Load-Reihenfolge: vor painter.lua (init.lua);
-- painter.lua greift ueber TagAgitator.painter_path zu (walk_step,
-- summon_near, on_step-Routen-Neuberechnung). Die Test-/Debug-Schnittstelle
-- TagAgitator.painter.find_path bleibt dort als Re-Export erhalten.

-- Maler kommt aus einiger Entfernung: ~20 Bloecke Anfahrt.
local SPAWN_DIST_MIN = 18
local SPAWN_DIST_MAX = 22
local SPAWN_TRIES = 24

local function node_walkable(pos)
	local def = minetest.registered_nodes[minetest.get_node(pos).name]
	return (def and def.walkable) or false
end

local function free_spot(pos)
	local fx, fy, fz = math.floor(pos.x + 0.5), math.floor(pos.y + 0.5),
		math.floor(pos.z + 0.5)
	if node_walkable({ x = fx, y = fy, z = fz })
			or node_walkable({ x = fx, y = fy + 1, z = fz }) then
		return false
	end
	return node_walkable({ x = fx, y = fy - 1, z = fz })
end

-- Wegsuche: Breitensuche ueber begehbare Zellen (free_spot) im Rechteck
-- zwischen Start und Ziel (+2 Rand, max. 80x80 Zellen). Nur eine Ebene
-- (die Y-Position des Starts): der Maler laeuft auf Strassenniveau.
-- Liefert die Ecken des Pfads als Wegpunkte oder nil, wenn kein Weg in
-- der Box existiert (dann laeuft er direkt + Timeout-Fallback). Ohne
-- Route blieb er frueher an der ersten Haeuserecke stehen (nur ein
-- Seitwaertsschritt) und uebermaelte das Symbol nach 60 s unsichtbar
-- aus der Entfernung.
local function find_path(from_pos, to_pos)
	local sx = math.floor(from_pos.x + 0.5)
	local sz = math.floor(from_pos.z + 0.5)
	local gx = math.floor(to_pos.x + 0.5)
	local gz = math.floor(to_pos.z + 0.5)
	local y = from_pos.y
	local function walkable(x, z)
		return free_spot(vector.new(x, y, z))
	end
	if not (walkable(sx, sz) and walkable(gx, gz)) then
		return nil
	end
	local x0, x1 = math.min(sx, gx) - 2, math.max(sx, gx) + 2
	local z0, z1 = math.min(sz, gz) - 2, math.max(sz, gz) + 2
	if (x1 - x0 + 1) * (z1 - z0 + 1) > 80 * 80 then
		return nil
	end
	local key = function(x, z)
		return (z - z0) * (x1 - x0 + 1) + (x - x0)
	end
	local prev = { [key(sx, sz)] = false }
	local queue = { { sx, sz } }
	local head = 1
	while queue[head] do
		local cur = queue[head]
		head = head + 1
		if cur[1] == gx and cur[2] == gz then
			break
		end
		for _, n in ipairs({ { cur[1] + 1, cur[2] }, { cur[1] - 1, cur[2] },
				{ cur[1], cur[2] + 1 }, { cur[1], cur[2] - 1 } }) do
			local nx, nz = n[1], n[2]
			if nx >= x0 and nx <= x1 and nz >= z0 and nz <= z1
					and prev[key(nx, nz)] == nil and walkable(nx, nz) then
				prev[key(nx, nz)] = cur
				queue[#queue + 1] = { nx, nz }
			end
		end
	end
	if prev[key(gx, gz)] == nil then
		return nil
	end
	local path = {}
	local cur = { gx, gz }
	while cur do
		path[#path + 1] = cur
		cur = prev[key(cur[1], cur[2])]
	end
	local fwd = {}
	for i = #path, 1, -1 do
		fwd[#fwd + 1] = path[i]
	end
	local corners = { fwd[1] }
	for i = 2, #fwd - 1 do
		local d1x = fwd[i][1] - fwd[i - 1][1]
		local d1z = fwd[i][2] - fwd[i - 1][2]
		local d2x = fwd[i + 1][1] - fwd[i][1]
		local d2z = fwd[i + 1][2] - fwd[i][2]
		if d1x ~= d2x or d1z ~= d2z then
			corners[#corners + 1] = fwd[i]
		end
	end
	corners[#corners + 1] = fwd[#fwd]
	local route = {}
	for i = 2, #corners do
		route[#route + 1] = vector.new(corners[i][1], y, corners[i][2])
	end
	return route
end

-- Freien Spawnpunkt ~20 Bloecke vom Symbol suchen. Auch die Hoehe
-- variieren: Symbole sitzen an Waenden, deren y nicht auf Strassenhoehe
-- liegt - ohne Y-Scan landen alle Kandidaten in Fassaden.
local function find_spawn_pos(entry, caller_pos, prefer_route)
	local base_y = entry.pos.y
	local ys = { base_y }
	if caller_pos then
		ys[#ys + 1] = caller_pos.y
	end
	for d = 1, 3 do
		ys[#ys + 1] = base_y + d
		ys[#ys + 1] = base_y - d
	end
	local fallback
	local tries = prefer_route and SPAWN_TRIES * 4 or SPAWN_TRIES
	for _ = 1, tries do
		local angle = math.random() * math.pi * 2
		local dist = SPAWN_DIST_MIN
			+ math.random() * (SPAWN_DIST_MAX - SPAWN_DIST_MIN)
		local cx = entry.pos.x + math.cos(angle) * dist
		local cz = entry.pos.z + math.sin(angle) * dist
		for _, y in ipairs(ys) do
			local candidate = vector.new(cx, y, cz)
			if free_spot(candidate) then
				if not prefer_route then
					return candidate
				end
				local target = vector.new(
					entry.pos.x + (entry.dir.x or 0), y,
					entry.pos.z + (entry.dir.z or 0))
				local route = find_path(candidate, target)
				if route then
					return candidate, route
				end
				fallback = fallback or candidate
			end
		end
	end
	return fallback
end

TagAgitator.painter_path = {
	free_spot = free_spot,
	find_path = find_path,
	find_spawn_pos = find_spawn_pos,
}
