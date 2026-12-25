-- TagAgitator – Polizei-Bewegung und Pfadpruefung
-- Aus police.lua ausgelagert (Refactoring-Schritt der Qualitaetsoffensive):
-- check_path, Ausweichen (rotate_left/right, Detour), move_towards und
-- face_towards inklusive Winkel-Normalisierung. Reine Funktionen ueber das
-- Entity self (Felder detour, blocked_cool, avoid_side, stuck_timer,
-- move_anchor, look_timer/look_target); kein eigener Modul-Zustand.
-- Load-Reihenfolge: vor police.lua (init.lua), STATE-Zugriff in
-- face_towards deshalb lazy zur Laufzeit.

local TURN_SPEED = 6
local OBSTACLE_CHECK_DIST = 0.7
local DETOUR_MAX_TIME = 3.0

local function normalize_angle_diff(diff)
	while diff > math.pi do
		diff = diff - 2 * math.pi
	end
	while diff < -math.pi do
		diff = diff + 2 * math.pi
	end
	return diff
end

local function face_towards(self, target_pos, dtime)
	-- Gehoerters Geraeusch (look_target) hat bei PATROL/RETURN Vorrang vor
	-- jeder anderen Blickrichtung (z. B. Wegpunkt in move_towards).
	-- STATE kommt lazy aus police.lua (Load-Reihenfolge: police_move
	-- wird vor police.lua geladen, Aufruf erfolgt erst zur Laufzeit).
	local STATE = TagAgitator.police and TagAgitator.police.STATE or {}
	if (self.look_timer or 0) > 0 and self.look_target
		and (self.state == STATE.PATROL or self.state == STATE.RETURN)
		and target_pos ~= self.look_target then
		return
	end
	local pos = self.object:get_pos()
	local dir = vector.subtract(target_pos, pos)
	dir.y = 0
	if vector.length(dir) < 0.01 then
		return
	end
	dir = vector.normalize(dir)
	local target_yaw = math.atan2(-dir.x, dir.z)
	local current = self.object:get_yaw()
	local diff = normalize_angle_diff(target_yaw - current)
	local step = math.min(math.abs(diff), TURN_SPEED * dtime)
	self.object:set_yaw(current + (diff < 0 and -step or step))
end

-- Prueft den Weg vor der Patrouille: "free" oder "blocked" (Wand, Überhang
-- oder Wasser/Lava – Fluessigkeiten werden grundsätzlich gemieden).
-- Ueberspringbare 1-Node-Stufen (z. B. Bordsteine) gelten als frei: die
-- Patrouille springt nicht, sie steigt per stepheight hoch (wie die
-- Passanten, die auch nicht huepfen).
local function check_path(pos, dir)
	local front = vector.round(vector.add(pos, vector.multiply(dir, OBSTACLE_CHECK_DIST)))
	-- Koerper-Basiszelle wie bei den Passanten: Entities ruhen bei
	-- y=0.5 (halb in der Strassenplatte); +0.6 zeigt sicher in die
	-- Luftzelle ueber der Strasse. Mit +0.1 wirkt jede Bordsteinstufe
	-- wie eine Wand – Hauptursache fuer Festhaenger.
	local feet_y = math.floor(pos.y + 0.6)

	local function node_def(x, y, z)
		local node = minetest.get_node(vector.new(x, y, z))
		return minetest.registered_nodes[node.name]
	end

	local feet_def = node_def(front.x, feet_y, front.z)
	if feet_def and feet_def.walkable then
		local head_def = node_def(front.x, feet_y + 1, front.z)
		if head_def and (head_def.walkable or head_def.liquidtype ~= "none") then
			return "blocked"
		end
		return "free"
	end
	if feet_def and feet_def.liquidtype ~= "none" then
		return "blocked"
	end
	-- Loch/Abbruch vor uns: darunter Wasser? Nicht hineinlaufen.
	local below_def = node_def(front.x, feet_y - 1, front.z)
	if below_def and below_def.liquidtype ~= "none" then
		return "blocked"
	end
	local head_def = node_def(front.x, feet_y + 1, front.z)
	if head_def and head_def.walkable then
		return "blocked"
	end
	return "free"
end

-- Eine Drehung nach rechts (aus Sicht der Laufrichtung):
-- Blick +Z (0,1) -> rechts +X (1,0), Blick +X -> rechts -Z.
local function rotate_right(dir)
	return vector.new(dir.z, 0, -dir.x)
