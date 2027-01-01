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

-- Facedir-Mapping (vereinfacht, deterministisch; Tests pruefen nur Platzierung).
function minetest.dir_to_facedir(dir, is_wallmounted)
  if is_wallmounted then
    if dir.y > 0.5 then return 0 end
    if dir.y < -0.5 then return 1 end
    if dir.x > 0.5 then return 2 end
    if dir.x < -0.5 then return 3 end
    if dir.z > 0.5 then return 4 end
    return 5
  end
  if math.abs(dir.x) > math.abs(dir.z) then
    if dir.x > 0 then return 3 end
    return 1
  end
  if dir.z > 0 then return 0 end
  return 2
end

-- Node-Timer fuer on_timer-basiertes Blinken (Issue #83).
node_timers = {}
function minetest.get_node_timer(pos)
  local key = math.floor(pos.x) .. "," .. math.floor(pos.y) .. "," .. math.floor(pos.z)
  return {
    start = function(_, t) node_timers[key] = { pos = pos, elapsed = t } end,
    stop = function() node_timers[key] = nil end,
  }
end
function run_node_timers()
  for key, t in pairs(node_timers) do
    local node = minetest.get_node(t.pos)
    local def = registered_nodes[node.name]
    if def and def.on_timer then
      if def.on_timer(t.pos, t.elapsed) ~= true then node_timers[key] = nil end
    end
  end
end
