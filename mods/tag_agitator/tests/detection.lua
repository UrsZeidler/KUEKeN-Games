-- TagAgitator – Detection-Unit-Test
-- Eigenstaendig ausfuehrbar: lua tests/detection.lua  (Exit-Code 0 bei Erfolg)
-- Stubbt die Minetest-Umgebung (vector, core/minetest) und prueft die
-- Funktionen aus src/detection.lua.

local here = (arg and arg[0] and arg[0]:match("^(.*)/[^/]+$")) or "."
local modpath = here .. "/../src"

-- ---- Minetest-Vektor-Stub ------------------------------------------------

local vecmeta = {
	__index = function(_, k)
		if k == "x" or k == "y" or k == "z" then
			return 0
		end
	end,
}

local function vec(x, y, z)
	return setmetatable({ x = x or 0, y = y or 0, z = z or 0 }, vecmeta)
end

local vector = {}

function vector.new(x, y, z)
	return vec(x, y, z)
end

function vector.copy(v)
	return vec(v.x, v.y, v.z)
end

function vector.add(a, b)
	return vec(a.x + b.x, a.y + b.y, a.z + b.z)
end

function vector.subtract(a, b)
	return vec(a.x - b.x, a.y - b.y, a.z - b.z)
end

function vector.multiply(a, s)
	return vec(a.x * s, a.y * s, a.z * s)
end

function vector.dot(a, b)
	return a.x * b.x + a.y * b.y + a.z * b.z
end

function vector.length(v)
	return math.sqrt(v.x * v.x + v.y * v.y + v.z * v.z)
end

function vector.normalize(v)
	local len = vector.length(v)
	if len == 0 then
		return vec(0, 0, 0)
	end
	return vec(v.x / len, v.y / len, v.z / len)
end

function vector.distance(a, b)
	local dx, dy, dz = a.x - b.x, a.y - b.y, a.z - b.z
	return math.sqrt(dx * dx + dy * dy + dz * dz)
end

function vector.equals(a, b)
	return a.x == b.x and a.y == b.y and a.z == b.z
end

-- ---- Minetest-Core-Stub --------------------------------------------------

local minetest = {
	log = function() end,
	settings = {
		get = function() return nil end,
	},
}

-- Standard: freie Sicht; der Wand-Test ueberschreibt das lokal.
function minetest.line_of_sight()
	return true
end

-- globals fuer das Modul (lokale Namen wuerden bei Zuweisung nicht global)
_G.core = minetest
_G.minetest = minetest
_G.vector = vector

-- ---- Modul laden ---------------------------------------------------------

TagAgitator = {
	config = {
		police_sight_range = 15,
		police_fov_deg = 90,
	},
}

dofile(modpath .. "/config.lua")
TagAgitator.config.police_sight_range = 15
TagAgitator.config.police_fov_deg = 90
dofile(modpath .. "/detection.lua")

local detection = TagAgitator.detection

-- ---- Testlauf ------------------------------------------------------------

local passed = 0
local failed = 0

local function check(name, cond)
	if cond then
		passed = passed + 1
		print("PASS  " .. name)
	else
		failed = failed + 1
		print("FAIL  " .. name)
	end
end

-- in_fov: yaw = 0 blickt nach +Z, fov = 90 (Halbwinkel 45 Grad)
local obs = vec(0, 0, 0)
local yaw0 = 0

check("in_fov 0 Grad -> true",
	detection.in_fov(obs, yaw0, vec(0, 0, 10), 90) == true)
check("in_fov 45 Grad (Rand) -> true",
	detection.in_fov(obs, yaw0, vec(10, 0, 10), 90) == true)
check("in_fov 89 Grad -> false",
	detection.in_fov(obs, yaw0,
		vec(10 * math.sin(math.rad(89)), 0, 10 * math.cos(math.rad(89))), 90) == false)
check("in_fov 90 Grad -> false",
	detection.in_fov(obs, yaw0, vec(10, 0, 0), 90) == false)
check("in_fov hinter dem Beobachter (180 Grad) -> false",
	detection.in_fov(obs, yaw0, vec(0, 0, -10), 90) == false)
check("in_fov mit groesserem Kegel (fov=180, 89 Grad) -> true",
	detection.in_fov(obs, yaw0,
		vec(10 * math.sin(math.rad(89)), 0, 10 * math.cos(math.rad(89))), 180) == true)

-- distance
check("distance 3-4-5-Dreieck == 5",
	math.abs(detection.distance(vec(0, 0, 0), vec(3, 4, 0)) - 5) < 1e-9)

-- has_line_of_sight: gleiche Position -> false
check("has_line_of_sight pos1 == pos2 -> false",
	detection.has_line_of_sight(vec(1, 2, 3), vec(1, 2, 3)) == false)

-- freie Sicht
check("has_line_of_sight ohne Hindernis -> true",
	detection.has_line_of_sight(vec(0, 0, 0), vec(5, 0, 5)) == true)

-- Wand zwischen zwei Positionen: line_of_sight liefert false
local los_backup = minetest.line_of_sight
core.line_of_sight = function()
	return false
end
check("has_line_of_sight mit Wand zwischen den Positionen -> false",
	detection.has_line_of_sight(vec(0, 0, 0), vec(5, 0, 5)) == false)
core.line_of_sight = los_backup

-- can_see: Distanz ueber sight_range -> false
check("can_see ausserhalb der Sichtweite -> false",
	detection.can_see(obs, yaw0, vec(0, 0, 40)) == false)
-- can_see: in Reichweite, frontal, freie Sicht -> true
check("can_see frontal in Reichweite -> true",
	detection.can_see(obs, yaw0, vec(0, 0, 10)) == true)

-- ---- Ergebnis ------------------------------------------------------------

print(("\n%d bestanden, %d fehlgeschlagen"):format(passed, failed))
if failed > 0 then
	os.exit(1)
end
os.exit(0)
