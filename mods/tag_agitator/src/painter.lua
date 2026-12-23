-- TagAgitator – Maler
-- Kommt ein Polizist an einem gespruehten Symbol vorbei, ruft er den Maler.
-- Der spawnt in der Naehe, geht zum Symbol, uebertuencht es (Decal und
-- Storage-Eintrag weg, Level-Score runter) und geht danach zum Spawnpunkt
-- zurueck.

TagAgitator.painter = {}

local CALL_RADIUS_DEFAULT = 3.0
local WALK_SPEED_DEFAULT = 1.6
local PAINT_TIME_DEFAULT = 20.0
-- Maler kommt aus einiger Entfernung: ~20 Bloecke Anfahrt.
local SPAWN_DIST_MIN = 18
local SPAWN_DIST_MAX = 22
local SPAWN_TRIES = 24
local TIMEOUT = 60
local LEAVE_TIMEOUT = 60

-- Symbol-Key -> true, waehrend ein Maler unterwegs ist
local summoned = {}

local function call_radius()
	local v = TagAgitator.config.painter_call_radius
	if not v or v <= 0 then
		return CALL_RADIUS_DEFAULT
	end
	return v
end

local function walk_speed()
	local v = TagAgitator.config.painter_speed
	if not v or v <= 0 then
		return WALK_SPEED_DEFAULT
	end
	return v
end

local function paint_time()
	local v = TagAgitator.config.painter_paint_time
	if not v or v <= 0 then
		return PAINT_TIME_DEFAULT
	end
	return v
end

-- Painter-Skin: eigene Overalls-Textur; fehlt sie, weisser Fallback.
local painter_texture = "agitator_painter.png"
local painter_file = io.open(
	minetest.get_modpath("tag_agitator") .. "/textures/" .. painter_texture, "r")
if painter_file then
	painter_file:close()
else
	painter_texture = "[combine:16x16:0,0=blank.png^[colorize:#eeeeee:200"
	minetest.log("warning", "[tag_agitator] textures/agitator_painter.png " ..
		"fehlt – Maler verwendet Fallback-Textur.")
end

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
	if #route == 0 then
		return nil
	end
	return route
end

local ANIM_STAND = { x = 0, y = 24 }
local ANIM_WALK = { x = 24, y = 72 }

local function set_anim(self, anim)
	if self.anim_name ~= anim then
		self.anim_name = anim
		self.object:set_animation(anim == "walk" and ANIM_WALK or ANIM_STAND,
			15, 0)
	end
end

-- Rueckweg starten: Ziel ist der urspruengliche Spawnpunkt.
local function start_leaving(self)
	self.leaving = true
	self.leave_age = 0
	set_anim(self, "walk")
	minetest.log("action", ("[tag_agitator] Maler hat Symbol %s fertig, geht zurueck")
		:format(self.key or "?"))
end

-- Ein Bewegungsschritt (x/z) mit Seitwaerts-Ausweichen;
-- genutzt fuer Hin- und Rueckweg.
local function walk_step(self, target, dtime)
	local pos = self.object:get_pos()
	local dir = vector.subtract(
		vector.new(target.x, 0, target.z),
		vector.new(pos.x, 0, pos.z))
	dir = vector.normalize(dir)
	local step = walk_speed() * dtime
	local new = vector.add(
		vector.new(pos.x, 0, pos.z), vector.multiply(dir, step))
	new.y = pos.y
	if free_spot(new) then
		self.object:set_pos(new)
		self.object:set_yaw(math.atan2(-dir.x, dir.z))
		set_anim(self, "walk")
	else
		-- blockiert: seitlich ausweichen, sonst stehen bleiben
		local side = vector.new(-dir.z, 0, dir.x)
		local alt = vector.add(
			vector.new(pos.x, 0, pos.z), vector.multiply(side, step))
		alt.y = pos.y
		if free_spot(alt) then
			self.object:set_pos(alt)
			set_anim(self, "walk")
		else
			set_anim(self, "stand")
		end
	end
end

local function paint_symbol(self, sym_pos)
	TagAgitator.graffiti.remove_entry(self.key)
	TagAgitator.graffiti.persist()
	summoned[self.key] = nil
	-- Score nur fuer gezaehlte Symbole: Position des Symbols selbst
	-- (nicht den Front-Punkt) melden.
	if agitator and agitator.remove_symbol then
		agitator.remove_symbol(sym_pos)
	end
	minetest.log("action", ("[tag_agitator] Maler hat Symbol %s entfernt")
		:format(self.key))
end

