-- TagAgitator – Graffiti
-- Spruehdose, Sprueh-Vorgang mit Abbruch bei Schaden, Decal-Entities,
-- Anti-Spam-Regel und Persistenz ueber mod_storage.

local S = minetest.get_translator("tag_agitator")
TagAgitator.graffiti = {}

TagAgitator.graffiti.storage = {}
TagAgitator.graffiti.objects = {}
TagAgitator.graffiti.cooldowns = {}
TagAgitator.graffiti.active = {}

local mod_storage = minetest.get_mod_storage()
local STORAGE_KEY = "graffiti"

local SYMBOL_TEXTURE = "symbol_100mm.png"
local FALLBACK_TEXTURE = "[combine:16x16:0,0=blank.png^[colorize:#ff0000:200"
local DECAL_OFFSET = 0.51
local SOUND_MAX_HEAR_DISTANCE = 25
-- Spruehen bricht ab, wenn der Spieler sich deutlich dreht (das Symbol
-- waere sonst am Block der Start-Blickrichtung, egal wohin man schaut).
local SPRAY_TURN_ABORT = math.rad(30)

local symbol_path = minetest.get_modpath("tag_agitator") .. "/textures/symbol_100mm.png"
local file = io.open(symbol_path, "r")
local decal_texture
if file then
	file:close()
	decal_texture = SYMBOL_TEXTURE
else
	decal_texture = FALLBACK_TEXTURE
	minetest.log("warning", "[tag_agitator] textures/symbol_100mm.png fehlt – " ..
		"verwende Fallback-Textur.")
end

local function sound_file_exists(name)
	if name == "" then
		return false
	end
	local path = minetest.get_modpath("tag_agitator") .. "/sounds/" .. name .. ".ogg"
	local sound_file = io.open(path, "rb")
	if sound_file then
		sound_file:close()
		return true
	end
	return false
end

-- Hand-Wackeln waehrend des Schuettelns: relative Rotations-Overrides auf dem
-- Arm-Knochen (erste-Person-Hand ist der Arm des Spielermodells). Absichtlich
-- "Arm_Right" statt Mineclonias "Arm_Right_Pitch_Control" – jenen setzt
-- mcl_player jeden Globalstep selbst und wuerde unser Override ueberschreiben.
-- absolute=false laesst den Override ueber der Animation/mcl_player-Pose liegen.
local WOBBLE_BONE = "Arm_Right"
local WOBBLE_INTERVAL = 0.1
local WOBBLE_HZ = 3.0
local WOBBLE_AMPLITUDE = math.rad(15)

local function wobble_clear(player_name)
	local p = minetest.get_player_by_name(player_name)
	if p and p.set_bone_override then
		p:set_bone_override(WOBBLE_BONE, nil)
	end
end

local function wobble_start(job, player_name)
	if not job or job.wobble_active then
		return
	end
	local probe = minetest.get_player_by_name(player_name)
	if not probe or not probe.set_bone_override then
		return
	end
	job.wobble_active = true
	local t = 0
	local function tick()
		if not job.wobble_active then
			return
		end
		local p = minetest.get_player_by_name(player_name)
		if not p then
			job.wobble_active = false
			return
		end
		t = t + WOBBLE_INTERVAL
		local angle = math.sin(t * math.pi * 2 * WOBBLE_HZ) * WOBBLE_AMPLITUDE
		p:set_bone_override(WOBBLE_BONE, {
			rotation = {
				vec = vector.new(angle, 0, angle * 0.4),
				interpolation = WOBBLE_INTERVAL,
				absolute = false,
			},
		})
		minetest.after(WOBBLE_INTERVAL, tick)
	end
	minetest.after(WOBBLE_INTERVAL, tick)
end

local VIEWMODEL_TEXTURE = "spray_can_shake.png"

