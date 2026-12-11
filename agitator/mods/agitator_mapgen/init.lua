-- Agitator – Level-Generator
-- Prozedurale, deterministische Stadtblocks: pro Level eine eigene Insel
-- (300 Nodes Abstand), Mauer drumherum, Strassengitter mit Haeuserblocks.
-- Alles wird beim Levelstart per VoxelManip gesetzt (singlenode-Welt).

agitator_mapgen = {}

local N = "agitator_nodes:"

agitator_mapgen.LEVEL_SIZE = 96
agitator_mapgen.WALL_HEIGHT = 6
agitator_mapgen.GROUND_Y = 0
agitator_mapgen.LEVEL_SPACING = 300

agitator_mapgen.LEVELS = {
	{ time_limit = 300, required_symbols = 4, cops = 2, civilians = 5 },
	{ time_limit = 360, required_symbols = 5, cops = 3, civilians = 6 },
	{ time_limit = 420, required_symbols = 6, cops = 4, civilians = 8 },
}

function agitator_mapgen.level_origin(level_index)
	local i = level_index - 1
	return vector.new(i * agitator_mapgen.LEVEL_SPACING, 0, 0)
end

-- Deterministischer Zufall pro Level und Block (LCG).
local function rng_for(level_index, a, b)
	local seed = (level_index * 1000003 + a * 40503 + b * 65599 + 12345) % 2147483647
	return function(n)
		seed = (seed * 1103515245 + 12345) % 2147483647
		if not n then
			return seed / 2147483647
		end
		return seed % n
	end
end

