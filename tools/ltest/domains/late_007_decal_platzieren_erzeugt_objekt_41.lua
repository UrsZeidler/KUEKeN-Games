-- luacheck: ignore
-- Testdomäne: Direkte Locals liegen in der Loader-Umgebung late.
do
  -- Issue #41: Decals mit static_save=false gehen bei Block-Unload
  -- verloren, der Storage bleibt. Fix: respawn_all nur in geladenen
  -- Bloecken (get_node_or_nil-Guard) + periodischer Abgleich per
  -- Globalstep. Ausserdem: get_staticdata entfernt (tot bei
  -- static_save=false), on_activate-Staticdata-Pfad bleibt aktiv.
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  players_list = {}
  agitator.level.running = false
  agitator.current_level = nil
  TagAgitator.graffiti.clear_all()

  local decal_name = "tag_agitator:graffiti_decal"
  local function count_decals()
    local n = 0
    for _, o in ipairs(objects_list) do
      local e = o:get_luaentity()
      if e and e.name == decal_name and not o.removed then
        n = n + 1
      end
    end
    return n
  end

  -- Referenz: Symbol setzen erzeugt Storage-Eintrag + Decal-Objekt.
  local wall = {x=16, y=1, z=12}
  local dir = {x=0, y=0, z=1}
  TagAgitator.graffiti.place_graffiti(wall, dir, nil)
  local key = minetest.pos_to_string(wall)
  check("Decal: Platzieren erzeugt Objekt (#41)",
    TagAgitator.graffiti.storage[key] ~= nil
    and TagAgitator.graffiti.objects[key] ~= nil)

  -- Verlust simulieren (Block-Unload): Objekt-Ref weg, Storage bleibt.
  TagAgitator.graffiti.objects[key] = nil
  TagAgitator.graffiti.respawn_all()
  local respawned = TagAgitator.graffiti.objects[key]
  check("Decal: respawn_all spawnt fehlendes Decal nach (#41)",
    respawned ~= nil and respawned:get_pos() ~= nil
    and math.abs(respawned:get_pos().z - 12.51) < 0.001,
    tostring(respawned and respawned:get_pos() and respawned:get_pos().z))

  -- Kein Doppel-Spawn bei vorhandenem Objekt.
  local before = count_decals()
  TagAgitator.graffiti.respawn_all()
  check("Decal: respawn_all dupliziert nicht (#41)",
    count_decals() == before, tostring(before) .. "/" .. tostring(count_decals()))

  -- Guard: ungeladener Block (get_node_or_nil -> nil) wird nicht
  -- bespawnt; der Eintrag bleibt fuer den naechsten Abgleich offen.
  local orig_get_node_or_nil = minetest.get_node_or_nil
  minetest.get_node_or_nil = function(p) return nil end
  TagAgitator.graffiti.objects[key] = nil
  TagAgitator.graffiti.respawn_all()
  check("Decal: ungeladener Block wird nicht bespawnt (#41)",
    TagAgitator.graffiti.objects[key] == nil)
  minetest.get_node_or_nil = orig_get_node_or_nil

  -- Periodischer Abgleich: Globalsteps mit insgesamt >= 2 s holen das
  -- Decal nach (Schleife, weil der Accumulator Vorgaenger-Zustand hat).
  -- Objekt explizit auf nil setzen: nach dem Guard-Check kann es auf
  -- Alt-Code schon wieder existieren (dort schlaegt der Guard fehl).
  TagAgitator.graffiti.objects[key] = nil
  local tries = 0
  while TagAgitator.graffiti.objects[key] == nil and tries < 30 do
    for _, gs in ipairs(registered_globalsteps) do gs(0.1) end
    tries = tries + 1
  end
  check("Decal: periodischer Abgleich holt Decal nach (#41)",
    TagAgitator.graffiti.objects[key] ~= nil, tostring(tries) .. " Schritte")

  -- on_activate-Staticdata-Pfad (Spawn-Textur) ist aktiv.
  local custom = TagAgitator.graffiti.spawn_decal(
    {x=20, y=1, z=20}, {x=0, y=0, z=1}, "custom_symbol.png")
  check("Decal: Spawn-Textur via on_activate (#41)",
    custom ~= nil and custom.props ~= nil
    and custom.props.textures ~= nil
    and custom.props.textures[1] == "custom_symbol.png",
    tostring(custom and custom.props and custom.props.textures
      and custom.props.textures[1]))

  -- get_staticdata ist bei static_save=false tot und entfernt.
  check("Decal: get_staticdata entfernt (#41)",
    registered_entities[decal_name].get_staticdata == nil)

  -- Aufraeumen / Zustand restaurieren.
  TagAgitator.graffiti.clear_all()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end

