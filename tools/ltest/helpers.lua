-- luacheck: ignore
-- Aus dem bisherigen Behavior-Harness ausgelagerter Engine-/Testcode.
function node_at(x, y, z)
  local v = vm_last
  if not v then return 0 end
  local e, a = v.emin, v.emax
  if x < e.x or x > a.x or y < e.y or y > a.y or z < e.z or z > a.z then
    return 0
  end
  local W, H = v.W, v.H
  local idx = (z - e.z) * W * H + (y - e.y) * W + (x - e.x) + 1
  return v.data[idx] or 0
end
