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

-- set_node/swap_node mutieren das zuletzt geschriebene Voxelmanip (vm_last).
function minetest.set_node(p, node)
  local v, x, y, z = vm_last, math.floor(p.x), math.floor(p.y), math.floor(p.z)
  local e = v and v.emin
  if e and x >= e.x and y >= e.y and z >= e.z
    and x <= v.emax.x and y <= v.emax.y and z <= v.emax.z then
    v.data[(z - e.z) * v.W * v.H + (y - e.y) * v.W + (x - e.x) + 1] = minetest.get_content_id(node.name)
  end
end
function minetest.swap_node(p, node) minetest.set_node(p, node) end
