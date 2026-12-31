-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Review PR #95 P2: Rebuild auf persistenter Map muss Legacy-Nodes
  -- im Bau-Volumen entfernen (Issue-#90-Folge: alte Werbetafel-Paneele
  -- in Strassenzellen wuerden mit der neuen Full-Cube-Definition als
  -- schwebende solide Bloecke haengen bleiben). Der Stub-get_voxel_
  -- manip liefert pro Aufruf frische Daten — Persistenz wird durch
  -- ein vorbefuelltes data-Array simuliert: eine alte Billboard-Node
  -- in einer offenen Strassenzelle auf ground_y + 2, die der Build
  -- nicht ueberschreibt. Nach dem Fix muss die Zelle luft sein.
  -- Faellt der Testblock ans Suite-Ende, weil build_level vm_last/
  -- vm_all schreibt (vm_last wird restauriert); build_level nutzt
  -- rng_for (eigener LCG), kein math.random — keine Folgen-Verschiebung.
  local fake = 97
  local saved_level = agitator_mapgen.LEVELS[fake]
  local cfg = {}
  for k, v in pairs(agitator_mapgen.LEVELS[1]) do
    cfg[k] = v
  end
  cfg.map = { w = 8, h = 8, rows = {
    "........", "........", "........", "........",
    "........", "........", "........", "........" } }
  agitator_mapgen.LEVELS[fake] = cfg
  local saved_vm_last = vm_last
  local saved_gvm = minetest.get_voxel_manip
  local legacy_cid = minetest.get_content_id(
    "agitator_nodes:billboard_wall_zn_regierung")
  local origin = agitator_mapgen.level_origin(fake)
  local gy = agitator_mapgen.GROUND_Y
  local lx0, lz0 = origin.x + 4, origin.z + 4
  local seeded = false
  minetest.get_voxel_manip = function(p1, p2)
    local vm = saved_gvm(p1, p2)
    if not seeded then
      seeded = true
      local emin, emax = vm:get_emerged_area()
      local W = emax.x - emin.x + 1
      local H = emax.y - emin.y + 1
      local d = vm:get_data()
      local idx = (lz0 - emin.z) * H * W + (gy + 2 - emin.y) * W
        + (lx0 - emin.x) + 1
      d[idx] = legacy_cid
    end
    return vm
  end
  local built = agitator_mapgen.build_level(fake, function() end, nil)
  minetest.get_voxel_manip = saved_gvm
  agitator_mapgen.LEVELS[fake] = saved_level
  local rec = vm_all[#vm_all]
  local function name_at(x, y, z)
    local W = rec.emax.x - rec.emin.x + 1
    local H = rec.emax.y - rec.emin.y + 1
    local idx = (z - rec.emin.z) * H * W + (y - rec.emin.y) * W
      + (x - rec.emin.x) + 1
    if idx < 1 or idx > #rec.data then
      return nil
    end
    return cid_name[rec.data[idx]] or "air"
  end
  local legacy_now = name_at(lx0, gy + 2, lz0)
  local ground_now = name_at(lx0, gy, lz0)
  vm_last = saved_vm_last
  check("Review #95 P2: Rebuild raeumt Legacy-Nodes aus dem Bau-Volumen",
    built == true and legacy_now == "air" and ground_now ~= nil
      and ground_now ~= "air",
    string.format("built=%s legacy=%s boden=%s", tostring(built),
      tostring(legacy_now), tostring(ground_now)))
end

do
  -- Issue #84: Schlag auf einen Spieler-Polizisten macht den Schlager
  -- ebenfalls zum Polizisten (analog NPC-on_punch in police.lua).
  -- Block ans Suite-Ende: play_state_sound und Passanten-Starts
  -- konsumieren math.random (Skin-Wahl) — keine Folgen-Verschiebung
  -- fuer fruehere checks. Hermetisch: eigene players_list, Epilog
  -- stellt alles wieder her.
  local cap = TagAgitator.captured
  local saved_players_list = players_list
  players_list = {}
  local names_84 = {}
  local function mkplayer(name, x, z)
    local pl = make_player(name, { x = x, y = 1, z = z })
    players_by_name[name] = pl
    players_list[#players_list + 1] = pl
    names_84[#names_84 + 1] = name
    return pl
  end
  local function punch(victim, hitter)
    for _, f in ipairs(registered_on_punchplayer) do
      f(victim, hitter, 1.0, {}, { x = 0, y = 0, z = 1 }, 1)
    end
  end
  local function widerstand_count()
    local n = 0
    for _, s in ipairs(played_sounds) do
      if s.name == "wiederstand_staatsgewalt" then
        n = n + 1
      end
    end
    return n
  end

  -- Referenz-Dauer ohne Extra (fuer den +60-s-Vergleich).
  local ref = mkplayer("r84", 5090, 5090)
  cap.start(ref, 0, "cop")
  local ref_dur = cap.debug_state("r84").duration

  -- T1 (Kernregel): Spieler-Cop als Opfer, normaler Schlager.
  local v1 = mkplayer("v84a", 5100, 5100)
  local h1 = mkplayer("h84a", 5102, 5100)
  cap.start(v1, 0, "cop")
  local v1_until = cap.debug_state("v84a").until_ts
  local snd1 = widerstand_count()
  punch(v1, h1)
  local h1_st = cap.debug_state("h84a")
  check("Issue #84: Schlag auf Spieler-Cop macht Schlager zum Cop",
    h1_st ~= nil and h1_st.mode == "cop" and cap.is_cop("h84a"),
    tostring(h1_st and h1_st.mode))
  check("Issue #84: Dauer wie NPC-Regel (+60 s)",
    h1_st ~= nil and h1_st.duration == ref_dur + 60,
    string.format("dur=%s ref=%s", tostring(h1_st and h1_st.duration),
      tostring(ref_dur)))
  check("Issue #84: Opfer-Cop bleibt unveraendert",
    cap.is_cop("v84a")
      and cap.debug_state("v84a").until_ts == v1_until,
    tostring(cap.debug_state("v84a")
      and cap.debug_state("v84a").until_ts))
  check("Issue #84: Widerstands-Sound ertoent",
    widerstand_count() == snd1 + 1,
    string.format("%d -> %d", snd1, widerstand_count()))

  -- T2: Passanten-Opfer (Verhaftung) loest nichts aus.
  local v2 = mkplayer("v84b", 5110, 5100)
  local h2 = mkplayer("h84b", 5112, 5100)
  cap.start(v2, 0, "passant")
  local snd2 = widerstand_count()
  punch(v2, h2)
  check("Issue #84: Passanten-Opfer loest nichts aus",
    not cap.is_captured("h84b") and widerstand_count() == snd2,
    string.format("hitter_captured=%s snd=%d/%d",
      tostring(cap.is_captured("h84b")), snd2, widerstand_count()))

  -- T3: normales Opfer (nicht captured) loest nichts aus.
  local v3 = mkplayer("v84c", 5120, 5100)
  local h3 = mkplayer("h84c", 5122, 5100)
  local snd3 = widerstand_count()
  punch(v3, h3)
  check("Issue #84: Normalos-Opfer loest nichts aus",
    not cap.is_captured("h84c") and widerstand_count() == snd3,
    string.format("hitter_captured=%s snd=%d/%d",
      tostring(cap.is_captured("h84c")), snd3, widerstand_count()))

  -- T4: bereits gefangener Schlager (Passant) bleibt ausgeschlossen.
  local v4 = mkplayer("v84d", 5130, 5100)
  local h4 = mkplayer("h84d", 5132, 5100)
  cap.start(v4, 0, "cop")
  cap.start(h4, 0, "passant")
  local h4_until = cap.debug_state("h84d").until_ts
  local snd4 = widerstand_count()
  punch(v4, h4)
  local h4_st = cap.debug_state("h84d")
  check("Issue #84: Gefangener Schlager bleibt ausgeschlossen",
    h4_st ~= nil and h4_st.mode == "passant"
      and h4_st.until_ts == h4_until and widerstand_count() == snd4,
    string.format("mode=%s until=%s/%s snd=%d/%d",
      tostring(h4_st and h4_st.mode), tostring(h4_st and h4_st.until_ts),
      tostring(h4_until), snd4, widerstand_count()))

  -- T5: bereits Cop-Schlager wird nicht erneut gestartet (kein Refresh).
  local v5 = mkplayer("v84e", 5140, 5100)
  local h5 = mkplayer("h84e", 5142, 5100)
  cap.start(v5, 0, "cop")
  cap.start(h5, 0, "cop")
  local h5_until = cap.debug_state("h84e").until_ts
  local snd5 = widerstand_count()
  punch(v5, h5)
  check("Issue #84: Cop-Schlager ohne Refresh",
    cap.debug_state("h84e") ~= nil
      and cap.debug_state("h84e").until_ts == h5_until
      and widerstand_count() == snd5,
    string.format("until=%s/%s snd=%d/%d",
      tostring(cap.debug_state("h84e")
        and cap.debug_state("h84e").until_ts),
      tostring(h5_until), snd5, widerstand_count()))

  -- T6: Nicht-Spieler auf einer Seite loest nichts aus (White-box).
  local fake_np = { is_player = function() return false end,
    get_player_name = function() return "npc84" end,
    get_pos = function() return { x = 0, y = 0, z = 0 } end }
  local v6 = mkplayer("v84f", 5150, 5100)
  cap.start(v6, 0, "cop")
  local v6_until = cap.debug_state("v84f").until_ts
  local snd6 = widerstand_count()
  punch(v6, fake_np)
  punch(fake_np, v6)
  check("Issue #84: Nicht-Spieler ignoriert",
    not cap.is_captured("npc84")
      and cap.debug_state("v84f").until_ts == v6_until
      and widerstand_count() == snd6,
    string.format("npc_captured=%s snd=%d/%d",
      tostring(cap.is_captured("npc84")), snd6, widerstand_count()))

  -- T7 (Review PR #96 P3): weibliches Opfer hoert die _w-Variante
  -- des Widerstands-Sounds (wie self.female beim NPC-Pendant).
  local v7 = mkplayer("v84g", 5160, 5100)
  local h7 = mkplayer("h84g", 5162, 5100)
  v7:get_meta():set_string("agitator_gender", "f")
  cap.start(v7, 0, "cop")
  local snd7 = #played_sounds
  punch(v7, h7)
  local last_sound = played_sounds[#played_sounds]
  check("Issue #84 Review P3: Weibliches Opfer hoert _w-Sound",
    #played_sounds == snd7 + 1 and last_sound ~= nil
      and last_sound.name == "wiederstand_staatsgewalt_w"
      and cap.is_cop("h84g"),
    string.format("sound=%s neu=%d hitter_cop=%s",
      tostring(last_sound and last_sound.name),
      #played_sounds - snd7, tostring(cap.is_cop("h84g"))))

  -- Epilog: alle Testspieler freigeben und austragen.
  for _, name in ipairs(names_84) do
    local pl = players_by_name[name]
    if pl and cap.is_captured(name) then
      cap.release(pl)
    end
    players_by_name[name] = nil
  end
  players_list = saved_players_list
end
