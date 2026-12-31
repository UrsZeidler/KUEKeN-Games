-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  local saved_get = minetest.settings.get
  local saved_globalsteps = registered_globalsteps
  local saved_join = registered_on_join
  local saved_leave = registered_on_leave
  local saved_mapgen_texture = agitator_mapgen.minimap_texture
  local saved_level97 = agitator_mapgen.LEVELS[97]
  local saved_current_level = agitator.current_level
  local saved_players_list = players_list
  local saved_police_active = TagAgitator.police.active
  local saved_graffiti_storage = TagAgitator.graffiti.storage
  local clamp_player = make_player("minimap_clamp_test", {x=0, y=1, z=0})
  local setting_cases = {
    {name="Default 24/3", setting_range=24, setting_ppn=3, range=24, ppn=3},
    {name="Maximum 64/8", setting_range=64, setting_ppn=8, range=64, ppn=8},
    {name="Settings 100/16 werden auf 64/8 geklemmt",
      setting_range=100, setting_ppn=16, range=64, ppn=8},
    {name="Minimum 8/1", setting_range=8, setting_ppn=1, range=8, ppn=1},
    {name="Settings 0/0 werden auf 8/1 geklemmt",
      setting_range=0, setting_ppn=0, range=8, ppn=1},
  }
  local map_cases = {
    {w=16, h=16}, {w=17, h=17}, {w=16, h=64}, {w=64, h=16},
    {w=48, h=48}, {w=128, h=128}, {w=256, h=256},
  }
  local results = {}
  for i in ipairs(setting_cases) do
    results[i] = {ok=false, detail="nicht ausgefuehrt"}
  end

  local function axis_ok(offset, canvas, base_size, map_size, range)
    if map_size <= 2 * range then
      return offset == math.floor((canvas - base_size) / 2)
        and offset >= 0 and offset + base_size <= canvas
    end
    return offset <= 0 and offset + base_size >= canvas
  end

  local function verify_texture(tex, map, settings)
    local cw, ch, ox, oz = tex:match(
      "^%[combine:(%d+)x(%d+):(-?%d+),(-?%d+)=")
    if not cw then
      return false, "Basis-Header fehlt: " .. tex
    end
    cw, ch, ox, oz = tonumber(cw), tonumber(ch), tonumber(ox), tonumber(oz)
    local window = 2 * settings.range * settings.ppn
    local base_w, base_h = map.w * settings.ppn, map.h * settings.ppn
    local base_ok = cw == window and ch == window
      and axis_ok(ox, cw, base_w, map.w, settings.range)
      and axis_ok(oz, ch, base_h, map.h, settings.range)
    local resize_ok = true
    if settings.ppn == 3 then
      resize_ok = tex:find("resize", 1, true) == nil
    else
      local expected = string.format("fake_base.png\\^[resize\\:%dx%d",
        base_w, base_h)
      resize_ok = tex:find(expected, 1, true) ~= nil
    end
    local sx, sz = tex:match(
      "%^%[combine:%d+x%d+:(-?%d+),(-?%d+)=agitator_core_minimap_dot_self%.png$")
    local self_ok = sx and sz and tonumber(sx) >= 0 and tonumber(sz) >= 0
      and tonumber(sx) + 9 <= cw and tonumber(sz) + 9 <= ch
    if not (base_ok and resize_ok and self_ok) then
      return false, string.format(
        "map=%dx%d canvas=%dx%d offset=%d,%d base=%dx%d self=%s,%s base_ok=%s resize_ok=%s self_ok=%s tex=%s",
        map.w, map.h, cw, ch, ox, oz, base_w, base_h, tostring(sx), tostring(sz),
        tostring(base_ok), tostring(resize_ok), tostring(self_ok), tex)
    end
    return true, ""
  end

  players_list = {clamp_player}
  TagAgitator.police.active = {}
  TagAgitator.graffiti.storage = {}
  agitator.current_level = 97
  agitator_mapgen.minimap_texture = function(level)
    if level == 97 then return "fake_base.png" end
    return saved_mapgen_texture(level)
  end

  local run_ok, run_err = pcall(function()
    for case_index, settings in ipairs(setting_cases) do
      registered_globalsteps = {}
      registered_on_join = {}
      registered_on_leave = {}
      minetest.settings.get = function(_, key)
        if key == "agitator_minimap_range" then
          return tostring(settings.setting_range)
        end
        if key == "agitator_minimap_ppn" then
          return tostring(settings.setting_ppn)
        end
        return nil
      end
      dofile("mods/agitator_core/minimap.lua")
      local case_ok, detail = true, ""
      for _, map in ipairs(map_cases) do
        agitator_mapgen.LEVELS[97] = {
          map={w=map.w, h=map.h, rows={}, meta={}},
        }
        local origin = agitator_mapgen.level_origin(97)
        local positions = {
          {x=map.w / 2, z=map.h / 2}, {x=0, z=0},
          {x=map.w - 1, z=map.h - 1}, {x=map.w - 1, z=0},
          {x=0, z=map.h - 1},
        }
        for _, position in ipairs(positions) do
          clamp_player:set_pos(vector.new(origin.x + position.x, 1,
            origin.z + position.z))
          local ok, tex = pcall(agitator.minimap_texture, clamp_player)
          if not ok or type(tex) ~= "string" then
            case_ok = false
            detail = string.format("map=%dx%d pos=%s,%s ok=%s err=%s",
              map.w, map.h, tostring(position.x), tostring(position.z),
              tostring(ok), tostring(tex))
            break
          end
          local valid, verify_detail = verify_texture(tex, map, settings)
          if not valid then
            case_ok = false
            detail = string.format("pos=%s,%s %s", tostring(position.x),
              tostring(position.z), verify_detail)
            break
          end
        end
        if not case_ok then break end
      end
      results[case_index] = {ok=case_ok, detail=detail}
    end
  end)

  minetest.settings.get = saved_get
  registered_globalsteps = {}
  registered_on_join = {}
  registered_on_leave = {}
  dofile("mods/agitator_core/minimap.lua")
  registered_globalsteps = saved_globalsteps
  registered_on_join = saved_join
  registered_on_leave = saved_leave
  agitator_mapgen.minimap_texture = saved_mapgen_texture
  agitator_mapgen.LEVELS[97] = saved_level97
  agitator.current_level = saved_current_level
  players_list = saved_players_list
  TagAgitator.police.active = saved_police_active
  TagAgitator.graffiti.storage = saved_graffiti_storage

  for i, settings in ipairs(setting_cases) do
    check("Minimap Issue #122: " .. settings.name,
      run_ok and results[i].ok,
      string.format("run_ok=%s err=%s %s", tostring(run_ok),
        tostring(run_err), results[i].detail))
  end
