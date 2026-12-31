-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late_level_6_altstadt_produktiv_geladen.

  pending = {}
  agitator.level.running = true
  agitator.win_level()
   planned6_final = #pending > 0 and agitator.current_level == 6
  for _, p in ipairs(pending) do p.f() end
   advanced6_final = agitator.current_level == 7
    and agitator.level.running == true
  check("Level 6 Altstadt: Auto-Advance zu Level 7",
    planned6_final and advanced6_final,
    string.format("planned=%s advanced=%s current=%s",
      tostring(planned6_final), tostring(advanced6_final),
      tostring(agitator.current_level)))
  pending = {}
  agitator.start_level(2)
  for _, p in ipairs(pending) do p.f() end
  math.random = saved_random6
  players_list, pending = saved_players6, saved_pending6
