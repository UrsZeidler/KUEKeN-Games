-- luacheck: ignore
-- Aus dem bisherigen Behavior-Harness ausgelagerter Engine-/Testcode.
_G.__cov = {}
_G.__covlines = {}
_G.__covactive = {}
_G.__covfn = {}
local function __covrec(fn)
  if not fn then return false end
  local rec = _G.__covfn[fn]
  if rec ~= nil then return rec end
  local info = debug.getinfo(3, "SLf")
  if not (info and info.source and info.source:sub(1, 6) == "@mods/") then
    _G.__covfn[fn] = false
    return false
  end
  rec = { src = info.source:sub(2), ln = info.linedefined or -1 }
  _G.__covfn[fn] = rec
  -- Nenner der Zeilen-Coverage: activelines der aufgerufenen Funktion,
  -- einmal pro Funktion. Strukturelle Zeilen sind in activelines per
  -- Konstruktion nicht enthalten (Review PR #67 P1).
  local al = info.activelines
  if al then
    local a = _G.__covactive[rec.src]
    if not a then a = {}; _G.__covactive[rec.src] = a end
    for l in pairs(al) do a[l] = true end
  end
  return rec
end
local function __covhook(ev, line)
  -- "tail call" (Lua 5.4+): bei return foo(...) feuert kein "call"-
  -- Event — ohne diesen Zweig fehlen tail-aufgerufene Funktionen.
  if ev ~= "call" and ev ~= "tail call"
    and not (ev == "line" and line and line > 0) then
    return
  end
  local fn = debug.getinfo(2, "f").func
  local rec = __covrec(fn)
  if not rec then return end
  if ev == "line" then
    local t = _G.__covlines[rec.src]
    if not t then t = {}; _G.__covlines[rec.src] = t end
    t[line] = true
  else
    local t = _G.__cov[rec.src]
    if not t then t = {}; _G.__cov[rec.src] = t end
    t[rec.ln] = true
  end
end
local mask = (_G.__cov_mask or "cl")
debug.sethook(__covhook, mask)