local function viewmodel_start(job, user, itemstack)
	if not job or job.viewmodel_active or not user or not user:is_player()
			or not user.get_wield_list or not user.get_wield_index then
		return
	end
	local stack = itemstack
	if not stack or not stack.get_meta then
		stack = user:get_wielded_item()
	end
	if not stack or not stack.get_meta or not stack.get_name
			or stack:get_name() ~= "tag_agitator:spray_can" then
		return
	end
	local list = user:get_wield_list()
	local index = user:get_wield_index()
	local inventory = user:get_inventory()
	if not list or not index or not inventory or not inventory.set_stack then
		return
	end
	local meta = stack:get_meta()
	local previous_image = meta:get_string("wield_image")
	meta:set_string("wield_image", VIEWMODEL_TEXTURE)
	inventory:set_stack(list, index, stack)
	job.viewmodel_active = true
	job.viewmodel_stack = stack
	job.viewmodel_list = list
	job.viewmodel_index = index
	job.viewmodel_previous_image = previous_image
end

local function viewmodel_stop(job, player_name, player)
	if not job or (not job.viewmodel_active and not job.viewmodel_stack) then
		return
	end
	job.viewmodel_active = false
	local p = player or minetest.get_player_by_name(player_name)
	if job.viewmodel_stack then
		job.viewmodel_stack:get_meta():set_string("wield_image",
			job.viewmodel_previous_image or "")
		if p and job.viewmodel_list and job.viewmodel_index then
			local inventory = p:get_inventory()
			if inventory and inventory.set_stack then
				inventory:set_stack(job.viewmodel_list, job.viewmodel_index,
					job.viewmodel_stack)
			end
		end
	end
	job.viewmodel_stack = nil
	job.viewmodel_list = nil
	job.viewmodel_index = nil
	job.viewmodel_previous_image = nil
end

local function wobble_stop(job, player_name, player)
	if job and job.wobble_active then
		job.wobble_active = false
		wobble_clear(player_name)
	end
	viewmodel_stop(job, player_name, player)
end

-- Rotation des Decals je nach Flaeche: Wand (senkrecht), Boden oder Decke
-- (um 90 Grad gekippt). Die Quad-Normale des upright_sprite ist lokal +Z.
local function decal_rotation(dir)
	if dir.y > 0.5 then
		-- Boden: flach legen, Normale zeigt nach oben
		return { x = math.pi / 2, y = 0, z = 0 }
	elseif dir.y < -0.5 then
		-- Decke: flach legen, Normale zeigt nach unten
		return { x = -math.pi / 2, y = 0, z = 0 }
	end
	-- Wand: Normale (+Z lokal) in Richtung der Wandflaeche drehen
	return { x = 0, y = math.atan2(-dir.x, dir.z), z = 0 }
end

local SPRAY_EFFECT_INTERVAL = 0.05
local SPRAY_CLOUD_MIN_SIZE = 0.10
local SPRAY_CLOUD_LIFETIME = 0.85
local SPRAY_CLOUD_TEXTURE = "spray_mist.png"
local SPRAY_CLOUDS = {
	{ delay = 0.00, u = 0.00, v = 0.00, size = 0.34, opacity = 130, shade = "^[brighten" },
	{ delay = 0.18, u = -0.16, v = 0.08, size = 0.30, opacity = 120, shade = "^[brighten" },
	{ delay = 0.36, u = 0.14, v = 0.12, size = 0.38, opacity = 115, shade = "^[multiply:#808080" },
	{ delay = 0.54, u = 0.02, v = -0.15, size = 0.32, opacity = 125, shade = "^[multiply:#808080" },
}

local function spray_effect_basis(dir)
	if math.abs(dir.y) > 0.5 then
		return vector.new(1, 0, 0), vector.new(0, 0, 1)
	end
	return vector.new(dir.z, 0, -dir.x), vector.new(0, 1, 0)
end

local function spray_cloud_remove(cloud)
	if cloud.object then
		local object = cloud.object
		cloud.object = nil
		object:remove()
	end
end

local function spray_effect_stop(job)
	if not job then
		return
	end
	job.spray_effect_active = false
	if job.spray_clouds then
		for _, cloud in ipairs(job.spray_clouds) do
			spray_cloud_remove(cloud)
		end
		job.spray_clouds = nil
	end
	if job.spray_debug_spawner_id then
		minetest.delete_particlespawner(job.spray_debug_spawner_id)
		job.spray_debug_spawner_id = nil
	end
end