-- Strassen: drei vertikale und drei horizontale Gassen (je 4 Nodes breit).
local function street_ranges(size)
	local ranges = {}
	local positions = { 10, math.floor(size / 2) - 2, size - 14 }
	for _, p in ipairs(positions) do
		ranges[#ranges + 1] = { p, p + 3 }
	end
	return ranges
end

local function in_ranges(x, ranges)
	for _, r in ipairs(ranges) do
		if x >= r[1] and x <= r[2] then
			return true
		end
	end
	return false
end

-- Liefert die Blockflaechen zwischen den Strassen (als {x0,z0,x1,z1}).
local function block_areas(size, streets)
	local function gaps()
		local out = {}
		local last = 1
		for _, r in ipairs(streets) do
			if r[1] - 1 >= last then
				out[#out + 1] = { last, r[1] - 1 }
			end
			last = r[2] + 1
		end
		if last <= size - 2 then
			out[#out + 1] = { last, size - 2 }
		end
		return out
	end
	local xs, zs = gaps(), gaps()
	local areas = {}
	for _, bx in ipairs(xs) do
		for _, bz in ipairs(zs) do
			areas[#areas + 1] = { bx[1], bz[1], bx[2], bz[2] }
		end
	end
	return areas
end

function agitator_mapgen.build_level(level_index, on_done)
	local cfg = agitator_mapgen.LEVELS[level_index]
	if not cfg then
		return nil
	end
	local size = agitator_mapgen.LEVEL_SIZE
	local origin = agitator_mapgen.level_origin(level_index)
	local ground_y = agitator_mapgen.GROUND_Y
	local wall_h = agitator_mapgen.WALL_HEIGHT

	local min = vector.offset(origin, -1, -1, -1)
	local max = vector.offset(origin, size + 1, wall_h + 1, size + 1)

	-- Achtung: emerge_area ruft den Callback EINMAL PRO 16x16x16-Map-Block
	-- auf (Parameter: blockpos, action, calls_remaining). Nur beim letzten
	-- Aufruf (calls_remaining == 0) bauen, sonst laeuft der Levelbau pro
	-- Block erneut (mehrere Level, mehrfache NPCs).
	minetest.emerge_area(min, max, function(_, _, calls_remaining)
		if calls_remaining and calls_remaining > 0 then
			return
		end
		local vm = minetest.get_voxel_manip(min, max)
		local emin, emax = vm:get_emerged_area()
		local data = vm:get_data()

		local cid = {}
		for key, name in pairs({
			air = "air",
			base = N .. "base",
			asphalt = N .. "asphalt",
			sidewalk = N .. "sidewalk",
			street_line = N .. "street_line",
			facade = N .. "facade",
			facade2 = N .. "facade2",
			courtyard = N .. "courtyard",
			perimeter = N .. "perimeter",
		}) do
			cid[key] = minetest.get_content_id(name)
		end

		local pos_index = function(x, y, z)
			return (z - emin.z) * (emax.y - emin.y + 1) * (emax.x - emin.x + 1)
				+ (y - emin.y) * (emax.x - emin.x + 1)
				+ (x - emin.x)
		end

		local set = function(x, y, z, c)
			if x < emin.x or x > emax.x or y < emin.y or y > emax.y
				or z < emin.z or z > emax.z then
				return
			end
			data[pos_index(x, y, z)] = c
		end

		local lx = function(v) return origin.x + v end
		local lz = function(v) return origin.z + v end

		local rng = rng_for(level_index, 0, 0)
		local streets = street_ranges(size)
		local areas = block_areas(size, streets)

		-- Grundplatte: Strassen und Buergersteige
		for x = 0, size - 1 do
			for z = 0, size - 1 do
				set(lx(x), ground_y, lz(z), cid.sidewalk)
				set(lx(x), ground_y - 1, lz(z), cid.base)
				if in_ranges(x, streets) and in_ranges(z, streets) then
					set(lx(x), ground_y, lz(z), cid.street_line)
				elseif in_ranges(x, streets) or in_ranges(z, streets) then
					set(lx(x), ground_y, lz(z), cid.asphalt)
				end
			end
		end

		-- Haeuserblocks: geschlossene Haeuser mit Tuerluecken, Hoefe, Ruinen
		for bi, area in ipairs(areas) do
			local bx0, bz0, bx1, bz1 = area[1], area[2], area[3], area[4]
			local r = rng_for(level_index, bi, 1)
			local kind = r(10)
			if kind < 2 then
				-- Hof: niedrige Mauer als Deckung
				for x = bx0, bx1 do
					for z = bz0, bz1 do
						set(lx(x), ground_y, lz(z), cid.courtyard)
					end
				end
				for x = bx0, bx1 do
					set(lx(x), ground_y + 1, lz(bz0), cid.facade2)
					set(lx(x), ground_y + 1, lz(bz1), cid.facade2)
				end
				for z = bz0, bz1 do
					set(lx(bx0), ground_y + 1, lz(z), cid.facade2)
					set(lx(bx1), ground_y + 1, lz(z), cid.facade2)
				end
			else
				-- Haus: Fassade mit Tuerluecken (2 Nodes breit, bis zum Boden)
				local facade = (r(2) == 0) and cid.facade or cid.facade2
				local height = 4 + r(3)
				local gap_side = r(4)
				local door_pos = 2 + r(math.max(1, (bx1 - bx0) - 4))
				local function wall_coord(i, side)
					if side == 0 then
						return lx(bx0 + i), lz(bz0)
					elseif side == 1 then
						return lx(bx1), lz(bz0 + i)
					elseif side == 2 then
						return lx(bx0 + i), lz(bz1)
					end
					return lx(bx0), lz(bz0 + i)
				end
				local side_len
				if gap_side == 0 or gap_side == 2 then
					side_len = bx1 - bx0
				else
					side_len = bz1 - bz0
				end
				for h = 1, height do
					local y = ground_y + h
					for x = bx0, bx1 do
						set(lx(x), y, lz(bz0), facade)
						set(lx(x), y, lz(bz1), facade)
					end
					for z = bz0, bz1 do
						set(lx(bx0), y, lz(z), facade)
						set(lx(bx1), y, lz(z), facade)
					end
				end
				-- Tuerluecke in der gewaehlten Wand
				for d = 0, 1 do
					local gx, gz = wall_coord(door_pos + d, gap_side)
					for h = 1, 2 do
						set(gx, ground_y + h, gz, cid.air)
					end
				end
				-- Innenhof-Boden
				for x = bx0 + 1, bx1 - 1 do
					for z = bz0 + 1, bz1 - 1 do
						set(lx(x), ground_y, lz(z), cid.courtyard)
					end
				end
			end
		end

		-- Level-Mauer rundherum (unueberwindbar)
		for h = 1, wall_h do
			local y = ground_y + h
			for x = 0, size - 1 do
				set(lx(x), y, lz(0), cid.perimeter)
				set(lx(x), y, lz(size - 1), cid.perimeter)
			end
			for z = 0, size - 1 do
				set(lx(0), y, lz(z), cid.perimeter)
				set(lx(size - 1), y, lz(z), cid.perimeter)
			end
		end

		vm:set_data(data)
		vm:write_to_map()
		vm:update_map()

		local spawn = vector.new(origin.x + math.floor(size / 2) + 2,
			ground_y + 1, origin.z + math.floor(size / 2))
		if on_done then
			on_done(spawn)
		end
	end)
	return true
end

-- Freie Strassenpositionen (Mittelpunkte der Strassenkreuzungen) fuer
-- Spawns von Polizei und Passanten.
function agitator_mapgen.street_points(level_index)
	local size = agitator_mapgen.LEVEL_SIZE
	local origin = agitator_mapgen.level_origin(level_index)
	local streets = street_ranges(size)
	local mid = function(r) return r[1] + 2 end
	local points = {}
	for _, sx in ipairs(streets) do
		for _, sz in ipairs(streets) do
			points[#points + 1] = vector.new(origin.x + mid(sx),
				agitator_mapgen.GROUND_Y + 1, origin.z + mid(sz))
		end
	end
	return points
end
