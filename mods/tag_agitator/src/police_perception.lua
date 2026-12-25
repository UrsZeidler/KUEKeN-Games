-- TagAgitator – Polizei-Wahrnehmung (Sicht und Gehoer)
-- Aus police.lua ausgelagert (Refactoring-Schritt der Qualitaetsoffensive):
-- find_visible_player (Sichtkegel-Pruefung ueber TagAgitator.detection),
-- visible_player (Perception-Cache mit PERCEPTION_INTERVAL) und hear_sound
-- (Geraeusch-Reaktion im Hör-Radius). Reine Funktionen ueber das Entity
-- self bzw. die oeffentliche API; kein eigener Modul-Zustand.
-- Load-Reihenfolge: vor police.lua (init.lua); STATE-Zugriff in
-- hear_sound deshalb lazy zur Laufzeit. police.lua re-exportiert
-- hear_sound weiterhin als TagAgitator.police.hear_sound.

local HEAR_TURN_TIME = 3.0

-- Laute Geraeusche (z. B. Dosenschuetteln): Patrouillen im Hör-Radius merken
-- sich die Richtung und drehen sich ueber face_towards dorthin (Blick bleibt
-- fuer HEAR_TURN_TIME Sekunden erhalten, bevor die Patrouille weitergeht).
-- Verfolgende (CHASE) Patrouillen werden nicht abgelenkt.
local function hear_sound(pos)
	-- STATE lazy (Load-Reihenfolge: police_perception wird vor
	-- police.lua geladen) und Config-Zugriff inline: cfg ist eine
	-- police.lua-lokale Funktion und hier nicht verfuegbar.
	local STATE = TagAgitator.police and TagAgitator.police.STATE or {}
	local radius = TagAgitator.config.police_hearing_radius
	if radius == nil then
		radius = 12
	end
	if radius <= 0 then
		return 0
	end
	local turned = 0
	for _, obj in ipairs(minetest.get_objects_inside_radius(pos, radius)) do
		local ent = obj and obj:get_luaentity()
		if ent and ent.name == "tag_agitator:police"
			and (ent.state == STATE.PATROL or ent.state == STATE.RETURN) then
			ent.look_target = vector.new(pos.x, pos.y, pos.z)
			ent.look_timer = HEAR_TURN_TIME
			turned = turned + 1
		end
	end
	return turned
end

-- Sichtpruefung (Raycasts gegen alle Spieler) nur in diesem Intervall
-- pro Patrouille statt in jedem Serverstep; das Ergebnis wird bis zur
-- naechsten Pruefung gecacht (0,2 s Verzoegerung beim Sichtkontakt).
local PERCEPTION_INTERVAL = 0.2

local function find_visible_player(self)
	local pos = self.object:get_pos()
	local yaw = self.object:get_yaw()
	local best, best_dist
	for _, player in ipairs(minetest.get_connected_players()) do
		-- Gefangene (Passanten-Tarnung) ignoriert die Polizei.
		if player:get_hp() > 0
				and not (TagAgitator.captured
					and TagAgitator.captured.is_captured(player:get_player_name())) then
			local ppos = player:get_pos()
			if TagAgitator.detection.can_see(pos, yaw, ppos, player) then
				local d = TagAgitator.detection.distance(pos, ppos)
				if not best or d < best_dist then
					best = player
					best_dist = d
				end
			end
		end
	end
	return best, best_dist
end

local function visible_player(self, dtime)
	self.perceive_acc = (self.perceive_acc or 0) + dtime
	local cached = self.perceived_player
	if cached and not cached:get_pos() then
		cached = nil
		self.perceived_player = nil
	end
	-- Bug PR #93 (User-Screenshot): Der Cache lieferte den gerade
	-- Verhafteten bis zu PERCEPTION_INTERVAL weiter; patrouillierende
	-- Cops ueberschrieben dessen Capture-Alarm mit "Verdacht".
	-- Gefangene sofort aus dem Cache werfen (der frische Check in
	-- find_visible_player filtert sie ohnehin).
	if cached and TagAgitator.captured
			and TagAgitator.captured.is_captured(cached:get_player_name()) then
		cached = nil
		self.perceived_player = nil
	end
	if not self.perceive_checked
		or self.perceive_acc >= PERCEPTION_INTERVAL then
		self.perceive_acc = 0
		self.perceive_checked = true
		cached, self.perceived_dist = find_visible_player(self)
		self.perceived_player = cached
	end
	return cached, self.perceived_dist
end

TagAgitator.police_perception = {
	visible_player = visible_player,
	hear_sound = hear_sound,
}
