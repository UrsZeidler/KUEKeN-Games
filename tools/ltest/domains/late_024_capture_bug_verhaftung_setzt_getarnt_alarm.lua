-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Hermetisch (Block steht am Suite-Ende): eigene Spielerliste, HUD an,
  -- kein laufendes Level; alles danach restaurieren.
  local saved_players = players_list
  players_list = {}
  local saved_eh = TagAgitator.config.enable_hud
  TagAgitator.config.enable_hud = true
  local saved_running = agitator.level.running
  agitator.level.running = false
  local function alarm_label(p)
    for k, h in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(h) == "table" and h.name == "agitator_tag_alarm" then
        return h.text
      end
    end
    return nil
  end
  local function alarm_icon_tex(p)
    for k, h in pairs(p) do
      if type(k) == "string" and k:sub(1, 3) == "hud"
          and type(h) == "table" and h.name == "agitator_tag_alarm_icon" then
        return h.text
      end
    end
    return nil
  end

  -- 1) Root Cause: Cache haelt den gerade Verhafteten -- der Cop darf
  -- daraus keinen Verdacht mehr ableiten und den Capture-Alarm nicht
  -- ueberschreiben.
  local vc = make_player("capcache", {x=3300, y=1, z=8})
  players_list[#players_list+1] = vc
  players_by_name["capcache"] = vc
  local copc_o = minetest.add_entity({x=3300, y=1, z=0}, "agitator_tag:police")
  local copc = copc_o:get_luaentity()
  copc.waypoints = nil
  copc.state = "PATROL"
  copc.object:set_yaw(0)
  -- Cache white-box primaeren (Muster wie andere Cop-Tests): der Cop
  -- hat den Spieler kurz VOR der Verhaftung gesehen.
  copc.perceived_player = vc
  copc.perceive_checked = true
  copc.perceive_acc = 0
  TagAgitator.police.arrest_player(vc)
  check("Capture-Bug: Verhaftung setzt Getarnt-Alarm",
    alarm_label(vc) == "Getarnt"
      and alarm_icon_tex(vc) == "agitator_hud_npc.png",
    tostring(alarm_label(vc)))
  -- Cop-Schritt INNERHALB des Cache-Intervalls (0,1 s < 0,2 s):
  police_def.on_step(copc, 0.1)
  check("Capture-Bug: Cache liefert Verhafteten nicht mehr an Cops",
    alarm_label(vc) == "Getarnt" and copc.state == "PATROL",
    string.format("alarm=%s state=%s", tostring(alarm_label(vc)),
      tostring(copc.state)))
  copc_o:remove()

  -- 1b) Frische Wahrnehmung (ohne Cache): der is_captured-Filter in
  -- find_visible_player (NPC-Pfad) muss greifen -- zweiphasig wie PR #79,
  -- aber fuer die NPC-Patrouille: Kontrolle mit freiem Opfer (muss
  -- gesehen werden), dann gefangenes Opfer (muss ignoriert werden).
  -- Assertion sofort nach dem Cop-Schritt, damit der periodische
  -- Re-Assert (Fix B) nicht maskieren kann. Nach der Verhaftung wird
  -- das Opfer wieder vor den Cop gesetzt (arrest_player teleportiert
  -- zum Spawn), damit nur der Filter ueber Sicht entschieden kann.
  local fc = make_player("capfilter", {x=3600, y=1, z=8})
  players_list[#players_list+1] = fc
  players_by_name["capfilter"] = fc
  fc:set_hp(20)
  local fcop_o = minetest.add_entity({x=3600, y=1, z=0}, "agitator_tag:police")
  local fcop = fcop_o:get_luaentity()
  fcop.waypoints = nil
  fcop.state = "PATROL"
  fcop.object:set_yaw(0)
  police_def.on_step(fcop, 0.2)
  local ctrl_state = fcop.state
  local ctrl_alarm = alarm_label(fc)
  TagAgitator.police.arrest_player(fc)
  fc:set_pos({x=3600, y=1, z=8})
  fcop.perceived_player = nil
  fcop.perceive_checked = false
  fcop.perceive_acc = 0
  fcop.state = "PATROL"
  fcop.suspicion_timer = 0
  fcop.lost_timer = 0
  police_def.on_step(fcop, 0.2)
  check("Capture-Bug: frische Wahrnehmung filtert Gefangene (NPC-Pfad)",
    ctrl_state == "SUSPICIOUS" and ctrl_alarm == "Verdacht"
      and fcop.state == "PATROL" and alarm_label(fc) == "Getarnt",
    string.format("kontrolle=%s/%s gefangen=%s/%s",
      tostring(ctrl_state), tostring(ctrl_alarm),
      tostring(fcop.state), tostring(alarm_label(fc))))
  fcop_o:remove()
  TagAgitator.captured.release(fc, "time")
  players_by_name["capfilter"] = nil

  -- 2) Invariante: der Capture-Globalstep bestaetigt den Modus-Alarm --
  -- selbst ein (fehlerhafter) Fremdeintrag wird innerhalb eines
  -- CHECK_INTERVAL korrigiert.
  TagAgitator.hud.set_alarm(vc, "verdacht")  -- simulierter Fremdeintrag
  check("Capture-Bug: Test-Voraussetzung Fremdeintrag steht",
    alarm_label(vc) == "Verdacht", tostring(alarm_label(vc)))
  for _, gs in ipairs(registered_globalsteps) do gs(0.5) end
  check("Capture-Bug: Globalstep stellt Capture-Alarm wieder her",
    alarm_label(vc) == "Getarnt"
      and alarm_icon_tex(vc) == "agitator_hud_npc.png",
    tostring(alarm_label(vc)))
  TagAgitator.captured.release(vc, "time")

  -- 3) HUD-Wechsel ueber alle Spieler-Zustaende (User-Wunsch):
  -- sicher -> verdacht -> verfolgung -> getarnt (stabil) -> sicher,
  -- plus Cop-Modus (stabil) -> sicher.
  local ws = make_player("statewalk", {x=3400, y=1, z=8})
  players_list[#players_list+1] = ws
  players_by_name["statewalk"] = ws
  for _, cb in ipairs(registered_on_join) do cb(ws) end
  check("Zustandswechsel: Join zeigt Sicher",
    alarm_label(ws) == "Sicher"
      and alarm_icon_tex(ws) == "agitator_hud_sicher.png",
    tostring(alarm_label(ws)))
  local wsc_o = minetest.add_entity({x=3400, y=1, z=0}, "agitator_tag:police")
  local wsc = wsc_o:get_luaentity()
  wsc.waypoints = nil
  wsc.state = "PATROL"
  wsc.object:set_yaw(0)
  police_def.on_step(wsc, 0.2)
  check("Zustandswechsel: Sichtkontakt zeigt Verdacht",
    wsc.state == "SUSPICIOUS" and alarm_label(ws) == "Verdacht"
      and alarm_icon_tex(ws) == "agitator_hud_verdacht.png",
    string.format("%s/%s", tostring(wsc.state), tostring(alarm_label(ws))))
  police_def.on_step(wsc, 1.0)
  police_def.on_step(wsc, 1.0)
  check("Zustandswechsel: Eskalation zeigt Verfolgung (pulsierend)",
    wsc.state == "CHASE" and alarm_label(ws) == "Verfolgung!"
      and (alarm_icon_tex(ws) or ""):match("^agitator_hud_verfolgung_[12]%.png$") ~= nil,
    string.format("%s/%s", tostring(wsc.state), tostring(alarm_label(ws))))
  TagAgitator.police.arrest_player(ws)
  check("Zustandswechsel: Verhaftung zeigt Getarnt",
    alarm_label(ws) == "Getarnt"
      and alarm_icon_tex(ws) == "agitator_hud_npc.png",
    tostring(alarm_label(ws)))
  -- Stabilitaet: weitere Cop- und Globalsteps duerfen den
  -- Capture-Alarm nicht mehr veraendern (der User-Bug).
  for _ = 1, 10 do
    police_def.on_step(wsc, 0.2)
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Zustandswechsel: Getarnt bleibt ueber viele Steps stabil",
    alarm_label(ws) == "Getarnt"
      and alarm_icon_tex(ws) == "agitator_hud_npc.png",
    tostring(alarm_label(ws)))
  TagAgitator.captured.release(ws, "time")
  check("Zustandswechsel: Freilassung zeigt wieder Sicher",
    alarm_label(ws) == "Sicher"
      and alarm_icon_tex(ws) == "agitator_hud_sicher.png",
    tostring(alarm_label(ws)))
  wsc_o:remove()

  -- Cop-Modus: Schlag auf eine Patrouille -> "Cop-Modus", stabil,
  -- Dienst-Ende -> "Sicher".
  local wc = make_player("statecop", {x=3500, y=1, z=8})
  players_list[#players_list+1] = wc
  players_by_name["statecop"] = wc
  for _, cb in ipairs(registered_on_join) do cb(wc) end
  local punch_o = minetest.add_entity({x=3500, y=1, z=7}, "agitator_tag:police")
  local punch_cop = punch_o:get_luaentity()
  police_def.on_punch(punch_cop, wc)
  check("Zustandswechsel: Schlag auf Cop zeigt Cop-Modus",
    TagAgitator.captured.is_captured("statecop")
      and alarm_label(wc) == "Cop-Modus"
      and alarm_icon_tex(wc) == "agitator_hud_cop.png",
    tostring(alarm_label(wc)))
  for _ = 1, 10 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
  end
  check("Zustandswechsel: Cop-Modus bleibt stabil",
    alarm_label(wc) == "Cop-Modus"
      and alarm_icon_tex(wc) == "agitator_hud_cop.png",
    tostring(alarm_label(wc)))
  TagAgitator.captured.release(wc, "time")
  check("Zustandswechsel: Dienst-Ende zeigt wieder Sicher",
    alarm_label(wc) == "Sicher"
      and alarm_icon_tex(wc) == "agitator_hud_sicher.png",
    tostring(alarm_label(wc)))
  punch_o:remove()

  players_by_name["capcache"] = nil
  players_by_name["statewalk"] = nil
  players_by_name["statecop"] = nil
  players_list = saved_players
  TagAgitator.config.enable_hud = saved_eh
  agitator.level.running = saved_running
end