local function spray_effect_start(job, pos, dir, duration)
	if duration <= 0 then
		return
	end
	local center = vector.add(pos, vector.multiply(dir, DECAL_OFFSET))
	local tangent_u, tangent_v = spray_effect_basis(dir)
	local rotation = decal_rotation(dir)
	job.spray_clouds = {}
	for index, spec in ipairs(SPRAY_CLOUDS) do
		job.spray_clouds[index] = {
			delay = duration * spec.delay,
			lifetime = duration * SPRAY_CLOUD_LIFETIME,
			size = spec.size,
			opacity = spec.opacity,
			shade = spec.shade or "",
			offset = vector.add(vector.multiply(tangent_u, spec.u),
				vector.multiply(tangent_v, spec.v)),
		}
	end
	job.spray_effect_active = true
	job.spray_effect_tick = 0

	local function update(elapsed)
		for _, cloud in ipairs(job.spray_clouds or {}) do
			local age = elapsed - cloud.delay
			if not cloud.done and age >= 0 then
				if age >= cloud.lifetime then
					spray_cloud_remove(cloud)
					cloud.done = true
				else
					if not cloud.object then
						cloud.object = minetest.add_entity(vector.add(center, cloud.offset),
							"tag_agitator:spray_cloud")
						if cloud.object then
							cloud.object:set_rotation(rotation)
						else
							cloud.done = true
						end
					end
					if cloud.object then
						local progress = age / cloud.lifetime
						local growth = math.min(1, progress / 0.65)
						local size = SPRAY_CLOUD_MIN_SIZE +
							(cloud.size - SPRAY_CLOUD_MIN_SIZE) * growth
						local fade_in = 0.35 + 0.65 * math.min(1, progress / 0.18)
						local fade_out = math.max(0,
							math.min(1, (1 - progress) / 0.42))
						local opacity = math.floor(cloud.opacity *
							math.min(fade_in, fade_out) + 0.5)
						cloud.object:set_properties({
							visual_size = { x = size, y = size },
							textures = { SPRAY_CLOUD_TEXTURE .. cloud.shade ..
								"^[opacity:" .. opacity .. "]" },
						})
					end
				end
			end
		end
	end

	update(0)
	local ticks_left = math.ceil(duration / SPRAY_EFFECT_INTERVAL)
	local function grow()
		if job.finished or not job.spray_effect_active or not job.spray_clouds
			or ticks_left <= 0 then
			job.spray_effect_active = false
			return
		end
		ticks_left = ticks_left - 1
		job.spray_effect_tick = job.spray_effect_tick + 1
		update(math.min(duration, job.spray_effect_tick * SPRAY_EFFECT_INTERVAL))
		if ticks_left > 0 then
			minetest.after(SPRAY_EFFECT_INTERVAL, grow)
		else
			job.spray_effect_active = false
		end
	end
	minetest.after(SPRAY_EFFECT_INTERVAL, grow)
end

local function spray_effect_debug(job, name, pos, dir, duration)
	if not TagAgitator.config.get("debug", false) then
		return
	end
	local center = vector.add(pos, vector.multiply(dir, DECAL_OFFSET))
	local single_pos = vector.add(center, vector.multiply(dir, 1.0))
	minetest.add_particle({
		pos = single_pos,
		velocity = vector.new(0, 0, 0),
		acceleration = vector.new(0, 0, 0),
		expirationtime = 1,
		size = 0.35,
		collisiondetection = false,
		vertical = true,
		texture = "debug_particle.png",
		glow = 14,
	})
	local control_center = vector.add(center, vector.multiply(dir, 1.5))
	local tangent_u, tangent_v = spray_effect_basis(dir)
	local spread_u = vector.multiply(tangent_u, 0.25)
	local spread_v = vector.multiply(tangent_v, 0.25)
	local control_id = minetest.add_particlespawner({
		amount = 20,
		time = 1,
		minpos = vector.add(control_center,
			vector.add(vector.multiply(spread_u, -1), vector.multiply(spread_v, -1))),
		maxpos = vector.add(control_center, vector.add(spread_u, spread_v)),
		minvel = vector.new(0, 0, 0),
		maxvel = vector.new(0, 0, 0),
		minacc = vector.new(0, 0, 0),
		maxacc = vector.new(0, 0, 0),
		minexptime = 1,
		maxexptime = 1,
		minsize = 0.18,
		maxsize = 0.18,
		collisiondetection = false,
		vertical = true,
		texture = "debug_particle.png",
		glow = 14,
	})
	if control_id and control_id > 0 then
		job.spray_debug_spawner_id = control_id
	end
	local main_state = job.spray_effect_active and "cloud" or "off"
	local message = ("Spray-Debug: main=%s control=%s pos=%s duration=%s"):format(
		main_state, tostring(control_id),
		minetest.pos_to_string(center), tostring(duration))
	minetest.chat_send_player(name, message)
	minetest.log("info", "[tag_agitator] " .. message)