minetest.register_entity("tag_agitator:painter", {
	initial_properties = {
		physical = true,
		collide_with_objects = false,
		collisionbox = { -0.3, 0, -0.3, 0.3, 1.7, 0.3 },
		visual = "mesh",
		mesh = "person.b3d",
		textures = { painter_texture },
		visual_size = { x = 0.9, y = 0.9 },
		hp_max = 10,
		gravity = 1,
		-- static_save gehoert in initial_properties: ausserhalb ist
		-- deprecated und warnt bei jedem Spawn (Spiel-Log 2026-12-19).
		static_save = false,
	},

	on_activate = function(self, staticdata)
		self.key = staticdata
		self.painting = 0
		self.age = 0
		self.route = nil
		self.route_index = 1
		self.blocked_time = 0
		self.last_walk_pos = nil
		self.anim_name = "stand"
		self.object:set_acceleration(vector.new(0, -9.81, 0))
		self.object:set_animation(ANIM_STAND, 15, 0)
		minetest.log("action", ("[tag_agitator] Maler unterwegs zu Symbol %s")
			:format(self.key or "?"))
	end,

	-- Schlag eines Spielers: der Maler ruft die Polizei, die aus allen
	-- Ecken zu ihm eilt (siehe TagAgitator.police.alarm_at).
	-- Wie die Polizei- und Passanten-Hooks sind gefangene Schlager
	-- ausgeschlossen (Review PR #64, Defence in Depth) - der Guard
	-- fehlte hier bisher.
	on_punch = function(self, puncher)
		if puncher and puncher:is_player()
				and not (TagAgitator.captured
					and TagAgitator.captured.is_captured(puncher:get_player_name()))
				and TagAgitator.police and TagAgitator.police.alarm_at then
			TagAgitator.police.alarm_at(self.object:get_pos())
		end
	end,

	on_step = function(self, dtime)
		local pos = self.object:get_pos()
		if not pos then
			return
		end
		self.age = (self.age or 0) + dtime
		-- Rueckweg: nach getaner Arbeit geht der Maler zurueck zum
		-- Spawnpunkt (wie er gekommen ist) und loescht sich erst dort.
		if self.leaving then
			self.leave_age = (self.leave_age or 0) + dtime
			local home = self.spawn_pos
			if not home or self.leave_age > LEAVE_TIMEOUT then
				self.object:remove()
				return
			end
			local dist_home = vector.distance(
				vector.new(pos.x, 0, pos.z),
				vector.new(home.x, 0, home.z))
			if dist_home < 1.0 then
				self.object:remove()
				return
			end
			walk_step(self, home, dtime)
			return
		end
		local entry = TagAgitator.graffiti.storage[self.key]
		if not entry then
			-- Symbol inzwischen anderweitig entfernt (z. B. clear_all):
			-- nichts mehr zu tun, abhauen.
			summoned[self.key] = nil
			self.object:remove()
			return
		end

		-- Zielpunkt: freie Seite des Symbols (pos + dir), nicht die
		-- Wand selbst - sonst steht der Maler halb in der Fassade. Bei
		-- Boden-/Decken-Symbolen (dir rein vertikal) bleibt es die
		-- Symbol-Position in xz.
		local target = vector.new(
			entry.pos.x + (entry.dir.x or 0), entry.pos.y,
			entry.pos.z + (entry.dir.z or 0))
		local sym_pos = vector.new(entry.pos.x, entry.pos.y, entry.pos.z)

		if self.painting > 0 then
			self.painting = self.painting - dtime
			if self.painting <= 0 then
				paint_symbol(self, sym_pos)
				start_leaving(self)
			end
			return
		end

		-- Festgelaufen (z. B. in einer Nische): nach TIMEOUT notfalls
		-- aus der Entfernung uebertuenchen, damit er nicht ewig steht.
		if self.age > TIMEOUT then
			paint_symbol(self, sym_pos)
			start_leaving(self)
			return
		end

		local dist = vector.distance(
			vector.new(pos.x, 0, pos.z), vector.new(target.x, 0, target.z))
		if dist < 0.8 then
			self.painting = paint_time()
			set_anim(self, "stand")
			return
		end

		-- Festhaengen erkennen: bewegt sich der Maler nicht, Route vom
		-- aktuellen Standpunkt neu berechnen (nil = direkt laufen, der
		-- TIMEOUT-Uebermal-Fallback greift weiter hinten).
		self.last_walk_pos = self.last_walk_pos or pos
		local moved = vector.distance(
			vector.new(pos.x, 0, pos.z),
			vector.new(self.last_walk_pos.x, 0, self.last_walk_pos.z))
		if moved < 0.01 then
			self.blocked_time = (self.blocked_time or 0) + dtime
			if self.blocked_time >= 3 then
				self.blocked_time = 0
				self.route = find_path(pos, target)
				self.route_index = 1
			end
		else
			self.blocked_time = 0
		end
		self.last_walk_pos = pos

		local route = self.route
		if route then
			local wp = route[self.route_index]
			if not wp then
				walk_step(self, target, dtime)
			else
				local dxz = vector.distance(
					vector.new(pos.x, 0, pos.z),
					vector.new(wp.x, 0, wp.z))
				if dxz < 0.6 then
					self.route_index = self.route_index + 1
				else
					walk_step(self, wp, dtime)
				end
			end
		else
			walk_step(self, target, dtime)
		end
	end,
})

function TagAgitator.painter.is_summoned(key)
	return summoned[key] == true
end

-- Wegsuche fuer Tests/Debug sichtbar (BFS ueber begehbare Zellen).
function TagAgitator.painter.find_path(from_pos, to_pos)
	return find_path(from_pos, to_pos)
end

function TagAgitator.painter.clear_summon(key)
	summoned[key] = nil
end

-- Freien Spawnpunkt ~20 Bloecke vom Symbol suchen. Auch die Hoehe
-- variieren: Symbole sitzen an Waenden, deren y nicht auf Strassenhoehe
-- liegt - ohne Y-Scan landen alle Kandidaten in Fassaden.
local function find_spawn_pos(entry, caller_pos)
	local base_y = entry.pos.y
	local ys = { base_y }
	if caller_pos then
		ys[#ys + 1] = caller_pos.y
	end
	for d = 1, 3 do
		ys[#ys + 1] = base_y + d
		ys[#ys + 1] = base_y - d
	end
	for _ = 1, 24 do
		local angle = math.random() * math.pi * 2
		local dist = SPAWN_DIST_MIN
			+ math.random() * (SPAWN_DIST_MAX - SPAWN_DIST_MIN)
		local cx = entry.pos.x + math.cos(angle) * dist
		local cz = entry.pos.z + math.sin(angle) * dist
		for _, y in ipairs(ys) do
			local candidate = vector.new(cx, y, cz)
			if free_spot(candidate) then
				return candidate
			end
		end
	end
	return nil
end

-- Polizist ruft: naechstes noch nicht beauftragtes Symbol im Umkreis.
-- Kein Spawnpunkt in ~20 Bloecken Entfernung? Nichts tun - der Polizist
-- ruft beim naechsten Check erneut (kein Spawn direkt am Symbol).
function TagAgitator.painter.summon_near(pos)
	local storage = TagAgitator.graffiti.storage
	if not storage then
		return false
	end
	local radius = call_radius()
	local best_key, best_entry, best_d
	for key, entry in pairs(storage) do
		if not summoned[key] then
			local sp = vector.new(entry.pos.x, entry.pos.y, entry.pos.z)
			local d = vector.distance(sp, pos)
			if d <= radius and (not best_d or d < best_d) then
				best_key, best_entry, best_d = key, entry, d
			end
		end
	end
	if not best_key then
		return false
	end
	local spawn_pos = find_spawn_pos(best_entry, pos)
	if not spawn_pos then
		return false
	end
	summoned[best_key] = true
	local obj = minetest.add_entity(spawn_pos, "tag_agitator:painter", best_key)
	if not obj then
		summoned[best_key] = nil
		return false
	end
	if obj:get_luaentity() then
		local ent = obj:get_luaentity()
		ent.spawn_pos = spawn_pos
		-- Route zum Symbol vorausberechnen (BFS ueber begehbare Zellen),
		-- damit der Maler nicht an der ersten Ecke stecken bleibt.
		local entry = best_entry
		local target = vector.new(
			entry.pos.x + (entry.dir.x or 0), spawn_pos.y,
			entry.pos.z + (entry.dir.z or 0))
		ent.route = find_path(spawn_pos, target)
		ent.route_index = 1
		if not ent.route then
			minetest.log("action", ("[tag_agitator] Maler: keine Route zu " ..
				"Symbol %s - laeuft direkt (Timeout-Fallback)")
				:format(best_key))
		end
	end
	minetest.log("action", ("[tag_agitator] Polizist ruft Maler zu Symbol %s " ..
		"(spawn %s)"):format(best_key, minetest.pos_to_string(spawn_pos)))
	return true
end