end

local function rotate_left(dir)
	return vector.new(-dir.z, 0, dir.x)
end

local function move_towards(self, target_pos, speed, dtime)
	local pos = self.object:get_pos()
	local anchor = self.move_anchor
	-- Umgehung wie bei den Passanten: blockiert die Patrouille, zielt
	-- sie auf einen seitlichen Tangentenpunkt und umgeht so die Wand,
	-- statt jeden Schritt neu aufs Original-Ziel zu steuern (dadurch
	-- pendelte sie frueher an laengeren Waenden).
	local target = target_pos
	if self.detour then
		local ddist = vector.distance(
			vector.new(pos.x, 0, pos.z),
			vector.new(self.detour.x, 0, self.detour.z))
		self.detour_time = (self.detour_time or 0) + dtime
		if ddist < 0.8 or self.detour_time > DETOUR_MAX_TIME then
			-- Issue #85 (Wandfolgen): Endet die Umgehung und ist die
			-- Direktlinie zum eigentlichen Ziel immer noch versperrt,
			-- in bisheriger Ausweichrichtung weiterlaufen, statt kopf-on
			-- erneut anzulaufen — das war die Pendel-Ursache an langen
			-- Wänden. Nur wenn auch die Fortsetzungsrichtung frei ist.
			local direct = vector.subtract(target_pos, pos)
			direct.y = 0
			local cont = nil
			if self.detour_dir and vector.length(direct) > 0.01 then
				direct = vector.normalize(direct)
				if check_path(pos, direct) == "blocked"
					and check_path(pos, self.detour_dir) ~= "blocked" then
					cont = vector.add(pos,
						vector.multiply(self.detour_dir, 4))
				end
			end
			if cont then
				self.detour = cont
				self.detour_time = 0
				target = cont
			else
				self.detour = nil
				self.detour_dir = nil
			end
		else
			target = self.detour
		end
	end
	local dir = vector.subtract(target, pos)
	dir.y = 0
	local dist = vector.length(dir)
	local vel = self.object:get_velocity()
	if dist < 0.1 then
		self.object:set_velocity(vector.new(0, math.max(vel.y, -1), 0))
		return dist
	end
	dir = vector.normalize(dir)

	-- Weg pruefen; bei einer Wand/Wasser seitlich ausweichen
	-- (Rechts-hand-Regel, max. drei 90-Grad-Drehungen). Klemmt die
	-- Patrouille mehrfach hintereinander, wechselt sie die
	-- Ausweichseite (links/rechts), statt ewig in eine Richtung zu
	-- kreisen – das ist die haeufigste Festhaenge-Ursache in Ecken.
	local status = check_path(pos, dir)
	local move_dir = dir
	if status == "blocked" then
		if (self.blocked_cool or 0) > 0 then
			self.avoid_side = self.avoid_side == "left" and "right" or "left"
		end
		self.blocked_cool = 1.5
	end
	self.blocked_cool = math.max((self.blocked_cool or 0) - dtime, 0)
	if status == "blocked" then
		-- Issue #85: Freie Richtung mit dem KLEINSTEN Ausschlag von der
		-- Wunschrichtung waehlen (90° vor 180°). Die alte Suche probierte
		-- erst drei Drehungen auf der bevorzugten Seite, bevor die andere
		-- Seite dran war — dadurch gewann an Ecken eine 180°-Richtung
		-- (umdrehen) gegen eine freie 90°-Richtung (an der Wand entlang),
		-- und der Cop pendelte vor Hindernissen hin und her. avoid_side
		-- entscheidet nur noch bei Gleichstand (beide 90°-Richtungen frei).
		local preferred = self.avoid_side or "right"
		local other = preferred == "left" and "right" or "left"
		local function rotated(d, side)
			return side == "left" and rotate_left(d) or rotate_right(d)
		end
		-- Review PR #94 P2: zusaetzlich die vier Himmelsrichtungen als
		-- Kandidaten. Bei diagonalen Anfluegen liegt die wandparallele
		-- Richtung zwischen den 90°-Drehungen — ohne die Kardinalen wich
		-- der Cop diagonal von der Wand ab und pendelte zwischen Wand
		-- und offenem Feld. Gewaehlt wird der freie Kandidat mit dem
		-- groessten dot (= kleinster Winkel) zur Wunschrichtung; bei
		-- Gleichstand gewinnt die Listenreihenfolge (bevorzugte Seite
		-- zuerst). Nur kardinale Zusatzkandidaten, weil die 0.7-Sonde
		-- bei Diagonalen in die eigene Zelle rundet.
		local candidates = {
			rotated(dir, preferred), rotated(dir, other),
			rotate_right(rotate_right(dir)),
			vector.new(1, 0, 0), vector.new(-1, 0, 0),
			vector.new(0, 0, 1), vector.new(0, 0, -1),
		}
		move_dir = nil
		local best_dot = -2
		for _, cand in ipairs(candidates) do
			local dot = cand.x * dir.x + cand.z * dir.z
			if dot > best_dot and check_path(pos, cand) ~= "blocked" then
				move_dir = cand
				best_dot = dot
			end
		end
		if not move_dir then
			-- allseitig versperrt: stehenbleiben
			self.object:set_velocity(vector.new(0, math.max(vel.y, -1), 0))
			return dist
		end
		-- Ecken-Erkennung wie bei den Passanten: Umgehungspunkt setzen,
		-- damit die Ausweichrichtung ein paar Schritte haelt.
		if not self.detour then
			self.detour = vector.add(pos, vector.multiply(move_dir, 4))
			self.detour_time = 0
			self.detour_dir = vector.new(move_dir.x, 0, move_dir.z)
		end
	end

	face_towards(self, vector.add(pos, move_dir), dtime)
	-- Kein Springen (wie die Passanten): Stufen bis 1 Node steigt die
	-- Patrouille per stepheight, alles andere umgeht sie ueber das
	-- Rechts-Ausweichen oben.
	self.object:set_velocity(vector.new(move_dir.x * speed,
		math.max(vel.y, -1), move_dir.z * speed))
	-- Feststecken erkennen: deutlich weniger bewegt als erwartet
	-- (z. B. an einer Laterne o.ae.) -> Timer hochzaehlen; PATROL/RETURN
	-- ueberspringen dann den Wegpunkt, statt ewig zu zappeln.
	local moved = anchor and vector.distance(pos, anchor) or math.huge
	if moved < speed * dtime * 0.5 then
		self.stuck_timer = (self.stuck_timer or 0) + dtime
	else
		self.stuck_timer = 0
	end
	self.move_anchor = pos
	return dist