end

local function pos_key(pos)
	return minetest.pos_to_string(pos)
end

minetest.register_entity("tag_agitator:spray_cloud", {
	initial_properties = {
		physical = false,
		collisionbox = { 0, 0, 0, 0, 0, 0 },
		visual = "upright_sprite",
		textures = { SPRAY_CLOUD_TEXTURE .. "^[opacity:0]" },
		visual_size = { x = SPRAY_CLOUD_MIN_SIZE, y = SPRAY_CLOUD_MIN_SIZE },
		use_texture_alpha = true,
		glow = 2,
		shaded = false,
		static_save = false,
	},
})

minetest.register_entity("tag_agitator:graffiti_decal", {
	initial_properties = {
		physical = false,
		collisionbox = { 0, 0, 0, 0, 0, 0 },
		visual = "upright_sprite",
		textures = { decal_texture },
		visual_size = { x = 1, y = 1 },
		static_save = false,
	},

	on_activate = function(self, staticdata)
		-- staticdata kommt beim Spawn aus dem dritten Parameter von
		-- add_entity (spawn_decal reicht die Textur so durch) - dieser
		-- Pfad ist aktiv, nur das Speichern (get_staticdata) ist bei
		-- static_save = false tot und daher entfernt (Issue #41).
		if staticdata and staticdata ~= "" then
			self.object:set_properties({ textures = { staticdata } })
		end
	end,
})

function TagAgitator.graffiti.spawn_decal(pos, dir, texture)
	local obj = minetest.add_entity(pos, "tag_agitator:graffiti_decal",
		texture or decal_texture)
	if obj then
		obj:set_rotation(decal_rotation(dir))
	end
	return obj
end

-- Serialisierung per minetest.serialize (Spec-Abschnitt 6.5; JSON aus
-- Abschnitt 6.3 ist bewusst nicht genutzt).
function TagAgitator.graffiti.persist()
	mod_storage:set_string(STORAGE_KEY, minetest.serialize(TagAgitator.graffiti.storage))
end

function TagAgitator.graffiti.load()
	local data = mod_storage:get_string(STORAGE_KEY)
	if data ~= "" then
		local ok, result = pcall(minetest.deserialize, data)
		if ok and type(result) == "table" then
			TagAgitator.graffiti.storage = result
		else
			minetest.log("warning", "[tag_agitator] Gespeicherte Graffiti konnten " ..
				"nicht gelesen werden – Start mit leerem Speicher.")
		end
	end
end

function TagAgitator.graffiti.place_graffiti(pos, dir, player_name, counted)
	local node_def = minetest.registered_nodes[minetest.get_node(pos).name]
	if node_def and node_def.groups and node_def.groups.not_sprayable then
		if player_name then
			minetest.chat_send_player(player_name, S("Diese Fläche kann nicht besprüht werden."))
		end
		return false
	end
	local key = pos_key(pos)
	if TagAgitator.graffiti.storage[key] then
		if player_name then
			minetest.chat_send_player(player_name, S("Hier ist schon ein Symbol."))
		end
		return false
	end
	if player_name and minetest.is_protected(pos, player_name) then
		minetest.record_protection_violation(pos, player_name)
		if player_name then
			minetest.chat_send_player(player_name, S("Dieses Gebiet ist geschuetzt."))
		end
		return false
	end
	TagAgitator.graffiti.storage[key] = {
		pos = { x = pos.x, y = pos.y, z = pos.z },
		dir = { x = dir.x, y = dir.y, z = dir.z },
		owner = player_name,
		time = os.time(),
		counted = counted,
	}
	local decal_pos = vector.add(pos, vector.multiply(dir, DECAL_OFFSET))
	TagAgitator.graffiti.objects[key] = TagAgitator.graffiti.spawn_decal(decal_pos, dir)
	TagAgitator.graffiti.persist()
	return true
end

function TagAgitator.graffiti.remove_entry(key)
	local obj = TagAgitator.graffiti.objects[key]
	if obj and obj:get_pos() then
		obj:remove()
	end
	TagAgitator.graffiti.objects[key] = nil
	TagAgitator.graffiti.storage[key] = nil
end

function TagAgitator.graffiti.clear_all()
	local removed = 0
	for key in pairs(TagAgitator.graffiti.storage) do
		TagAgitator.graffiti.remove_entry(key)
		removed = removed + 1
	end
	TagAgitator.graffiti.persist()
	return removed
end

function TagAgitator.graffiti.respawn_all()
	for key, entry in pairs(TagAgitator.graffiti.storage) do
		local existing = TagAgitator.graffiti.objects[key]
		if not (existing and existing:get_pos()) then
			local pos = vector.new(entry.pos.x, entry.pos.y, entry.pos.z)
			local dir = vector.new(entry.dir.x, entry.dir.y, entry.dir.z)
			local decal_pos = vector.add(pos, vector.multiply(dir, DECAL_OFFSET))
			-- Nur nachspawnen, wenn der Block des Decals geladen ist
			-- (Issue #41): get_node_or_nil liefert nil fuer ungeladene
			-- Bloecke, und in einen ungeladenen Block wuerde die Entity
			-- bei static_save = false verloren gehen. Der periodische
			-- Abgleich unten holt das nach, sobald ein Spieler in die
			-- Naehe kommt und die Bloecke laedt.
			if minetest.get_node_or_nil(decal_pos) then
				TagAgitator.graffiti.objects[key] =
					TagAgitator.graffiti.spawn_decal(decal_pos, dir)
			end
		end
	end
end

-- Periodischer Abgleich fehlender Decals (Issue #41): Entities mit
-- static_save = false ueberleben das Entladen ihres Mapblocks nicht,
-- der Storage aber schon (Score, Freigabe, Maler) - ohne Nachspawn
-- waeren gespruehte Symbole unsichtbar, waehrend sie weiter zaehlen.
-- Das im Issue genannte minetest.register_on_emergearea existiert in
-- der Engine nicht (geprueft gegen builtin/game/register.lua), daher
-- Abgleich per Globalstep mit geladenen-Block-Guard in respawn_all.
local RESPAWN_INTERVAL = 2.0
local respawn_acc = 0
minetest.register_globalstep(function(dtime)
	respawn_acc = respawn_acc + dtime
	if respawn_acc < RESPAWN_INTERVAL then
		return
	end
	respawn_acc = 0
	TagAgitator.graffiti.respawn_all()
end)

-- Speed-Restore nach dem Spruehen nur, wenn der Spieler nicht inzwischen
-- gefangen wurde: captured.start setzt speed=0, ein Restore auf old_speed
-- wuerde die Immobilitaet des Gefangenen aufheben.
local function restore_speed(name, player, old_speed)
	if TagAgitator.captured
		and TagAgitator.captured.is_captured(name) then
		return
	end
	player:set_physics_override({ speed = old_speed })
end

-- Abbruch anhand des Spielernamens: der Globalstep und die after-Callbacks
-- laufen auch, wenn das Spieler-Objekt schon weg ist (Ausloggen, Rejoin) –
-- cancel_spray(nil) bzw. ein veraltetes ObjectRef wuerde abstuerzen.
local function cancel_spray_name(name, player)
	local job = TagAgitator.graffiti.active[name]
	if not job or job.finished then
		return
	end
	local p = player or minetest.get_player_by_name(name)
	job.finished = true
	TagAgitator.graffiti.active[name] = nil
	-- Abgebrochenes Spruehen sperrt die Dose nicht: Cooldown freigeben,
	-- damit direkt neu angesetzt werden kann.
	TagAgitator.graffiti.cooldowns[name] = nil
	wobble_stop(job, name, p)
	spray_effect_stop(job)
	-- Laufende Dosen-Sounds (Schuetteln/Spruehen) sofort stoppen.
	for _, handle in ipairs({ job.shake_handle, job.spray_handle }) do
		if handle then
			minetest.sound_stop(handle)
		end
	end
	if p then
		restore_speed(name, p, job.old_speed)
	end
	TagAgitator.hud.hide_progress(p)
	minetest.chat_send_player(name,
		minetest.colorize("#ffaa00", S("Spruehvorgang abgebrochen.")))
end

function TagAgitator.graffiti.cancel_spray(player)
	if not player or not player:is_player() then
		return
	end
	cancel_spray_name(player:get_player_name(), player)
end

-- Taste gedrueckt halten: wird sie losgelassen, bricht der Spruehvorgang
-- ab (ohne Symbol). on_use = linke Maustaste, on_place = rechte.
minetest.register_globalstep(function()
	for name, job in pairs(TagAgitator.graffiti.active) do
		if not job.finished then
			local p = minetest.get_player_by_name(name)
			if not p or p:get_hp() <= 0 then
				cancel_spray_name(name)
			else
				local ctrl = p:get_player_control()
				local held = (job.button == "RMB") and ctrl.RMB or ctrl.LMB
				-- Dose aus der Hand gelegt (Slot gewechselt)? Abbruch.
				local stack = p:get_wielded_item()
				local wield_ok = stack
					and stack:get_name() == "tag_agitator:spray_can"
				-- Deutlich gedreht? Abbruch (Ziel waere sonst der
				-- Start-Block, egal wohin man nun schaut).
				local dyaw = math.abs(p:get_look_horizontal()
					- (job.look_yaw or 0))
				if dyaw > math.pi then
					dyaw = 2 * math.pi - dyaw
				end
				local turned = dyaw > SPRAY_TURN_ABORT
					or math.abs(p:get_look_vertical()
						- (job.look_pitch or 0)) > SPRAY_TURN_ABORT
				if not held or not wield_ok or turned then
					cancel_spray_name(name)
				end
			end
		end
	end
end)

function TagAgitator.graffiti.on_use_spray(itemstack, user, pointed_thing,
		button)
	if not user or not user:is_player() then
		return itemstack
	end
	if pointed_thing.type ~= "node" then
		return itemstack
	end
	local name = user:get_player_name()
	-- Gefangene Passanten koennen nicht spruehen.
	if TagAgitator.captured and TagAgitator.captured.is_captured(name) then
		return itemstack
	end
	-- Taste halten: on_use/on_place feuern beim Halten mehrfach –
	-- laufenden Vorgang nicht ueberschreiben.
	local running = TagAgitator.graffiti.active[name]
	if running and not running.finished then
		return itemstack
	end
	-- Cooldown-Zeitpunkt in Sekunden mit Sub-Sekunden-Aufloesung
	-- (get_us_time), damit Float-Settings nicht auf 1 s gerundet werden.
	local now = minetest.get_us_time() / 1000000
	if (TagAgitator.graffiti.cooldowns[name] or 0) > now then
		minetest.chat_send_player(name, S("Noch nicht bereit."))
		return itemstack
	end
	local node_pos = pointed_thing.under
	local node_def = minetest.registered_nodes[minetest.get_node(node_pos).name]
	if node_def and node_def.groups and node_def.groups.not_sprayable then
		minetest.chat_send_player(name, S("Diese Fläche kann nicht besprüht werden."))
		return itemstack
	end
	if minetest.is_protected(node_pos, name) then
		minetest.record_protection_violation(node_pos, name)
		minetest.chat_send_player(name, S("Dieses Gebiet ist geschuetzt."))
		return itemstack
	end
	local face_dir = vector.direction(pointed_thing.under, pointed_thing.above)
	if vector.length(face_dir) < 0.01 then
		return itemstack
	end
	face_dir = vector.normalize(face_dir)
	if node_def and node_def.groups and node_def.groups.shop_window
		and TagAgitator.police and TagAgitator.police.shop_alarm_at then
		local above = pointed_thing.above
		local user_pos = user:get_pos()
		TagAgitator.police.shop_alarm_at(
			vector.new(above.x, user_pos.y, above.z))
	end

	local duration = TagAgitator.config.get("spray_duration", 3.0,
		{ allow_zero = true })
	local cooldown = TagAgitator.config.get("spray_cooldown", 1.0,
		{ allow_zero = true })
	local shake_duration = TagAgitator.config.get("spray_shake_duration", 3.0,
		{ allow_zero = true })
	local shake_sound = TagAgitator.config.get("spray_shake_sound", "shake_can")
	TagAgitator.graffiti.cooldowns[name] =
		now + shake_duration + duration + cooldown

	local old_speed = user:get_physics_override().speed or 1
	local job = { finished = false, old_speed = old_speed,
		button = button or "LMB",
		look_yaw = user:get_look_horizontal(),
		look_pitch = user:get_look_vertical() }
	TagAgitator.graffiti.active[name] = job

	user:set_physics_override({ speed = 0 })

	-- Phase 1: Dose schuetteln – erst danach ist das Spruehen bereit.
	wobble_start(job, name)
	viewmodel_start(job, user, itemstack)
	if sound_file_exists(shake_sound) then
		job.shake_handle = minetest.sound_play(shake_sound, {
			object = user,
			gain = 1.0,
			max_hear_distance = SOUND_MAX_HEAR_DISTANCE,
		}, false)
		-- Der Polizist hoert das Schuetteln und dreht sich in die Richtung.
		local user_pos = user:get_pos()
		if TagAgitator.police and TagAgitator.police.hear_sound then
			TagAgitator.police.hear_sound(user_pos)
		end
	end
	TagAgitator.hud.show_progress(user, shake_duration, S("Dose schuetteln"), 0xffcc00)

	minetest.after(shake_duration, function()
		if job.finished then
			return
		end
		-- Phase 2: Spruehen (Risikofenster, danach erscheint das Symbol).
		local p = minetest.get_player_by_name(name)
		wobble_stop(job, name, p)
		if not p or p:get_hp() <= 0 then
			cancel_spray_name(name)
			return
		end
		local spray_sound = TagAgitator.config.get("spray_sound", "spray_hiss")
		if sound_file_exists(spray_sound) then
			job.spray_handle = minetest.sound_play(spray_sound, {
				object = p,
				gain = 1.0,
				max_hear_distance = SOUND_MAX_HEAR_DISTANCE,
			}, false)
		end
		spray_effect_start(job, node_pos, face_dir, duration)
		spray_effect_debug(job, name, node_pos, face_dir, duration)
		TagAgitator.hud.show_progress(p, duration, S("Spruehen"), 0x00e5ff)
		minetest.after(duration, function()
			if job.finished then
				return
			end
			spray_effect_stop(job)
			job.finished = true
			TagAgitator.graffiti.active[name] = nil
			local p2 = minetest.get_player_by_name(name)
			if p2 then
				restore_speed(name, p2, old_speed)
			end
			TagAgitator.hud.hide_progress(p2)
			if TagAgitator.graffiti.place_graffiti(node_pos, face_dir, name) then
				minetest.chat_send_player(name, S("Symbol gesprueht."))
			end
		end)
	end)
	return itemstack
end

minetest.register_craftitem("tag_agitator:spray_can", {
	description = S("Spruehdose (Symbol)"),
	inventory_image = "spray_can.png",
	wield_image = {
		name = "spray_can.png",
		animation = {
			type = "vertical_frames",
			aspect_w = 128,
			aspect_h = 128,
			length = 0.4,
		},
	},
	stack_max = 1,
	on_use = function(itemstack, user, pointed_thing)
		return TagAgitator.graffiti.on_use_spray(itemstack, user,
			pointed_thing, "LMB")
	end,
	on_place = function(itemstack, user, pointed_thing)
		return TagAgitator.graffiti.on_use_spray(itemstack, user,
			pointed_thing, "RMB")
	end,
})

minetest.register_on_player_hpchange(function(player, hp_change)
	-- Nur Schaden bricht den Spruehvorgang ab – Heilung
	-- (z. B. Regeneration anderer Mods) ist kein Abbruchgrund.
	if hp_change < 0 and player and player:is_player() then
		local name = player:get_player_name()
		local job = TagAgitator.graffiti.active[name]
		if job and not job.finished then
			TagAgitator.graffiti.cancel_spray(player)
		end
	end
	return hp_change
end, false)

minetest.register_on_leaveplayer(function(player)
	local name = player:get_player_name()
	-- Sauber abbrechen (statt nur aus der Tabelle zu loeschen): die
	-- after-Callbacks des Sprueh-Jobs pruefen job.finished – ohne Flag
	-- wuerde der Spruehvorgang nach dem Rejoin weiterlaufen.
	cancel_spray_name(name, player)
	TagAgitator.graffiti.cooldowns[name] = nil
end)
