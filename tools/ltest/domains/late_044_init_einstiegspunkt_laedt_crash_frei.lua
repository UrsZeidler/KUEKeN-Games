-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.


do
  -- Coverage Batch 1e: tag_agitator/init.lua (Einstiegspunkt) — Load-Kette,
  -- graffiti.load beim Start und persist ueber on_shutdown waren ungesichert.
  -- ALS LETZTER Testblock: das Nachladen registriert Globalsteps doppelt,
  -- danach folgt nur noch die Ergebnis-Ausgabe.
  TagAgitator.graffiti.clear_all()
  storage_data["graffiti"] = nil
  local pos = {x=600, y=1, z=600}
  TagAgitator.graffiti.place_graffiti(pos, {x=0, y=0, z=1}, nil)
  local key = minetest.pos_to_string(pos)
  for k in pairs(TagAgitator.graffiti.storage) do
    TagAgitator.graffiti.storage[k] = nil
  end
  local n_shutdown_vorher = #registered_shutdown
  local ok, err = pcall(dofile, "mods/tag_agitator/init.lua")
  check("Init: Einstiegspunkt laedt crash-frei", ok == true, tostring(err))
  check("Init: Start liest Graffiti-Storage ein (graffiti.load)",
    ok == true and TagAgitator.graffiti.storage[key] ~= nil,
    string.format("ok=%s key=%s", tostring(ok),
      tostring(TagAgitator.graffiti.storage[key] ~= nil)))
  check("Init: on_shutdown zusaetzlich registriert",
    #registered_shutdown > n_shutdown_vorher,
    string.format("%d -> %d", n_shutdown_vorher, #registered_shutdown))
  storage_data["graffiti"] = nil
  for i = n_shutdown_vorher + 1, #registered_shutdown do
    registered_shutdown[i]()
  end
  check("Init: Shutdown-Handler persistiert den Storage",
    storage_data["graffiti"] ~= nil and storage_data["graffiti"] ~= "",
    tostring(storage_data["graffiti"]))
  TagAgitator.graffiti.clear_all()
  storage_data["graffiti"] = nil
end

 fails = 0
for _, r in ipairs(results) do
  print((r.ok and "PASS" or "FAIL") .. "  " .. r.name .. (r.ok and "" or ("  -- " .. r.detail)))
  if not r.ok then fails = fails + 1 end
end
print(("\n%d/%d bestanden"):format(#results - fails, #results))
if fails > 0 then os.exit(1) end
