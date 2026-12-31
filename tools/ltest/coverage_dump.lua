-- luacheck: ignore
-- Aus dem bisherigen Behavior-Harness ausgelagerter Engine-/Testcode.
local out = io.open(cov_out_path, "w")
for src, lines in pairs(_G.__cov) do
  local lns = {}
  for ln in pairs(lines) do lns[#lns+1] = tonumber(ln) end
  table.sort(lns)
  local strs = {}
  for _, ln in ipairs(lns) do strs[#strs+1] = tostring(ln) end
  out:write(src .. " " .. table.concat(strs, ",") .. "\n")
end
out:close()
local out2 = io.open(cov_lines_out_path, "w")
for src, lines in pairs(_G.__covlines) do
  local lns = {}
  for ln in pairs(lines) do lns[#lns+1] = tonumber(ln) end
  table.sort(lns)
  local strs = {}
  for _, ln in ipairs(lns) do strs[#strs+1] = tostring(ln) end
  out2:write(src .. " " .. table.concat(strs, ",") .. "\n")
end
out2:close()
local out3 = io.open(cov_active_out_path, "w")
for src, lines in pairs(_G.__covactive) do
  local lns = {}
  for ln in pairs(lines) do lns[#lns+1] = tonumber(ln) end
  table.sort(lns)
  local strs = {}
  for _, ln in ipairs(lns) do strs[#strs+1] = tostring(ln) end
  out3:write(src .. " " .. table.concat(strs, ",") .. "\n")
end
out3:close()
