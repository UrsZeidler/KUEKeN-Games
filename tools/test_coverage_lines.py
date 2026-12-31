"""Probe-Tests fuer die Zeilen-Coverage-Metrik (Review PR #67 P1).

Der Zeilen-Nenner in tools/coverage.py kommt aus Luas activelines
(debug.getinfo "L"), die der Debug-Hook aus tools/ltest/coverage_hook.lua am
Call-Event jeder aufgerufenen Funktion einsammelt. Diese Tests pinnen
deren Semantik an einer Sonde fest:

- Strukturelle Zeilen (else, end, schliessende Klammern, allein
  stehendes then/repeat, Fortsetzungszeilen von Ausdruecken,
  Funktions-Definitionskoepfe) duerfen NICHT im Nenner stehen — sie
  feuern nie eigene Line-Events und waeren sonst dauerhafte
  False-Positive ("nie ausgefuehrt").
- Nie ausgefuehrte Zweig-Rümpfe (echte Luecken) muessen IM Nenner
  stehen und als fehlend gemeldet werden.
- Mehrzeilige Konstrukte (Bedingungen, Call-Argumente, Tabellen) muessen
  korrekt attributed werden.

Der Hook hier spiegelt den Hook in tools/ltest/coverage_hook.lua (gleicher
Event-Filter, gleiche activelines-Merge-Logik); bei Aenderungen dort
diesen Test mit anpassen.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

try:
    import lupa
except ImportError:
    lupa = None

PROBE = '''local x = 1
if x then
  print(x)
else
  print(0)
end
local y = 2
for i = 1, 2 do
  print(i)
end
repeat
  x = x + 1
until x > 5
local t = {
  a = 1,
  b = 2,
}
local s = string.format(
  "%d-%d",
  x, y)
local function f(a)
  return a + 1
end
local g = function(a)
  return a + 2
end
print(f(1), g(1))
if x > 100 then
  print("no")
elseif x > 1 then
  print("elseif")
else
  print("no2")
end
while x < 3 do
  x = x + 1
end
local z = x +
  y
print(z)
if x > 1
  and y > 1
  then
  print("multiline if")
end
print(string.format(
  "chain %d",
  x):upper())
local w = { x = 1,
  y = 2 }
print(w.x, w.y)
'''

HOOK = '''
_G.__covlines = {}
_G.__covactive = {}
_G.__covseen = {}
local function __covhook(ev, line)
  if ev == "call" or ev == "tail call" then
    local info = debug.getinfo(2, "SLf")
    if not (info and info.source and info.source:sub(1, 6) == "@mods/") then
      return
    end
    local src = info.source:sub(2)
    local fn = info.func
    if fn and not _G.__covseen[fn] then
      _G.__covseen[fn] = true
      local al = info.activelines
      if al then
        local a = _G.__covactive[src]
        if not a then a = {}; _G.__covactive[src] = a end
        for l in pairs(al) do a[l] = true end
      end
    end
  elseif ev == "line" and line and line > 0 then
    local info = debug.getinfo(2, "S")
    if not (info and info.source and info.source:sub(1, 6) == "@mods/") then
      return
    end
    local src = info.source:sub(2)
    local t = _G.__covlines[src]
    if not t then t = {}; _G.__covlines[src] = t end
    t[line] = true
  end
end
debug.sethook(__covhook, "cl")
'''


def run_probe(source):
    """Führt die Sonde mit Hook aus, gibt (denominator, fired) zurueck."""
    lua = lupa.LuaRuntime(unpack_returned_tuples=True)
    lua.execute(HOOK)
    fn = lua.eval('function(src) return load(src, "@mods/probe.lua") end')
    fn(source)()
    lua.execute('debug.sethook()')
    denom = set(int(k)
                for k in lua.globals().__covactive['mods/probe.lua'].keys())
    fired = set(int(k)
                for k in lua.globals().__covlines['mods/probe.lua'].keys())
    return denom, fired


@unittest.skipIf(lupa is None, "lupa nicht installiert")
class CoverageLineMetricTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.denom, cls.fired = run_probe(PROBE)
        cls.lines = PROBE.split('\n')

    def line_no(self, snippet):
        for i, ln in enumerate(self.lines, 1):
            if ln.strip() == snippet:
                return i
        self.fail(f"Snippet nicht in Sonde gefunden: {snippet!r}")

    def test_structural_lines_not_in_denominator(self):
        structural = ["else", "end", "}", "then", "repeat", "y"]
        for snippet in structural:
            ln = self.line_no(snippet)
            self.assertNotIn(ln, self.denom,
                             f"strukturelle Zeile {ln} ({snippet!r}) "
                             f"steht im Nenner")

    def test_definition_headers_not_in_denominator(self):
        for snippet in ["local function f(a)", "local g = function(a)"]:
            ln = self.line_no(snippet)
            self.assertNotIn(ln, self.denom,
                             f"Definitionskopf {ln} steht im Nenner")

    def test_real_gaps_in_denominator_and_missing(self):
        # Nie ausgefuehrte Zweig-Rümpfe: echte Luecken, muessen gemeldet
        # werden (im Nenner, nicht gefeuert).
        for snippet in ['print(0)', 'print("no")', 'print("no2")']:
            ln = self.line_no(snippet)
            self.assertIn(ln, self.denom,
                          f"echte Luecke {ln} ({snippet!r}) fehlt im Nenner")
            self.assertNotIn(ln, self.fired)
        # While-Rumpf (nie betreten, x ist bereits 6): Zeile direkt auf
        # den While-Kopf folgend — gleiche Textzeile wie der Repeat-Rumpf,
        # deshalb ueber die Position bestimmt.
        while_body = self.line_no("while x < 3 do") + 1
        self.assertIn(while_body, self.denom)
        self.assertNotIn(while_body, self.fired)

    def test_fired_lines_subset_of_denominator(self):
        extra = self.fired - self.denom
        self.assertEqual(extra, set(),
                         f"gefeuerte Zeilen ausserhalb des Nenners: {extra}")

    def test_multiline_constructs_attributed(self):
        # Bedingungs-Fortsetzung feuert und ist im Nenner ...
        cond = self.line_no("and y > 1")
        self.assertIn(cond, self.denom)
        self.assertIn(cond, self.fired)
        # ... das allein stehende "then" dagegen nicht.
        then_ln = self.line_no("then")
        self.assertNotIn(then_ln, self.denom)
        # Call-Argumentzeilen und Tabellen-Eintraege sind aktiv ...
        for snippet in ['"%d-%d",', "x, y)", "a = 1,", "y = 2 }"]:
            ln = self.line_no(snippet)
            self.assertIn(ln, self.denom, f"{snippet!r} nicht im Nenner")
        # ... der schliessende Klammer-Fortsetzer "y" eines binären
        # Ausdrucks (local z = x + / y) dagegen nicht.
        cont = self.line_no("y")
        self.assertNotIn(cont, self.denom)

    def test_function_bodies_of_called_functions_in_denominator(self):
        # Rümpfe aufgerufener Funktionen muessen im Nenner stehen
        # (Laufzeit-Activelines, Lua 5.5 hat kein debug.getproto).
        for snippet in ["return a + 1", "return a + 2"]:
            ln = self.line_no(snippet)
            self.assertIn(ln, self.denom,
                          f"Funktionsrumpf {ln} ({snippet!r}) fehlt im Nenner")
            self.assertIn(ln, self.fired)


if __name__ == "__main__":
    unittest.main()
