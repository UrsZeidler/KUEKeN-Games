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
-- Wie bei der Patrouille: haengt ein Passant laenger fest (Wand, Ecke,
-- blockierter Spawnpunkt), bekommt er ein neues Ziel.
local STUCK_SKIP_TIME = 1.5
local STUCK_MIN_MOVE = 0.3
-- Diagnose-Logging: max. eine Zeile je Kategorie und Passant pro Intervall.
local LOG_THROTTLE = 30.0
local fallback_log_timer = 0

local function node_walkable(pos)
	local def = minetest.registered_nodes[minetest.get_node(pos).name]
	return def and def.walkable
end

-- Ruf-Sound "Ich ruf die Polizei!" (Issue #15): Die .ogg liefert der
-- User nach wie die uebrigen Sounds nach (ich_ruf_die_polizei.ogg bzw.
-- _w fuer weibliche Passanten in tag_agitator/sounds). Ohne Datei
-- bleibt der Schlag stumm, der Alarm loest trotzdem aus.
local TAG_SOUNDS = minetest.get_modpath("tag_agitator") .. "/sounds"
local CALL_SOUND_MAX_HEAR = 25

local function tag_sound_exists(name)
	local f = io.open(TAG_SOUNDS .. "/" .. name .. ".ogg", "rb")
	if f then
		f:close()
		return true
	end
	return false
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

-- Skin-Varianten aus textures/ einsammeln (agitator_person_sad_N /
-- agitator_person_happy_N, weiblich mit _f_ im Namen, siehe
-- tools/gen_textures.py). Wichtig: _f_-Muster zuerst pruefen, da
-- "agitator_person_sad_" auch auf "sad_f_1" passt.
local sad_textures, happy_textures = {}, {}
local sad_textures_f, happy_textures_f = {}, {}
for _, fname in ipairs(minetest.get_dir_list(MODPATH .. "/textures", false)) do
	if fname:find("^agitator_person_sad_f_") then
		sad_textures_f[#sad_textures_f + 1] = fname
	elseif fname:find("^agitator_person_sad_") then
		sad_textures[#sad_textures + 1] = fname
	elseif fname:find("^agitator_person_happy_f_") then
		happy_textures_f[#happy_textures_f + 1] = fname
	elseif fname:find("^agitator_person_happy_") then
		happy_textures[#happy_textures + 1] = fname
	end
end
if #sad_textures == 0 then
	sad_textures[1] = "agitator_person_sad_1.png"
end
if #happy_textures == 0 then
	happy_textures[1] = "agitator_person_happy_1.png"
end
-- Ohne weibliche Texturen (Generator nicht gelaufen) Maenner-Skins nehmen.
if #sad_textures_f == 0 then
	sad_textures_f = sad_textures
end
if #happy_textures_f == 0 then
	happy_textures_f = happy_textures
end

-- Texturliste nach Gemuet und Geschlecht
local function texture_list(self, happy)
	if self.female then
		return happy and happy_textures_f or sad_textures_f
	end
	return happy and happy_textures or sad_textures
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
	-- Ziele in Mauern/Gebaeuden sind nie erreichbar und lassen den
	-- Passanten an der Fassade kleben: nur freie Punkte akzeptieren.
	for _ = 1, 8 do
		local x = origin.x + math.random(-r, r)
		local z = origin.z + math.random(-r, r)
		local pos = vector.new(x, self.object:get_pos().y, z)
		if is_free_spot(pos) then
			return pos
		end
	end
	if fallback_log_timer <= 0 then
		fallback_log_timer = LOG_THROTTLE
		minetest.log("warning", "[agitator] Passant: kein freies Wanderziel gefunden, gehe zur Heimat "
			.. minetest.pos_to_string(origin))
	end
	return vector.new(origin.x, self.object:get_pos().y, origin.z)
end

minetest.register_entity("agitator_npcs:passant", {
	initial_properties = {
		physical = true,
		collide_with_objects = true,
		collisionbox = { -0.3, 0, -0.3, 0.3, 1.7, 0.3 },
		visual = "mesh",
		mesh = "person.b3d",
		textures = { sad_textures[1] },
		visual_size = { x = 0.9, y = 0.9 },
		hp_max = 10,
		gravity = 1,
		-- static_save gehoert in initial_properties: ausserhalb ist
		-- deprecated und warnt bei jedem Spawn (Spiel-Log 2026-12-19).
		static_save = false,
	},

	on_activate = function(self, staticdata)
		if staticdata and staticdata ~= "" then
			-- Staticdata "x,y,z" ohne string.split (Luanti-Erweiterung)
			-- parsen - reines Pattern-Matching haelt den Code auch
			-- ausserhalb der Engine lauffaehig.
			local x, y, z = staticdata:match("^(%-?%d+),(%-?%d+),(%-?%d+)$")
			if x then
				self.home_origin = vector.new(
					tonumber(x) or 0, tonumber(y) or 0, tonumber(z) or 0)
			end
		end
		if not self.home_origin then
			self.home_origin = self.object:get_pos()
		end
		-- Geschlecht 50/50, Textur passend dazu
		self.female = math.random() < 0.5
		if TagAgitator.config.debug then
			minetest.log("action", ("[agitator] Passant gespawnt bei %s (heimat=%s, weiblich=%s)")
				:format(minetest.pos_to_string(self.object:get_pos()),
					minetest.pos_to_string(self.home_origin),
					tostring(self.female)))
		end
		self._texture = texture_list(self, false)[math.random(
			#texture_list(self, false))]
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

	-- Schlag eines Spielers (Issue #15, Review PR #63): der Passant ruft
	-- "Ich ruf die Polizei!" und alarmiert die Patrouillen wie der Maler
	-- (TagAgitator.police.alarm_at, grosser Radius). Wie der Polizei-Hook
	-- (police.lua) sind gefangene Schlager ausgeschlossen - ein Tarn-Spieler
	-- darf im Passanten-Kleid keinen Alarm ausloesen (Review P1).
	-- Tarn-Spieler als Schlagopfer sind Spieler-Objekte, keine
	-- Passanten-Entities - der Hook greift auch bei ihnen nie.
	on_punch = function(self, puncher)
		if not (puncher and puncher:is_player()
				and not (TagAgitator.captured
					and TagAgitator.captured.is_captured(
						puncher:get_player_name()))) then
			return
		end
		local pos = self.object:get_pos()
		if not pos then
			return
		end
		local call = self.female and "ich_ruf_die_polizei_w"
			or "ich_ruf_die_polizei"
		if tag_sound_exists(call) then
			minetest.sound_play(call, {
				pos = pos,
				gain = 1.0,
				max_hear_distance = CALL_SOUND_MAX_HEAR,
			}, false)
		end
		if TagAgitator.police and TagAgitator.police.alarm_at then
			TagAgitator.police.alarm_at(pos)
		end
	end,

	on_step = function(self, dtime)
		local pos = self.object:get_pos()
		if not pos then
			return
		end

		fallback_log_timer = math.max(0, fallback_log_timer - dtime)
		self.block_log_timer = math.max(0, (self.block_log_timer or 0) - dtime)
		self.still_log_timer = math.max(0, (self.still_log_timer or 0) - dtime)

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
					if self.still_log_timer <= 0 and TagAgitator.config.debug then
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

		self.check_timer = self.check_timer - dtime
		if self.check_timer <= 0 then
			self.check_timer = CHECK_INTERVAL
			local near = count_graffiti_near(pos, HAPPY_RADIUS)
			if (near > 0) ~= self.happy then
				self.happy = near > 0
				local list = texture_list(self, self.happy)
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
		local base_y = body_base_y(pos)
		local feet = minetest.get_node(vector.new(front.x, base_y, front.z))
		local feet_def = minetest.registered_nodes[feet.name]
		local head = minetest.get_node(vector.new(front.x, base_y + 1, front.z))
		local head_def = minetest.registered_nodes[head.name]
		if (feet_def and feet_def.walkable) or (head_def and head_def.walkable) then
			if self.block_log_timer <= 0 and TagAgitator.config.debug then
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
				self.target = vector.add(pos, vector.multiply(dir, 6))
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
	end,
})

-- Spawnt n Passanten auf Spawn-Markern (N) bzw. Strassenpunkten des Levels.
function agitator_npcs.spawn_civilians(level_index, count)
	local points = agitator_mapgen.civilian_spawns(level_index)
	if #points == 0 then
		minetest.log("warning", "[agitator] spawn_civilians: keine Strassenpunkte")
		return 0
	end
	local spawned = 0
	-- Bewusst KEIN math.randomseed hier: ein Re-Seed setzt den globalen
	-- Zufallsgenerator zurueck und macht alle nachfolgenden Zufalls-
	-- entscheidungen (Polizistinnen-Geschlecht, Passanten-Texturen ...)
	-- bei jedem Levelstart gleich.
	for i = 1, count do
		local base = points[(i - 1) % #points + 1]
		-- Zufaelliger Versatz kann in ein Gebaeude/Hof zeigen: nur
		-- freie Stellen benutzen, sonst gar nicht spawnen.
		local pos = nil
		for _ = 1, 8 do
			local cand = vector.offset(base, math.random(-6, 6), 0,
				math.random(-6, 6))
			if is_free_spot(cand) then
				pos = cand
				break
			end
		end
		if not pos and is_free_spot(base) then
			pos = base
		end
		if pos then
			local obj = minetest.add_entity(pos, "agitator_npcs:passant",
				("%d,%d,%d"):format(base.x, base.y, base.z))
			if obj then
				spawned = spawned + 1
			end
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
