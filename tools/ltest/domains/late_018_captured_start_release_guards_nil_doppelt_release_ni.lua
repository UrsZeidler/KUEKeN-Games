-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Coverage Batch 5b: captured.lua — Config-Defaults (captured_time/
  -- symbol_radius/wander_speed bei 0), start/release/reapply-Guards,
  -- reapply-Meta-Clear, near_symbol bei Storage nil, Symbol-Frei-
  -- schaltung mit Default-Radius, Wander-Schritt mit Default-Speed
  -- und Cop-KI: Suspicion-Lost-Ruecksetzung (Z506-514), Chase ohne
  -- Ziel (Z538-539), airborne-blockiert-Schritt (Z334).
  -- Eigene VM-Welt weit abseits (x/z 1950..2050), players_list wird
  -- fuer die Dauer des Blocks isoliert; alles wird restauriert.
  -- Nicht abgedeckt (dokumentiert im PR): wander_step dir<0.01 (Z221,
  -- unerreichbar: Ziel <0.6 wird ersetzt, pick_target >= 3 entfernt),
  -- cop_sound ohne Datei (Z269, alle vier Sounddateien vorhanden),
  -- cop_set_target gleicher Name (Z398, alle drei Aufrufstellen
  -- pruefen die Ungleichheit vorab).
  local cap = TagAgitator.captured
  local saved_plist = players_list
  local saved_vm = vm_last
  local saved_ct = TagAgitator.config.captured_time
  local saved_cr = TagAgitator.config.captured_symbol_radius
  local saved_cs = TagAgitator.config.captured_speed
  players_list = {}

  local cobble
  for id, n in pairs(cid_name) do
    if n == "agitator_nodes:cobble" then cobble = id end
  end

  -- Welt mit Boden y=0 und optional zusaetzlichen Zellen {x,y,z}
  local function build_world(x0, z0, x1, z1, cells)
    local vm = minetest.get_voxel_manip({x=x0, y=0, z=z0}, {x=x1, y=5, z=z1})
    local emin, emax = vm:get_emerged_area()
    local data = vm:get_data()
    local W, H = emax.x - emin.x + 1, emax.y - emin.y + 1
    local function set_cid(x, y, z, cid)
      data[(z - emin.z) * W * H + (y - emin.y) * W + (x - emin.x) + 1] = cid
    end
    for x = x0, x1 do
      for z = z0, z1 do
        set_cid(x, 0, z, cobble)
      end
    end
    for _, c in ipairs(cells or {}) do
      set_cid(c[1], c[2], c[3], cobble)
    end
    vm:set_data(data)
    vm:write_to_map()
  end

  local function add_player(name, x, y, z)
    local pl = make_player(name, {x=x, y=y, z=z})
    players_by_name[name] = pl
    players_list[#players_list + 1] = pl
    return pl
  end

  local function run_steps(n, dtime)
    for _ = 1, n do
      for _, gs in ipairs(registered_globalsteps) do gs(dtime) end
    end
  end

  build_world(1950, 1950, 2050, 2050)

  -- 1) start-Guards (Z580/584) + release-Guards (Z641)
  local r_nil = cap.start(nil)
  local p5g = add_player("cap5g", 2000, 1, 2000)
  local r_first = cap.start(p5g)
  local r_second = cap.start(p5g)
  local rel_nil = cap.release(nil)
  local rel_ok = cap.release(p5g)
  check("Captured start/release: Guards (nil, doppelt, release nil)",
    r_nil == false and r_first == true and r_second == false
      and rel_nil == false and rel_ok == true,
    string.format("%s/%s/%s/%s/%s", tostring(r_nil), tostring(r_first),
      tostring(r_second), tostring(rel_nil), tostring(rel_ok)))
  players_by_name["cap5g"] = nil
  players_list[#players_list] = nil

  -- 2) captured_time-Default (Z56): Config 0 -> 180 s
  TagAgitator.config.captured_time = 0
  local p5t = add_player("cap5t", 2000, 1, 2000)
  cap.start(p5t)
  local dur5t = cap.debug_state("cap5t")
  TagAgitator.config.captured_time = saved_ct
  check("Captured Config: captured_time 0 -> Default 180 s",
    dur5t ~= nil and dur5t.duration == 180,
    tostring(dur5t and dur5t.duration))
  cap.release(p5t)
  players_by_name["cap5t"] = nil
  players_list[#players_list] = nil

  -- 3) reapply-Guard (Z691) + Meta-Clear (Z727-728)
  local ok_reapply = pcall(function() cap.reapply(nil) end)
  local p5r = add_player("cap5r", 2000, 1, 2000)
  p5r:get_meta():set_string("tag_agitator_captured", "999")
  p5r:get_meta():set_string("tag_agitator_captured_mode", "passant")
  cap.reapply(p5r)
  local meta_raw = p5r:get_meta():get_string("tag_agitator_captured")
  local meta_mode = p5r:get_meta():get_string("tag_agitator_captured_mode")
  check("Captured reapply: Guard nil + Meta-Clear ohne Zustand",
    ok_reapply and meta_raw == "" and meta_mode == "",
    string.format("ok=%s raw=%s mode=%s", tostring(ok_reapply),
      tostring(meta_raw), tostring(meta_mode)))
  players_by_name["cap5r"] = nil
  players_list[#players_list] = nil

  -- 4) near_symbol bei Storage nil (Z141): kein Release, kein Fehler.
  -- Weisse Box: storage ist in Produktion nie nil (graffiti.load()
  -- haelt die Initial-{} auch bei Lesefehlern), der Guard ist
  -- Defensiv. respawn_all iteriert unguarded ueber storage und wuerde
  -- im selben Globalstep-Rundlauf crashen - waehrend des Fensters
  -- gestubbt (im PR dokumentiert).
  local p5n = add_player("cap5n", 2000, 1, 2000)
  cap.start(p5n)
  local saved_storage = TagAgitator.graffiti.storage
  local old_respawn = TagAgitator.graffiti.respawn_all
  TagAgitator.graffiti.respawn_all = function() end
  TagAgitator.graffiti.storage = nil
  local ok_storage = pcall(function() run_steps(8, 0.1) end)
  TagAgitator.graffiti.storage = saved_storage
  TagAgitator.graffiti.respawn_all = old_respawn
  local still5n = cap.is_captured("cap5n")
  check("Captured near_symbol: Storage nil -> kein Release, kein Fehler",
    ok_storage and still5n == true,
    string.format("ok=%s captured=%s", tostring(ok_storage), tostring(still5n)))
  cap.release(p5n)
  players_by_name["cap5n"] = nil
  players_list[#players_list] = nil

  -- 5) symbol_radius-Default (Z64): Config 0 -> 3.0, Symbol bei 2.5
  -- befreit den Passanten
  TagAgitator.graffiti.clear_all()
  TagAgitator.graffiti.storage["k5s"] = {
    pos = {x = 2002.5, y = 0.5, z = 2000},
    dir = {x = 1, y = 0, z = 0},
  }
  TagAgitator.config.captured_symbol_radius = 0
  local p5s = add_player("cap5s", 2000, 1, 2000)
  cap.start(p5s)
  run_steps(10, 0.1)
  TagAgitator.config.captured_symbol_radius = saved_cr
  local freed5s = cap.is_captured("cap5s") == false
  check("Captured Config: symbol_radius 0 -> Default 3.0 (Symbol bei 2.5 befreit)",
    freed5s, tostring(cap.is_captured("cap5s")))
  TagAgitator.graffiti.clear_all()
  players_by_name["cap5s"] = nil
  players_list[#players_list] = nil

  -- 6) wander_speed-Default (Z72): Config 0 -> 1.2, Schritt 0.12
  TagAgitator.config.captured_speed = 0
  local p5w = add_player("cap5w", 2000, 1, 2000)
  cap.start(p5w)
  local st5w = cap.debug_state("cap5w")
  st5w.target = {x = 2005, y = 0.5, z = 2000}
  st5w.target_age = 0
  local wx0 = p5w:get_pos().x
  run_steps(1, 0.1)
  local moved5w = math.abs(p5w:get_pos().x - wx0)
  TagAgitator.config.captured_speed = saved_cs
  check("Captured Config: captured_speed 0 -> Default 1.2 (Schritt 0.12)",
    math.abs(moved5w - 0.12) < 0.001, string.format("moved=%.4f", moved5w))
  cap.release(p5w)
  players_by_name["cap5w"] = nil
  players_list[#players_list] = nil

  -- 7) Cop-KI Suspicion-Lost (Z506-514): Opfer sichtbar -> Verdacht,
  -- dann hinter den Cop teleportiert -> nach 2 s zurueck zu Patrol.
  -- Hermetisch gehärtet (Issue #85): Das Opfer kommt 20 Nodes hinter den
  -- Cop — ausserhalb der Sichtweite (15), egal wohin der Cop sich durch
  -- die deterministische Zufallssequenz danach dreht. Vor der Haertung kippte
  -- der Check, sobald eine Code-Aenderung die Sequenz verschob und der Cop
  -- das nur 4 Nodes entfernte Opfer beim Umdrehen wieder sah.
  local c5s = add_player("cop5s", 2000, 1, 2000)
  local v5s = add_player("vic5s", 2000, 1, 2004)
  v5s:set_hp(20)
  cap.start(c5s, nil, "cop")
  run_steps(6, 0.1)
  local ai5s = cap.debug_state("cop5s").ai
  local state_susp = ai5s and ai5s.state
  v5s:set_pos({x = 2000, y = 0.5, z = 1980})
  run_steps(25, 0.1)
  local ai5s_nach = cap.debug_state("cop5s").ai
  check("Cop-KI: Verdacht verloren -> Patrol, Ziel aufgeloest (Z506-514)",
    state_susp == "suspicious" and ai5s_nach ~= nil
      and ai5s_nach.state == "patrol" and ai5s_nach.target_name == nil,
    string.format("vorher=%s nachher=%s target=%s", tostring(state_susp),
      tostring(ai5s_nach and ai5s_nach.state),
      tostring(ai5s_nach and ai5s_nach.target_name)))
  cap.release(c5s)
  players_by_name["cop5s"] = nil
  players_by_name["vic5s"] = nil
  players_list = {}

  -- 8) Cop-KI Chase ohne Ziel (Z538-539): last_known nil -> end_chase
  local c5c = add_player("cop5c", 2000, 1, 2000)
  cap.start(c5c, nil, "cop")
  local st5c = cap.debug_state("cop5c")
  st5c.ai = {state = "chase", target_name = "ghost5c", last_known = nil,
    lost_timer = 0, suspicion_timer = 0, yaw = 0}
  run_steps(1, 0.1)
  local ai5c = cap.debug_state("cop5c").ai
  check("Cop-KI: Chase ohne Ziel -> end_chase (Z538-539)",
    ai5c ~= nil and ai5c.state == "patrol" and ai5c.target_name == nil,
    string.format("state=%s target=%s", tostring(ai5c and ai5c.state),
      tostring(ai5c and ai5c.target_name)))
  cap.release(c5c)
  players_by_name["cop5c"] = nil
  players_list = {}

  -- 9) Cop-KI airborne + blockiert (Z334): Sprunghoehe y=2.5, Wandzelle
  -- auf y=3 im Zielschritt -> Position bleibt stehen
  build_world(1950, 1950, 2050, 2050, {{2010, 3, 2010}})
  local c5a = add_player("cop5a", 2009.7, 1, 2010)
  cap.start(c5a, nil, "cop")
  c5a:set_pos({x = 2009.7, y = 2.5, z = 2010})
  c5a:set_controls({jump = true})
  local st5a = cap.debug_state("cop5a")
  st5a.ai = {state = "chase", target_name = "ghost5a",
    last_known = {x = 2015, y = 2.5, z = 2010},
    lost_timer = 0, suspicion_timer = 0, yaw = 0}
  run_steps(1, 0.1)
  local px5a = c5a:get_pos().x
  check("Cop-KI: airborne + Wand im Schritt -> Position haelt (Z334)",
    math.abs(px5a - 2009.7) < 0.001, string.format("x=%.4f", px5a))
  cap.release(c5a)
  players_by_name["cop5a"] = nil
  players_list = {}

  -- Restore
  players_list = saved_plist
  vm_last = saved_vm
  TagAgitator.config.captured_time = saved_ct
  TagAgitator.config.captured_symbol_radius = saved_cr
  TagAgitator.config.captured_speed = saved_cs
  TagAgitator.graffiti.clear_all()
end