do
  -- Issue #28 (Review PR #62): Lobby-Optik - zusammenhaengender
  -- Teppich (Grundgewebe innen, Goldband als Aussenring, Ornament nur
  -- in der Mitte) und 8 Laternen im Ring. Eigener Block am Chunk-Ende,
  -- weil Chunk 1 am Limit der lokalen Variablen ist. Baut die Lobby
  -- frisch, damit node_at auf diesem VM-Stand liest.
  local saved_running = agitator.level.running
  agitator.level.running = false
  agitator_mapgen.build_lobby()
  local lob28 = agitator_mapgen.lobby_spawn()
  local cx28 = math.floor(lob28.x + 0.5)
  local cz28 = math.floor(lob28.z + 0.5)

  -- Grundgewebe innen (Abstand <= 4), Goldband am Aussenring
  -- (Abstand 5), Kopfstein davor (Abstand 6).
  check("Lobby: Teppichfeld um den Spawn (#28)",
    cid_name[node_at(cx28 - 4, 0, cz28 - 4)] == "agitator_nodes:carpet"
    and cid_name[node_at(cx28 + 4, 0, cz28 + 4)] == "agitator_nodes:carpet"
    and cid_name[node_at(cx28 - 5, 0, cz28)] == "agitator_nodes:carpet_trim"
    and cid_name[node_at(cx28 - 6, 0, cz28)] == "agitator_nodes:cobble",
    tostring(cid_name[node_at(cx28 - 4, 0, cz28 - 4)]) .. "/"
      .. tostring(cid_name[node_at(cx28 - 5, 0, cz28)]) .. "/"
      .. tostring(cid_name[node_at(cx28 - 6, 0, cz28)]))

  -- Ornament nur in der Mitte, direkt daneben Grundgewebe.
  check("Lobby: Ornament nur in der Mitte (#28)",
    cid_name[node_at(cx28, 0, cz28)] == "agitator_nodes:carpet_ornament"
    and cid_name[node_at(cx28 - 1, 0, cz28)] == "agitator_nodes:carpet",
    tostring(cid_name[node_at(cx28, 0, cz28)]) .. "/"
      .. tostring(cid_name[node_at(cx28 - 1, 0, cz28)]))

  -- Goldband schliesst den Ring rundum (Abstand 5, alle Richtungen).
  local trim_ok = true
  for _, ox in ipairs({-5, 0, 5}) do
    for _, oz in ipairs({-5, 0, 5}) do
      if (ox ~= 0 or oz ~= 0)
          and cid_name[node_at(cx28 + ox, 0, cz28 + oz)]
            ~= "agitator_nodes:carpet_trim" then
        trim_ok = false
      end
    end
  end
  check("Lobby: Goldband als Aussenring (#28)", trim_ok)

  -- 8 Laternen im Ring um die Mitte (Offset +/-8 und 0, Mitte frei).
  local lamp_ok = true
  for _, ox in ipairs({-8, 0, 8}) do
    for _, oz in ipairs({-8, 0, 8}) do
      if not (ox == 0 and oz == 0)
          and cid_name[node_at(cx28 + ox, 4, cz28 + oz)]
            ~= "agitator_nodes:lantern_on" then
        lamp_ok = false
      end
    end
  end
  check("Lobby: 8 Laternen im Ring (#28)", lamp_ok)
  check("Lobby: Laternenmast unter der Laterne (#28)",
    cid_name[node_at(cx28 - 8, 2, cz28 - 8)] == "agitator_nodes:lantern_post",
    tostring(cid_name[node_at(cx28 - 8, 2, cz28 - 8)]))
  check("Lobby: Spawnmitte bleibt frei (#28)",
    cid_name[node_at(cx28, 1, cz28)] == "air"
    and cid_name[node_at(cx28, 4, cz28)] == "air",
    tostring(cid_name[node_at(cx28, 1, cz28)]) .. "/"
      .. tostring(cid_name[node_at(cx28, 4, cz28)]))

  agitator.level.running = saved_running
end

