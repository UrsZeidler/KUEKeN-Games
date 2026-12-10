-- Lunati – Graffiti
-- Spruehdose, Sprueh-Vorgang mit Abbruch bei Schaden, Decal-Entities,
-- Anti-Spam-Regel und Persistenz ueber mod_storage.

Lunati.graffiti = {}

Lunati.graffiti.storage = {}
Lunati.graffiti.objects = {}
Lunati.graffiti.cooldowns = {}
Lunati.graffiti.active = {}

local mod_storage = minetest.get_mod_storage()
local STORAGE_KEY = "graffiti"

local SYMBOL_TEXTURE = "symbol_100mm.png"
local FALLBACK_TEXTURE = "[combine:16x16:0,0=blank.png^[colorize:#ff0000:200"
local DECAL_OFFSET = 0.51

local symbol_path = minetest.get_modpath("lunati") .. "/textures/symbol_100mm.png"
local file = io.open(symbol_path, "r")
local decal_texture
if file then
	file:close()
	decal_texture = SYMBOL_TEXTURE
else
	decal_texture = FALLBACK_TEXTURE
	minetest.log("warning", "[lunati] textures/symbol_100mm.png fehlt – " ..
		"verwende Fallback-Textur.")
end

local function pos_key(pos)
	return minetest.pos_to_string(pos)
end

minetest.register_entity("lunati:graffiti_decal", {
	initial_properties = {
		physical = false,
		collisionbox = { 0, 0, 0, 0, 0, 0 },
		visual = "upright_sprite",
		textures = { decal_texture },
		visual_size = { x = 1, y = 1 },
	},

	static_save = false,

	on_activate = function(self, staticdata)
		if staticdata and staticdata ~= "" then
			self.object:set_properties({ textures = { staticdata } })
		end
	end,

	get_staticdata = function(self)
		local props = self.object:get_properties()
		return (props.textures and props.textures[1]) or decal_texture
	end,
})

function Lunati.graffiti.spawn_decal(pos, dir, texture)
	local obj = minetest.add_entity(pos, "lunati:graffiti_decal",
		texture or decal_texture)
	if obj then
		obj:set_yaw(math.atan2(-dir.x, dir.z))
	end
	return obj
end

-- TODO(spec): Abschnitt 6.3 nennt JSON-Serialisierung, Abschnitt 6.5
-- minetest.serialize – implementiert ist 6.5 (minetest.serialize).
function Lunati.graffiti.persist()
	mod_storage:set_string(STORAGE_KEY, minetest.serialize(Lunati.graffiti.storage))
end

function Lunati.graffiti.load()
	local data = mod_storage:get_string(STORAGE_KEY)
	if data ~= "" then
		local ok, result = pcall(minetest.deserialize, data)
		if ok and type(result) == "table" then
			Lunati.graffiti.storage = result
		else
			minetest.log("warning", "[lunati] Gespeicherte Graffiti konnten " ..
				"nicht gelesen werden – Start mit leerem Speicher.")
		end
	end
end

function Lunati.graffiti.place_graffiti(pos, dir, player_name)
	local key = pos_key(pos)
	if Lunati.graffiti.storage[key] then
		if player_name then
			minetest.chat_send_player(player_name, "Hier ist schon ein Symbol.")
		end
		return false
	end
	if player_name and minetest.is_protected(pos, player_name) then
		minetest.record_protection_violation(pos, player_name)
		if player_name then
			minetest.chat_send_player(player_name, "Dieses Gebiet ist geschuetzt.")
		end
		return false
	end
	Lunati.graffiti.storage[key] = {
		pos = { x = pos.x, y = pos.y, z = pos.z },
		dir = { x = dir.x, y = dir.y, z = dir.z },
		owner = player_name,
		time = os.time(),
	}
	local decal_pos = vector.add(pos, vector.multiply(dir, DECAL_OFFSET))
	Lunati.graffiti.objects[key] = Lunati.graffiti.spawn_decal(decal_pos, dir)
	Lunati.graffiti.persist()
	return true
end

function Lunati.graffiti.remove_entry(key)
	local obj = Lunati.graffiti.objects[key]
	if obj and obj:get_pos() then
		obj:remove()
	end
	Lunati.graffiti.objects[key] = nil
	Lunati.graffiti.storage[key] = nil
end