end

do
  -- Cop-KI: Gefangene Spieler zaehlen nicht als Opfer. Waehrend des
  -- cop_ai.lua-Refactorings aufgedeckt (Probe B): die Victim-Bedingung
  -- in cop_visible_victim (frueher "not captured[oname]", jetzt
  -- is_captured-Swap) war ohne diesen Check mutations-unempfindlich.
  -- Zweiteilig wie Batch 6c: Kontrolle mit freiem Opfer (muss gesehen
  -- werden), dann gefangenes Opfer (muss ignoriert werden). Direktaufruf
  -- von cop_ai.ai_step statt Globalstep-Lotterie; 10 x 0.1 s = 1 s,
  -- unter COP_SUSPICION_TIME (1.5 s), damit es nur um Verdacht geht.
  local saved_players = players_list
  local saved_cn = players_by_name["copx17"]
  local saved_vn = players_by_name["victimx17"]
  local copx = make_player("copx17", {x=-288, y=1, z=12})
  local victimx = make_player("victimx17", {x=-288, y=1, z=16})
  players_list = {copx, victimx}
  players_by_name["copx17"] = copx
  players_by_name["victimx17"] = victimx
  copx.look_yaw = 0  -- Blick +Z, Opfer 4 Nodes davor
  TagAgitator.captured.start(copx, 60, "cop")
  local ai_step = TagAgitator.cop_ai.ai_step
  local stx = TagAgitator.captured.debug_state("copx17")
  -- Kontrolle: freies Opfer im Sichtkegel -> Verdacht
  for _ = 1, 10 do ai_step(copx, stx, 0.1) end
  local ctrl_state = stx.ai and stx.ai.state
  -- Test: Opfer gefangen (Passanten-Modus) -> ignoriert
  TagAgitator.captured.start(victimx, 60)
  stx.ai = nil
  copx:set_pos({x=-288, y=1, z=12})
  for _ = 1, 10 do ai_step(copx, stx, 0.1) end
  local cap_state = stx.ai and stx.ai.state
  check("Cop-KI: gefangene Spieler werden nicht als Opfer gesehen",
    ctrl_state ~= nil and ctrl_state ~= "patrol" and cap_state == "patrol",
    string.format("kontrolle=%s gefangen=%s",
      tostring(ctrl_state), tostring(cap_state)))
  TagAgitator.captured.release(copx, "test")
  TagAgitator.captured.release(victimx, "test")
  players_list = saved_players
  players_by_name["copx17"] = saved_cn
  players_by_name["victimx17"] = saved_vn
  TagAgitator.hud.clear(copx)
  TagAgitator.hud.clear(victimx)