do
  -- Issue #15: Schlag auf einen Passanten -> Ruf "Ich ruf die
  -- Polizei!" (Sound sobald die .ogg geliefert ist) + Polizei-Alarm
  -- wie beim Maler. Tarn-Spieler sind Spieler-Objekte und loesen den
  -- Entity-Hook nicht aus. Guard: auf Alt-Code fehlt on_punch, die
  -- Punch-Checks laufen dann nicht (kein Crash in der Gegenprobe).
  local saved_players = players_list
  local saved_running = agitator.level.running
  local saved_level = agitator.current_level
  local saved_objects_n = #objects_list
  agitator.level.running = false
  agitator.current_level = nil

  local puncher = make_player("puncher15", {x=2500, y=1, z=8})
  players_list = {puncher}
  players_by_name["puncher15"] = puncher

  local cop_o = minetest.add_entity({x=2500, y=1, z=0}, "tag_agitator:police")
  local cop = cop_o and cop_o:get_luaentity()
  local pas_o = minetest.add_entity({x=2500, y=1, z=4}, "agitator_npcs:passant")
  local pas = pas_o and pas_o:get_luaentity()
  local passant_def = registered_entities["agitator_npcs:passant"]
  local state_before = cop and cop.state or nil
  local has_punch = passant_def.on_punch ~= nil
  check("Passant: on_punch-Hook vorhanden (#15)", has_punch)

  if has_punch and cop and pas then
    -- Nicht-Spieler als Schlager: kein Alarm (ObjectRef der anderen
    -- Passantin, is_player() = false).
    local other_o = minetest.add_entity({x=2500, y=1, z=6},
      "agitator_npcs:passant")
    passant_def.on_punch(pas, other_o)
    check("Passant: Schlag durch Nicht-Spieler ohne Alarm (#15)",
      cop.state == state_before, tostring(cop.state))

    -- Spieler-Schlag: Patrouille geht in CHASE. Der Ruf-Sound bleibt
    -- ohne gelieferte .ogg stumm (kein Absturz); die Alarm-Sounds der
    -- Polizei duerfen weiterhin spielen.
    local sounds_before = #played_sounds
    passant_def.on_punch(pas, puncher)
    check("Passant: Schlag alarmiert die Polizei (#15)",
      cop.state == "CHASE", tostring(cop.state))
    local call_sound = nil
    for i = sounds_before + 1, #played_sounds do
      if played_sounds[i].name:find("ich_ruf_die_polizei", 1, true) then
        call_sound = played_sounds[i].name
      end
    end
    check("Passant: Ruf-Sound ohne .ogg stumm, crash-frei (#15)",
      call_sound == nil, tostring(call_sound))
    other_o:remove()

    -- Gefangener Schlager (Review PR #63, P1): wie der Polizei-Hook
    -- ausgeschlossen - kein Alarm, kein Ruf-Sound. Frische Patrouille,
    -- weil cop oben bereits in CHASE ist.
    local cop2_o = minetest.add_entity({x=2500, y=1, z=0},
      "tag_agitator:police")
    local cop2 = cop2_o and cop2_o:get_luaentity()
    local state2_before = cop2 and cop2.state or nil
    TagAgitator.captured.start(puncher, 60)
    local sounds_before2 = #played_sounds
    passant_def.on_punch(pas, puncher)
    local call_sound2 = nil
    for i = sounds_before2 + 1, #played_sounds do
      if played_sounds[i].name:find("ich_ruf_die_polizei", 1, true) then
        call_sound2 = played_sounds[i].name
      end
    end
    check("Passant: Gefangener Schlager ohne Alarm (#15, Review P1)",
      cop2 ~= nil and cop2.state == state2_before and call_sound2 == nil,
      tostring(cop2 and cop2.state) .. "/" .. tostring(call_sound2))
    TagAgitator.captured.release(puncher, "time")
    cop2_o:remove()
  end

  -- Tarn-Spieler: Gefangene tragen Passanten-Props als Spieler-Objekt,
  -- es gibt keine Passanten-Entity fuer sie, die geschlagen werden
  -- koennte - der Alarm-Hook kann bei ihnen nicht greifen.
  local tarn = make_player("tarn15", {x=2600, y=1, z=8})
  players_list = {puncher, tarn}
  players_by_name["tarn15"] = tarn
  TagAgitator.captured.start(tarn, 60)
  local near_passant = 0
  for _, o in ipairs(objects_list) do
    local e = o:get_luaentity()
    if e and e.name == "agitator_npcs:passant" and not o.removed then
      local p = o:get_pos()
      if p and vector.distance(p, tarn:get_pos()) < 2 then
        near_passant = near_passant + 1
      end
    end
  end
  check("Passant: Tarn-Spieler loest keinen Alarm aus (#15)",
    TagAgitator.captured.is_captured("tarn15")
    and tarn:is_player() and near_passant == 0, tostring(near_passant))
  TagAgitator.captured.release(tarn, "time")

  -- Aufraeumen / Zustand restaurieren.
  cop_o:remove()
  pas_o:remove()
  for i = #objects_list, saved_objects_n + 1, -1 do
    objects_list[i] = nil
  end
  players_list = saved_players
  players_by_name["puncher15"] = nil
  players_by_name["tarn15"] = nil
  agitator.level.running = saved_running
  agitator.current_level = saved_level
end