end

-- Issue #85: Festgehangen obwohl die Sonde "frei" meldet (z. B. klemmt
-- die Kollisionsbox einer Laterne zwischen den Sondenzellen): aktiv eine
-- freie Richtung waehlen und als Umgehung setzen, statt nur den Wegpunkt
-- zu ueberspringen und stehen zu bleiben. Abgetastet werden die vier
-- Himmelsrichtungen — nur kardinal, denn die 0.7-Sonde rundet bei
-- Diagonalen in die eigene Zelle und meldete dort faelschlich "frei".
-- Die Blickrichtung selbst wird ausgelassen (dot >= 0.5: die Sonde
-- meldet sie ja als frei, klemmt aber in Wahrheit); senkrechte
-- Richtungen haben Vorrang vor der Rueckwaertsrichtung.
local function reorient(self)
	local pos = self.object:get_pos()
	if not pos then
		return false
	end
	local yaw = self.object:get_yaw()
	local fwd = vector.new(-math.sin(yaw), 0, math.cos(yaw))
	local best, best_score = nil, nil
	for _, d in ipairs({ vector.new(1, 0, 0), vector.new(-1, 0, 0),
		vector.new(0, 0, 1), vector.new(0, 0, -1) }) do
		local dot = d.x * fwd.x + d.z * fwd.z
		if dot < 0.5 and check_path(pos, d) ~= "blocked" then
			local score = math.abs(dot)
			if not best_score or score < best_score then
				best, best_score = d, score
			end
		end
	end
	if best then
		self.detour = vector.add(pos, vector.multiply(best, 3))
		self.detour_dir = vector.new(best.x, 0, best.z)
		self.detour_time = 0
		self.stuck_timer = 0
		return true
	end
	return false
end

TagAgitator.police_move = {
	face_towards = face_towards,
	move_towards = move_towards,
	reorient = reorient,
}
