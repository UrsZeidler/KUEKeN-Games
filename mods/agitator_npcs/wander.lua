-- Agitator – Passanten-Bewegung und Wandern
-- Aus init.lua ausgelagert (Refactoring-Schritt der Qualitaetsoffensive,
-- Muster wie police_move/painter_path): node_walkable/body_base_y/
-- is_free_spot/is_reachable_spot, wander_target (Zielwahl mit Fallback-
-- Log-Throttle) sowie die on_step-Bloecke Stuck-Erkennung (stuck_step) und
-- Bewegung (move_step: Hindernis-Umgehung, Velocity/Yaw, Animationswechsel).
-- Modul-Zustand: fallback_log_timer (globaler Log-Throttle) und der pro
-- Level gecachte Aussenflaechen-BFS (navigation_cache). Der Timer wird ueber
-- decay() aus on_step heruntergezaehlt, damit die Reihenfolge des
-- urspruenglichen on_step erhalten bleibt. Load-Reihenfolge: init.lua
-- setzt agitator_npcs = {} und laedt diese Datei per dofile vor dem Rest;
-- init.lua greift ueber
-- agitator_npcs.wander zu.

local WALK_SPEED = 1.2
local HAPPY_SPEED = 1.9
-- Wie bei der Patrouille: haengt ein Passant laenger fest (Wand, Ecke,
-- blockierter Spawnpunkt), bekommt er ein neues Ziel.
local STUCK_SKIP_TIME = 1.5
local STUCK_MIN_MOVE = 0.3
-- Diagnose-Logging: max. eine Zeile je Kategorie und Passant pro Intervall.
local LOG_THROTTLE = 30.0
local fallback_log_timer = 0
local navigation_cache = {}

local function node_walkable(pos)
	local def = minetest.registered_nodes[minetest.get_node(pos).name]
	return def and def.walkable
		and not (def.groups and def.groups.npc_blocked)
end

-- Koerper-Basiszelle: Entities ruhen im Spiel bei y=0.5 (halb in der
-- Strassenplatte, siehe Polizisten-Log). +0.6 zeigt sicher in die
-- Luftzelle ueber der Strasse, ob das Entity bei 0.5 oder 1.0 steht.
local function body_base_y(pos)
	return math.floor(pos.y + 0.6)
end

-- Fuss- und Kopfnode an einer (Boden-)Position muessen frei sein, sonst
-- sperrt der Passant sich selbst ein (Gebaeude, Hof, Mauer).
local function is_free_spot(pos)
	local y = math.floor(pos.y + 0.6)
	if node_walkable(vector.new(pos.x, y, pos.z))
		or node_walkable(vector.new(pos.x, y + 1, pos.z)) then
		return false
	end
	return true
end

local function grounded_free_spot(pos)
	local y = body_base_y(pos)
	return is_free_spot(pos) and node_walkable(vector.new(
		math.floor(pos.x), y - 1, math.floor(pos.z)))
end

local function level_index_at(pos)
	for index, cfg in pairs(agitator_mapgen.LEVELS) do
		local origin = agitator_mapgen.level_origin(index)
		if pos.x >= origin.x and pos.x < origin.x + cfg.map.w
			and pos.z >= origin.z and pos.z < origin.z + cfg.map.h then
			return index
		end
	end
	return nil
end

local function navigation_data(level_index)
	local cfg = level_index and agitator_mapgen.LEVELS[level_index]
	if not cfg then
		return nil
	end
	local data = navigation_cache[level_index]
	if data and data.map == cfg.map then
		return data
	end
	data = {
		map = cfg.map,
		origin = agitator_mapgen.level_origin(level_index),
		w = cfg.map.w,
		h = cfg.map.h,
		components = {},
	}
	for z = 0, data.h - 1 do
		local px = (cfg.map.rows[z + 1] or ""):find("P", 1, true)
		if px then
			data.spawn = { x = px - 1, z = z }
			break
		end
	end
	navigation_cache[level_index] = data
	return data
end

local function local_cell(data, pos)
	local x = math.floor(pos.x - data.origin.x)
	local z = math.floor(pos.z - data.origin.z)
	if x < 0 or x >= data.w or z < 0 or z >= data.h then
		return nil
	end
	return x, z, z * data.w + x
