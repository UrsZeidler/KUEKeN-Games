-- Agitator – Level-Generator
-- Prozedurale, deterministische Stadtblocks: pro Level eine eigene Insel
-- (300 Nodes Abstand), Mauer drumherum, Strassengitter mit Haeuserblocks.
-- Alles wird beim Levelstart per VoxelManip gesetzt (singlenode-Welt).

agitator_mapgen = {}

local N = "agitator_nodes:"

agitator_mapgen.LEVEL_SIZE = 128
agitator_mapgen.WALL_HEIGHT = 6
agitator_mapgen.BUILD_MAX_Y = 21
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

-- Strassen: drei vertikale und drei horizontale Boulevards (je 7 Nodes
-- breit, wie Nebenstrassen bei Amenaza; Buergersteig durch den Block-Abstand).
local function street_ranges(size)
	local ranges = {}
	local positions = { 12, math.floor(size / 2) - 4, size - 22 }
	for _, p in ipairs(positions) do
		ranges[#ranges + 1] = { p, p + 6 }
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
	local max = vector.offset(origin, size + 1,
		agitator_mapgen.BUILD_MAX_Y, size + 1)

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
			curbs = N .. "curb",
			cobble = N .. "cobble",
			cobble_trim = N .. "cobble_trim",
			window = N .. "window",
			window_lit = N .. "window_lit",
			cornice = N .. "cornice",
			wall_cream = N .. "wall_cream",
			wall_ochre = N .. "wall_ochre",
			wall_terra = N .. "wall_terra",
			wall_slate = N .. "wall_slate",
			rusticated = N .. "rusticated",
			roof = N .. "roof",
			grass = N .. "grass",
			trunk = N .. "tree_trunk",
			leaves = N .. "tree_leaves",
			lantern_post = N .. "lantern_post",
			lantern_on = N .. "lantern_on",
		}) do
			cid[key] = minetest.get_content_id(name)
		end
		cid.palettes = { cid.wall_cream, cid.wall_ochre, cid.wall_terra,
			cid.wall_slate, cid.facade, cid.facade2 }

		-- Wie VoxelArea:index: 1-basiert (+1), sonst landet jeder Node
		-- 1 Node nach links (Karte gegenueber Spawn/Levelgrenzen verschoben).
		local pos_index = function(x, y, z)
			return (z - emin.z) * (emax.y - emin.y + 1) * (emax.x - emin.x + 1)
				+ (y - emin.y) * (emax.x - emin.x + 1)
				+ (x - emin.x) + 1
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

		-- Bordsteine: Buergersteig-Kante direkt an den Strassen (Kreuzungen
		-- bleiben Asphalt/Markierung)
		for _, r in ipairs(streets) do
			local edge = { r[1] - 1, r[2] + 1 }
			for _, e in ipairs(edge) do
				if e >= 0 and e <= size - 1 then
					for v = 0, size - 1 do
						if not in_ranges(v, streets) then
							set(lx(e), ground_y, lz(v), cid.curbs)
							set(lx(v), ground_y, lz(e), cid.curbs)
						end
					end
				end
			end
		end

		-- Gestrichelte Mittellinien auf den Strassen (nicht an Kreuzungen)
		for _, r in ipairs(streets) do
			local mid = r[1] + 3
			for v = 0, size - 1 do
				if not in_ranges(v, streets) then
					if v % 4 < 2 then
						set(lx(mid), ground_y, lz(v), cid.street_line)
						set(lx(v), ground_y, lz(mid), cid.street_line)
					end
				end
			end
		end

		-- Laternen auf dem Buergersteig neben den Strassen; Versatz 6 mod 12,
		-- damit sie nicht auf den Patrouillenlinien (Strassenmitte) stehen.
		local function place_lantern(x, z)
			if x < 0 or x > size - 1 or z < 0 or z > size - 1 then
				return
			end
			for h = 1, 3 do
				set(lx(x), ground_y + h, lz(z), cid.lantern_post)
			end
			set(lx(x), ground_y + 4, lz(z), cid.lantern_on)
		end
		for _, r in ipairs(streets) do
			local e0, e1 = r[1] - 1, r[2] + 1
			for v = 6, size - 1, 12 do
				place_lantern(e0, v)
				place_lantern(e1, v)
				place_lantern(v, e0)
				place_lantern(v, e1)
			end
		end

		-- Haeuserblocks: grosse Bloecke werden per Kopfsteinpflaster-Gassen
		-- (3 breit) in Viertel geteilt; jeder Teilblock wird Platz, Hof, Park
		-- oder Haus (Sockel, Fensterraster, Gesims, Dachrand).
		local center_block = nil
		local anchor = { x = streets[2][2] + 3, z = streets[2][2] + 3 }
		local leaves = {}
		local function split_block(bx0, bz0, bx1, bz1)
			local w, d = bx1 - bx0, bz1 - bz0
			local mx, mz = bx0 + math.floor(w / 2), bz0 + math.floor(d / 2)
			if w > 24 and d > 24 then
				for x = mx - 1, mx + 1 do
					for z = bz0, bz1 do
						set(lx(x), ground_y, lz(z), cid.cobble)
					end
				end
				for z = mz - 1, mz + 1 do
					for x = bx0, bx1 do
						set(lx(x), ground_y, lz(z), cid.cobble)
					end
				end
				split_block(bx0, bz0, mx - 2, mz - 2)
				split_block(mx + 2, bz0, bx1, mz - 2)
				split_block(bx0, mz + 2, mx - 2, bz1)
				split_block(mx + 2, mz + 2, bx1, bz1)
			elseif w > 24 then
				for x = mx - 1, mx + 1 do
					for z = bz0, bz1 do
						set(lx(x), ground_y, lz(z), cid.cobble)
					end
				end
				split_block(bx0, bz0, mx - 2, bz1)
				split_block(mx + 2, bz0, bx1, bz1)
			elseif d > 24 then
				for z = mz - 1, mz + 1 do
					for x = bx0, bx1 do
						set(lx(x), ground_y, lz(z), cid.cobble)
					end
				end
				split_block(bx0, bz0, bx1, mz - 2)
				split_block(bx0, mz + 2, bx1, bz1)
			else
				if bx0 <= anchor.x and anchor.x <= bx1
					and bz0 <= anchor.z and anchor.z <= bz1 then
					center_block = { bx0, bz0, bx1, bz1 }
				end
				leaves[#leaves + 1] = { bx0, bz0, bx1, bz1 }
			end
		end
		for bi, area in ipairs(areas) do
			split_block(area[1], area[2], area[3], area[4])
		end

		local function place_tree(x, z, r)
			local s = 1 + r(3) -- 1..3 hoch (r liefert 0..n-1)
			for h = 1, s do
				set(lx(x), ground_y + h, lz(z), cid.trunk)
			end
			for dy = 0, 1 do
				local y = ground_y + s + dy
				local rad = (dy == 0) and 1 or 0
				for dx = -rad, rad do
					for dz = -rad, rad do
						if not (dx == 0 and dz == 0 and dy == 0) then
							set(lx(x + dx), y, lz(z + dz), cid.leaves)
						end
					end
				end
			end
		end

		for _, area in ipairs(leaves) do
			local bx0, bz0, bx1, bz1 = area[1], area[2], area[3], area[4]
			local is_plaza = center_block ~= nil
				and area[1] == center_block[1] and area[2] == center_block[2]
				and area[3] == center_block[3] and area[4] == center_block[4]
			-- Gebaeude zuruecksetzen: breite Buergersteige an grossen
			-- Blocks, kleinere Blocks dichter an der Strasse.
			if not is_plaza then
				local inset = (area[3] - area[1] > 16 and area[4] - area[2] > 16)
					and 3 or 2
				bx0, bz0, bx1, bz1 = bx0 + inset, bz0 + inset,
					bx1 - inset, bz1 - inset
			end
			local r = rng_for(level_index, area[1] * 97 + area[2], 7)
			local kind = r(10)
			if is_plaza then
				-- Zentraler Platz: Pflaster, Randring, Laternen, Baeume
				for x = bx0, bx1 do
					for z = bz0, bz1 do
						set(lx(x), ground_y, lz(z), cid.cobble)
					end
				end
				for x = bx0, bx1 do
					set(lx(x), ground_y, lz(bz0), cid.cobble_trim)
					set(lx(x), ground_y, lz(bz1), cid.cobble_trim)
				end
				for z = bz0, bz1 do
					set(lx(bx0), ground_y, lz(z), cid.cobble_trim)
					set(lx(bx1), ground_y, lz(z), cid.cobble_trim)
				end
				local cx, cz = math.floor((bx0 + bx1) / 2),
					math.floor((bz0 + bz1) / 2)
				local corners = { { -3, -3 }, { 3, -3 }, { -3, 3 }, { 3, 3 } }
				for _, c in ipairs(corners) do
					if cx + c[1] > bx0 and cx + c[1] < bx1
						and cz + c[2] > bz0 and cz + c[2] < bz1 then
						place_tree(cx + c[1], cz + c[2], r)
					end
				end
			elseif kind < 2 then
				-- Hof: niedrige Mauer als Deckung, Boden aus Gras/Pflaster
				for x = bx0, bx1 do
					for z = bz0, bz1 do
						set(lx(x), ground_y, lz(z),
							((x + z) % 5 == 0) and cid.cobble or cid.courtyard)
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
				local cx, cz = math.floor((bx0 + bx1) / 2),
					math.floor((bz0 + bz1) / 2)
				if bx1 - bx0 >= 4 and bz1 - bz0 >= 4 then
					place_tree(cx, cz, r)
				end
			elseif kind == 9 and bx1 - bx0 >= 6 and bz1 - bz0 >= 6 then
				-- Park: Gras mit Kreuzwegen aus Pflaster, Hecke mit
				-- Durchgaengen an den Wegen, Baeume im Raster.
				for x = bx0, bx1 do
					for z = bz0, bz1 do
						set(lx(x), ground_y, lz(z), cid.grass)
					end
				end
				local cx = math.floor((bx0 + bx1) / 2)
				local cz = math.floor((bz0 + bz1) / 2)
				for x = bx0, bx1 do
					set(lx(x), ground_y, lz(cz), cid.cobble)
					set(lx(x), ground_y, lz(cz + 1), cid.cobble)
				end
				for z = bz0, bz1 do
					set(lx(cx), ground_y, lz(z), cid.cobble)
					set(lx(cx + 1), ground_y, lz(z), cid.cobble)
				end
				local function hedge(i, side)
					if side % 2 == 0 and (i == cx - bx0
						or i == cx - bx0 + 1) then
						return
					end
					if side % 2 == 1 and (i == cz - bz0
						or i == cz - bz0 + 1) then
						return
					end
					local hx, hz
					if side == 0 then
						hx, hz = bx0 + i, bz0
					elseif side == 1 then
						hx, hz = bx1, bz0 + i
					elseif side == 2 then
						hx, hz = bx0 + i, bz1
					else
						hx, hz = bx0, bz0 + i
					end
					set(lx(hx), ground_y + 1, lz(hz), cid.facade2)
				end
				for i = 0, bx1 - bx0 do
					hedge(i, 0)
					hedge(i, 2)
				end
				for i = 0, bz1 - bz0 do
					hedge(i, 1)
					hedge(i, 3)
				end
				for x = bx0 + 2, bx1 - 2, 4 do
					for z = bz0 + 2, bz1 - 2, 4 do
						if math.abs(x - cx) > 2 and math.abs(z - cz) > 2 then
							place_tree(x, z, r)
						end
					end
				end
			else
				-- Haus: Sockel, Fensterraster, Gesims, Tuerluecke; Innenhof
				-- mit Gras, Pflasterweg zur Tuer und Baum. 2-4 Stockwerke
				-- a 4 Nodes, oben Mansard-Dachrand aus Dachziegeln.
				local wall = cid.palettes[r(#cid.palettes) + 1]
				local height = (2 + r(3)) * 4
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
						set(lx(x), y, lz(bz0), wall)
						set(lx(x), y, lz(bz1), wall)
					end
					for z = bz0, bz1 do
						set(lx(bx0), y, lz(z), wall)
						set(lx(bx1), y, lz(z), wall)
					end
					-- Fensterraster: zwei Node hohe Fenster, teils erleuchtet
					-- (vor Gesims/Sockel, damit das Band oben gewinnt)
					if h >= 3 and h % 4 >= 2 then
						for i = 1, side_len - 1 do
							if i % 3 == 1 then
								local lit = (i + h) % 5 == 0
								local wcid = lit and cid.window_lit or cid.window
								local wx, wz = wall_coord(i, (gap_side + 2) % 4)
								local wx2, wz2 = wall_coord(i, gap_side)
								set(wx2, y, wz2, wcid)
								set(wx, y, wz, wcid)
							end
						end
					end
					-- Sockel im Erdgeschoss, Gesims oben
					if h == 1 or h == height then
						local band = (h == 1) and cid.rusticated or cid.cornice
						for x = bx0, bx1 do
							set(lx(x), y, lz(bz0), band)
							set(lx(x), y, lz(bz1), band)
						end
						for z = bz0, bz1 do
							set(lx(bx0), y, lz(z), band)
							set(lx(bx1), y, lz(z), band)
						end
					end
				end
				-- Dachrand: zwei abgestufte Ringe aus Dachziegeln
				for x = bx0, bx1 do
					set(lx(x), ground_y + height + 1, lz(bz0), cid.roof)
					set(lx(x), ground_y + height + 1, lz(bz1), cid.roof)
				end
				for z = bz0, bz1 do
					set(lx(bx0), ground_y + height + 1, lz(z), cid.roof)
					set(lx(bx1), ground_y + height + 1, lz(z), cid.roof)
				end
				if bx1 - bx0 >= 3 and bz1 - bz0 >= 3 then
					for x = bx0 + 1, bx1 - 1 do
						set(lx(x), ground_y + height + 2, lz(bz0 + 1), cid.roof)
						set(lx(x), ground_y + height + 2, lz(bz1 - 1), cid.roof)
					end
					for z = bz0 + 1, bz1 - 1 do
						set(lx(bx0 + 1), ground_y + height + 2, lz(z), cid.roof)
						set(lx(bx1 - 1), ground_y + height + 2, lz(z), cid.roof)
					end
				end
				-- Tuerluecke in der gewaehlten Wand, Pflasterweg in den Hof
				local inward = { { 0, 1 }, { -1, 0 }, { 0, -1 }, { 1, 0 } }
				local dxi = inward[gap_side + 1][1]
				local dzi = inward[gap_side + 1][2]
				for d = 0, 1 do
					local gx, gz = wall_coord(door_pos + d, gap_side)
					for h = 1, 2 do
						set(gx, ground_y + h, gz, cid.air)
					end
					for s = 1, math.min(4, math.max(bx1 - bx0, bz1 - bz0) - 2) do
						set(gx + dxi * s, ground_y, gz + dzi * s, cid.cobble)
					end
				end
				-- Innenhof-Boden: Gras mit Pflaster-Ring am Rand
				for x = bx0 + 1, bx1 - 1 do
					for z = bz0 + 1, bz1 - 1 do
						set(lx(x), ground_y, lz(z), cid.courtyard)
					end
				end
				local cx, cz = math.floor((bx0 + bx1) / 2),
					math.floor((bz0 + bz1) / 2)
				if bx1 - bx0 >= 5 and bz1 - bz0 >= 5 then
					for x = cx - 1, cx + 1 do
						for z = cz - 1, cz + 1 do
							set(lx(x), ground_y, lz(z), cid.grass)
						end
					end
					place_tree(cx, cz, r)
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
		-- Licht neu berechnen: Laternen und erleuchtete Fenster leuchten,
		-- Haeuser werfen Schatten (Stub im Test hat kein calc_lighting).
		if vm.calc_lighting then
			vm:calc_lighting()
		end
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
	local mid = function(r) return r[1] + 3 end
	local points = {}
	for _, sx in ipairs(streets) do
		for _, sz in ipairs(streets) do
			points[#points + 1] = vector.new(origin.x + mid(sx),
				agitator_mapgen.GROUND_Y + 1, origin.z + mid(sz))
		end
	end
	return points
end