end

do
  -- Cop-KI: Der Alarm eines bereits gefangenen Opfers bleibt beim
  -- Chase-Ende erhalten (Review PR #79 P2). Die Guard-Bedingung in
  -- cop_reset_victim_alarm (is_captured-Swap) war ohne diesen Check
  -- mutations-unempfindlich. Zweiteilig: Kontrolle mit freiem Opfer
  -- (Chase-Ende setzt den ROT-Alarm zurueck -> Reset-Pfad laeuft),
  -- dann gefangenes Opfer mit NPC-Alarm (muss unveraendert bleiben).
  local saved_players = players_list
  local saved_cn = players_by_name["copx18"]
  local saved_vn = players_by_name["victimx18"]
  local copx = make_player("copx18", {x=-288, y=1, z=12})
  local victimx = make_player("victimx18", {x=-288, y=1, z=16})
  players_list = {copx, victimx}
  players_by_name["copx18"] = copx
  players_by_name["victimx18"] = victimx
  copx.look_yaw = 0
  TagAgitator.captured.start(copx, 60, "cop")
  local stx = TagAgitator.captured.debug_state("copx18")
  local ai_step = TagAgitator.cop_ai.ai_step

  local function alarm_text(pl)
    for k, v in pairs(pl) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(v) == "table" and v.name == "tag_agitator_alarm" then
        return v.text
      end
    end
    return nil
  end

  -- Kontrolle: freies Opfer -> Verfolgung (ROT), Chase-Ende setzt
  -- den Alarm zurueck (Reset-Pfad laeuft nachweisbar).
  for _ = 1, 20 do ai_step(copx, stx, 0.1) end  -- 2 s: Verdacht -> Chase
  local rot_alarm = alarm_text(victimx)
  TagAgitator.cop_ai.end_chase(stx.ai)
  local ctrl_alarm = alarm_text(victimx)

  -- Test: Opfer verhaftet (NPC-Alarm + gefangen), Chase-Ende darf den
  -- Alarm nicht antasten. AI-Zustand white-box wie in Batch 5b.
  TagAgitator.police.arrest_player(victimx)
  local npc_alarm = alarm_text(victimx)
  stx.ai = { state = "chase", target_name = "victimx18", lost_timer = 0,
    suspicion_timer = 0, wp_index = 1, yaw = 0 }
  TagAgitator.cop_ai.end_chase(stx.ai)
  local cap_alarm = alarm_text(victimx)

  check("Cop-KI: Alarm eines gefangenen Opfers bleibt beim Chase-Ende erhalten",
    rot_alarm ~= nil and rot_alarm:find("Verfolgung", 1, true) ~= nil
      and ctrl_alarm ~= nil and ctrl_alarm ~= rot_alarm
      and npc_alarm ~= nil and npc_alarm:find("Getarnt", 1, true) ~= nil
      and cap_alarm == npc_alarm,
    string.format("rot=%s ctrl=%s npc=%s cap=%s",
      tostring(rot_alarm), tostring(ctrl_alarm),
      tostring(npc_alarm), tostring(cap_alarm)))
  TagAgitator.captured.release(copx, "test")
  TagAgitator.captured.release(victimx, "test")
  players_list = saved_players
  players_by_name["copx18"] = saved_cn
  players_by_name["victimx18"] = saved_vn
  TagAgitator.hud.clear(copx)
  TagAgitator.hud.clear(victimx)
end

-- Bug PR #93 (User-Report mit Screenshot): Gefangener zeigte kurz
-- "Getarnt", dann dauerhaft "Verdacht". Ursache: der Wahrnehmungs-
-- Cache lieferte den gerade Verhafteten noch an Cops, die den
-- Capture-Alarm ueberschrieben -- und niemand bestaetigte den
-- Capture-Alarm erneut. Fixes: Cache validiert is_captured erneut
-- (police_perception.visible_player), Capture-Globalstep bestaetigt
-- den Modus-Alarm periodisch (captured.lua). Der Block prueft beides
-- und den HUD-Wechsel ueber ALLE Spieler-Zustaende.
