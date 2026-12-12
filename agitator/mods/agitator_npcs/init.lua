-- Agitator – Passanten
-- Traurige Fussgaenger streifen durch die Strassen. Kommen sie in die Naehe
-- eines Graffitis, werden sie aufgehellt (Texturwechsel, schnellerer Gang)
-- und bleiben solange gluecklich, bis das Graffiti (z. B. nach einer
-- Verhaftung) entfernt wurde.

agitator_npcs = {}

local MODPATH = minetest.get_modpath("agitator_npcs")
local HAPPY_RADIUS = 12
local CHECK_INTERVAL = 1.0
local WALK_SPEED = 1.2
local HAPPY_SPEED = 1.9

-- Skin-Varianten aus textures/ einsammeln (agitator_person_sad_N /
-- agitator_person_happy_N, siehe tools/gen_textures.py)
local sad_textures, happy_textures = {}, {}
for _, fname in ipairs(minetest.get_dir_list(MODPATH .. "/textures", false)) do
	if fname:find("^agitator_person_sad_") then
		sad_textures[#sad_textures + 1] = fname
	elseif fname:find("^agitator_person_happy_") then
		happy_textures[#happy_textures + 1] = fname
	end
end
if #sad_textures == 0 then
	sad_textures[1] = "agitator_person_sad.png"
end
if #happy_textures == 0 then
	happy_textures[1] = "agitator_person_happy.png"
end

-- Animationframes des person.b3d (police.b3d-Geometrie, Idle 0-24,
-- Walk 24-72 - gleiche verifizierte Pipeline wie beim Polizisten)
local ANIM_STAND = { x = 0, y = 24 }
local ANIM_WALK = { x = 24, y = 72 }

local function count_graffiti_near(pos, radius)
	local storage = TagAgitator and TagAgitator.graffiti
		and TagAgitator.graffiti.storage
	if not storage then
		return 0
	end
	local count = 0
	for _, entry in pairs(storage) do
		local d = vector.distance(
			vector.new(entry.pos.x, entry.pos.y, entry.pos.z), pos)
		if d <= radius then
			count = count + 1
			if count >= 1 then
				break
			end
		end
	end
	return count
end

local function wander_target(self)
	local origin = self.home_origin
	local r = 24
	local x = origin.x + math.random(-r, r)
	local z = origin.z + math.random(-r, r)
	return vector.new(x, self.object:get_pos().y, z)
end

minetest.register_entity("agitator_npcs:passant", {
	initial_properties = {
		physical = true,
		collide_with_objects = false,
		collisionbox = { -0.3, 0, -0.3, 0.3, 1.7, 0.3 },
		visual = "mesh",
		mesh = "person.b3d",
		textures = { sad_textures[1] },
		visual_size = { x = 0.9, y = 0.9 },
		hp_max = 10,
		gravity = 1,
	},

	static_save = false,

	on_activate = function(self, staticdata)
		if staticdata and staticdata ~= "" then
			local parts = string.split(staticdata, ",")
			if parts[1] then
				self.home_origin = vector.new(
					tonumber(parts[1]) or 0, tonumber(parts[2]) or 0,
					tonumber(parts[3]) or 0)
			end
		end
		if not self.home_origin then
			self.home_origin = self.object:get_pos()
		end
		self._texture = sad_textures[math.random(#sad_textures)]
		self.object:set_properties({ textures = { self._texture } })
		-- Schwerkraft explizit setzen (wie bei der Patrouille): ohne
		-- Beschleunigung blieben Passanten auf Spawnhoehe stehen und
		-- wirkten, als schwebten sie ueber dem Boden.
		self.object:set_acceleration(vector.new(0, -9.81, 0))
		self.object:set_velocity(vector.new(0, 0, 0))
		self.check_timer = math.random() * CHECK_INTERVAL
		self.anim = "stand"
		self.object:set_animation(ANIM_STAND, 15, 0)
	end,

	get_staticdata = function(self)
		local o = self.home_origin or vector.new(0, 0, 0)
		return ("%d,%d,%d"):format(math.floor(o.x), math.floor(o.y),
			math.floor(o.z))
	end,

	on_step = function(self, dtime)
		local pos = self.object:get_pos()
		if not pos then
			return
		end

		self.check_timer = self.check_timer - dtime
		if self.check_timer <= 0 then
			self.check_timer = CHECK_INTERVAL
			local near = count_graffiti_near(pos, HAPPY_RADIUS)
			if (near > 0) ~= self.happy then
				self.happy = near > 0
				local list = self.happy and happy_textures or sad_textures
				self._texture = list[math.random(#list)]
				self.object:set_properties({
					textures = { self._texture },
				})
			end
			if math.random() < 0.25 then
				self.target = wander_target(self)
			end
		end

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
		local feet = minetest.get_node(vector.new(front.x, math.floor(pos.y + 0.1), front.z))
		local feet_def = minetest.registered_nodes[feet.name]
		local head = minetest.get_node(vector.new(front.x, math.floor(pos.y + 1.1), front.z))
		local head_def = minetest.registered_nodes[head.name]
		if (feet_def and feet_def.walkable) or (head_def and head_def.walkable) then
			-- Wand: 90 Grad drehen und neuen Zielpunkt suchen
			dir = vector.new(dir.z, 0, -dir.x)
			local p = self.object:get_pos()
			self.target = vector.add(vector.new(p.x, p.y, p.z),
				vector.multiply(dir, 6))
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
	end,
})

-- Spawnt n Passanten auf Strassenpunkten des Levels.
function agitator_npcs.spawn_civilians(level_index, count)
	local points = agitator_mapgen.street_points(level_index)
	if #points == 0 then
		minetest.log("warning", "[agitator] spawn_civilians: keine Strassenpunkte")
		return 0
	end
	local spawned = 0
	math.randomseed(level_index * 7919 + 13)
	for i = 1, count do
		local base = points[(i - 1) % #points + 1]
		local pos = vector.offset(base, math.random(-6, 6), 0, math.random(-6, 6))
		local obj = minetest.add_entity(pos, "agitator_npcs:passant",
			("%d,%d,%d"):format(base.x, base.y, base.z))
		if obj then
			spawned = spawned + 1
		end
	end
	minetest.log("action", ("[agitator] %d/%d Passanten gespawnt (Modell=%s, Texturen=%d)")
		:format(spawned, count, "person.b3d", #sad_textures))
	return spawned
end

-- Entfernt alle Passanten im Umkreis (Levelwechsel/-reset).
function agitator_npcs.remove_near(pos, radius)
	local removed = 0
	for _, obj in ipairs(minetest.get_objects_inside_radius(pos, radius)) do
		local ent = obj and obj:get_luaentity()
		if ent and ent.name == "agitator_npcs:passant" then
			obj:remove()
			removed = removed + 1
		end
	end
	return removed
end