end

local function component_for(data, home)
	local sx, sz, start_key
	if data.spawn then
		sx, sz = data.spawn.x, data.spawn.z
		start_key = sz * data.w + sx
	else
		sx, sz, start_key = local_cell(data, home)
	end
	if data.components[start_key] then
		return data.components[start_key]
	end
	local y = body_base_y(home)
	local function walkable(x, z)
		return grounded_free_spot(vector.new(
			data.origin.x + x, y, data.origin.z + z))
	end
	if not walkable(sx, sz) then
		return nil
	end
	local component = { [start_key] = true }
	local queue = { { sx, sz, start_key } }
	local head = 1
	while queue[head] do
		local cur = queue[head]
		head = head + 1
		for _, d in ipairs({ { 1, 0 }, { -1, 0 }, { 0, 1 }, { 0, -1 } }) do
			local nx, nz = cur[1] + d[1], cur[2] + d[2]
			if nx >= 0 and nx < data.w and nz >= 0 and nz < data.h then
				local key = nz * data.w + nx
				if not component[key] and walkable(nx, nz) then
					component[key] = true
					queue[#queue + 1] = { nx, nz, key }
				end
			end
		end
	end
	for _, cell in ipairs(queue) do
		data.components[cell[3]] = component
	end
	return component
end

local function is_reachable_spot(pos, level_index, home)
	if not level_index or not home then
		return is_free_spot(pos)
	end
	local data = navigation_data(level_index)
	if not data or body_base_y(pos) ~= body_base_y(home) then
		return false
	end
	local x, _, key = local_cell(data, pos)
	if not x or not grounded_free_spot(pos) then
		return false
	end
	local hx, _, home_key = local_cell(data, home)
	if not hx then
		return false
	end
	local component = component_for(data, home)
	return component ~= nil and component[home_key] == true
		and component[key] == true
end

local function reset_navigation(level_index)
	if level_index then
		navigation_cache[level_index] = nil
	else
		navigation_cache = {}
	end
end

-- Animationframes des person.b3d (police.b3d-Geometrie, Idle 0-24,
-- Walk 24-72 - gleiche verifizierte Pipeline wie beim Polizisten)
local ANIM_STAND = { x = 0, y = 24 }
local ANIM_WALK = { x = 24, y = 72 }

local function wander_target(self)
	local origin = self.home_origin
	local current = self.object:get_pos()
	local level_index = self.level_index or level_index_at(origin)
	local r = 24
	-- Ziele in Mauern/Gebaeuden sind nie erreichbar und lassen den
	-- Passanten an der Fassade kleben: nur freie Punkte akzeptieren.
	for _ = 1, 8 do
		local x = origin.x + math.random(-r, r)
		local z = origin.z + math.random(-r, r)
		local pos = vector.new(x, current.y, z)
		if is_reachable_spot(pos, level_index, origin) then
			return pos
		end
	end
	local fallback = vector.new(origin.x, current.y, origin.z)
	if not is_reachable_spot(fallback, level_index, origin) then
		fallback = vector.new(current.x, current.y, current.z)
	end
	if fallback_log_timer <= 0 then
		fallback_log_timer = LOG_THROTTLE
		minetest.log("warning", "[agitator] Passant: kein freies Wanderziel gefunden, Fallback "
			.. minetest.pos_to_string(fallback))
	end
	return fallback
end

-- Modul-Zustand fallback_log_timer wird aus on_step heraus gedecayed
-- (Reihenfolge wie im urspruenglichen on_step).
local function decay(dtime)
	fallback_log_timer = math.max(0, fallback_log_timer - dtime)
end

local function stuck_step(self, dtime, pos)
	-- Stuck-Erkennung (wie bei der Patrouille): bewegt sich der
	-- Passant ueber laengerere Zeit kaum, neues Ziel ziehen.
	self.stuck_timer = (self.stuck_timer or 0) + dtime
	if self.stuck_timer >= STUCK_SKIP_TIME then
		self.stuck_timer = 0
		local anchor = self.stuck_anchor
		if anchor then
			local moved = vector.distance(
				vector.new(pos.x, 0, pos.z),
				vector.new(anchor.x, 0, anchor.z))
			if moved < STUCK_MIN_MOVE then
				if self.still_log_timer <= 0 and TagAgitator.config.get("debug", false) then
					self.still_log_timer = LOG_THROTTLE
					local tdist = self.target
						and vector.distance(vector.new(self.target.x, 0,
							self.target.z), vector.new(pos.x, 0, pos.z)) or -1
					local vel = self.object:get_velocity()
					minetest.log("action", ("[agitator] Passant bewegt sich nicht bei %s (ziel_dist=%.1f, vel=%.2f/%.2f, happy=%s)")
						:format(minetest.pos_to_string(pos), tdist,
							vel.x, vel.z, tostring(self.happy)))
				end
				self.target = wander_target(self)
			end
		end
		self.stuck_anchor = pos
	end
end

local function move_step(self, pos)
	-- Einfaches Umherlaufen: Richtung Ziel, Hindernis -> neues Ziel.
	local speed = self.happy and HAPPY_SPEED or WALK_SPEED
	local target = self.target
	if not target then
		self.target = wander_target(self)
		return
	end
	local dir = vector.subtract(target, pos)
	dir.y = 0
	local dist = vector.length(dir)
	if dist < 0.5 then
		self.target = wander_target(self)
		return
	end
	dir = vector.normalize(dir)
	local front = vector.round(vector.add(pos, vector.multiply(dir, 0.7)))
	local base_y = body_base_y(pos)
	local feet = minetest.get_node(vector.new(front.x, base_y, front.z))
	local feet_def = minetest.registered_nodes[feet.name]
	local head = minetest.get_node(vector.new(front.x, base_y + 1, front.z))
	local head_def = minetest.registered_nodes[head.name]
	local ground = minetest.get_node(vector.new(front.x, base_y - 1, front.z))
	local ground_def = minetest.registered_nodes[ground.name]
	local ground_blocked = ground_def and ground_def.groups
		and ground_def.groups.npc_blocked
	if (feet_def and feet_def.walkable) or (head_def and head_def.walkable)
		or ground_blocked then
		if self.block_log_timer <= 0 and TagAgitator.config.get("debug", false) then
			self.block_log_timer = LOG_THROTTLE
			minetest.log("action", ("[agitator] Passant blockiert bei %s (fuss=%s, kopf=%s, ziel_dist=%.1f)")
				:format(minetest.pos_to_string(pos), feet.name, head.name, dist))
		end
		-- Wand: 90 Grad drehen; ist die gedrehte Richtung auch
		-- blockiert (Ecke), neues Ziel suchen statt zu pendeln
		dir = vector.new(dir.z, 0, -dir.x)
		local side = vector.round(vector.add(pos, vector.multiply(dir, 0.7)))
		if node_walkable(vector.new(side.x, base_y, side.z)) then
			self.target = wander_target(self)
		else
			local side_target = vector.add(pos, vector.multiply(dir, 6))
			local level_index = self.level_index or level_index_at(self.home_origin)
			if is_reachable_spot(side_target, level_index, self.home_origin) then
				self.target = side_target
			else
				self.target = wander_target(self)
			end
		end
		return
	end
	local vel = self.object:get_velocity()
	self.object:set_velocity(vector.new(dir.x * speed,
		math.max(vel.y, -2), dir.z * speed))
	self.object:set_yaw(math.atan2(-dir.x, dir.z))

	-- Animation nur bei Wechsel umstellen (FPS an Geschwindigkeit gekoppelt)
	local want = "walk"
	if vector.length(vector.new(vel.x, 0, vel.z)) < 0.1 then
		want = "stand"
	end
	if want ~= self.anim then
		self.anim = want
		if want == "walk" then
			self.object:set_animation(ANIM_WALK,
				math.floor(speed * 15), 0)
		else
			self.object:set_animation(ANIM_STAND, 15, 0)
		end
	end
end

agitator_npcs.wander = {
	ANIM_STAND = ANIM_STAND,
	ANIM_WALK = ANIM_WALK,
	is_free_spot = is_free_spot,
	is_reachable_spot = is_reachable_spot,
	reset_navigation = reset_navigation,
	wander_target = wander_target,
	decay = decay,
	stuck_step = stuck_step,
	move_step = move_step,
}