function Lunati.graffiti.remove_nearby(pos, radius)
	radius = radius or 30
	local removed = 0
	for key, entry in pairs(Lunati.graffiti.storage) do
		local entry_pos = vector.new(entry.pos.x, entry.pos.y, entry.pos.z)
		if vector.distance(entry_pos, pos) <= radius then
			Lunati.graffiti.remove_entry(key)
			removed = removed + 1
		end
	end
	if removed > 0 then
		Lunati.graffiti.persist()
	end
	return removed
end

function Lunati.graffiti.clear_all()
	local removed = 0
	for key in pairs(Lunati.graffiti.storage) do
		Lunati.graffiti.remove_entry(key)
		removed = removed + 1
	end
	Lunati.graffiti.persist()
	return removed
end

function Lunati.graffiti.respawn_all()
	for key, entry in pairs(Lunati.graffiti.storage) do
		local existing = Lunati.graffiti.objects[key]
		if not (existing and existing:get_pos()) then
			local pos = vector.new(entry.pos.x, entry.pos.y, entry.pos.z)
			local dir = vector.new(entry.dir.x, entry.dir.y, entry.dir.z)
			local decal_pos = vector.add(pos, vector.multiply(dir, DECAL_OFFSET))
			Lunati.graffiti.objects[key] =
				Lunati.graffiti.spawn_decal(decal_pos, dir)
		end
	end
end

function Lunati.graffiti.cancel_spray(player)
	local name = player:get_player_name()
	local job = Lunati.graffiti.active[name]
	if not job or job.finished then
		return
	end
	job.finished = true
	Lunati.graffiti.active[name] = nil
	local p = minetest.get_player_by_name(name)
	if p then
		p:set_physics_override({ speed = job.old_speed })
	end
	Lunati.hud.hide_progress(p)
	minetest.chat_send_player(name,
		minetest.colorize("#ffaa00", "Spruehvorgang abgebrochen."))
end

function Lunati.graffiti.on_use_spray(itemstack, user, pointed_thing)
	if not user or not user:is_player() then
		return itemstack
	end
	if pointed_thing.type ~= "node" then
		return itemstack
	end
	local name = user:get_player_name()
	local now = os.time()
	if (Lunati.graffiti.cooldowns[name] or 0) > now then
		minetest.chat_send_player(name, "Noch nicht bereit.")
		return itemstack
	end
	local node_pos = pointed_thing.under
	if minetest.is_protected(node_pos, name) then
		minetest.record_protection_violation(node_pos, name)
		minetest.chat_send_player(name, "Dieses Gebiet ist geschuetzt.")
		return itemstack
	end
	local face_dir = vector.direction(pointed_thing.under, pointed_thing.above)
	if vector.length(face_dir) < 0.01 then
		return itemstack
	end
	face_dir = vector.normalize(face_dir)

	local duration = Lunati.config.spray_duration
	local cooldown = Lunati.config.spray_cooldown
	Lunati.graffiti.cooldowns[name] =
		now + math.ceil(duration + cooldown)

	local old_speed = user:get_physics_override().speed or 1
	local job = { finished = false, old_speed = old_speed }
	Lunati.graffiti.active[name] = job

	user:set_physics_override({ speed = 0 })
	Lunati.hud.show_progress(user, duration)

	minetest.after(duration, function()
		if job.finished then
			return
		end
		job.finished = true
		Lunati.graffiti.active[name] = nil
		local p = minetest.get_player_by_name(name)
		if p then
			p:set_physics_override({ speed = old_speed })
		end
		Lunati.hud.hide_progress(p)
		if Lunati.graffiti.place_graffiti(node_pos, face_dir, name) then
			minetest.chat_send_player(name, "Symbol gesprueht.")
		end
	end)
	return itemstack
end

minetest.register_craftitem("lunati:spray_can", {
	description = "Spruehdose (Symbol)",
	inventory_image = "spray_can.png",
	stack_max = 1,
	on_use = Lunati.graffiti.on_use_spray,
	on_place = Lunati.graffiti.on_use_spray,
})

minetest.register_on_player_hpchange(function(player, hp_change)
	if player and player:is_player() then
		local name = player:get_player_name()
		local job = Lunati.graffiti.active[name]
		if job and not job.finished then
			Lunati.graffiti.cancel_spray(player)
		end
	end
	return hp_change
end, false)

minetest.register_on_leaveplayer(function(player)
	local name = player:get_player_name()
	Lunati.graffiti.active[name] = nil
end)
