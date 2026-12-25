#!/usr/bin/env python3
"""Coverage-Messung fuer den Behavior-Test-Harness (Qualitaetsoffensive).

Startet tools/behavior_test.py im Coverage-Modus (KUEKEN_COVERAGE=1): Ein
Lua-Debug-Hook protokolliert waehrend des kompletten Testlaufs,

1. welche Funktionen aus mods/ aufgerufen werden (Call-Events) und
2. welche Zeilen aus mods/ ausgefuehrt werden (Line-Events).

Dieses Skript wertet die Dumps aus und listet pro Datei die nie
aufgerufenen Funktionen bzw. nie ausgefuehrten Zeilen — das sind die
ungesicherten Stellen fuer Refactorings.

Wichtig: "aufgerufen/ausgefuehrt" bedeutet nicht "Verhalten verifiziert" —
Code kann einmal im Happy Path laufen und trotzdem ungesicherte Zweige
haben. Die Listen sind Gap-Indikatoren, kein Beweis.

Zeilen-Nenner (Review PR #67 P1): Der Nenner kommt nicht aus dem
Quelltext, sondern aus Luas eigenem activelines (debug.getinfo "L"),
 den der Hook am Call-Event jeder aufgerufenen Funktion einsammelt
(Lua 5.5 hat kein debug.getproto, deshalb Laufzeit statt statisch).
Strukturelle Zeilen (else, end, schliessende Klammern, allein stehendes
then/repeat, Fortsetzungszeilen von Ausdruecken) sind in activelines per
Konstruktion nicht enthalten und tauchen damit nicht als falsche
"nie ausgefuehrt"-Treffer auf. Einschraenkung: Nie aufgerufene
Funktionen liefern keine activelines — ihre Zeilen fehlen im Nenner,
sind aber im Funktions-Report als nie aufgerufen sichtbar. Die
Text-Heuristik executable_lines() bleibt als Fallback, falls der
Active-Dump fehlt.

Ausfuehren (Repo-Root):  python3 tools/coverage.py
Benötigt:   pip install lupa (wie tools/behavior_test.py)
"""
import io
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.dirname(HERE)

# Wie behavior_test.py geladene Dateien, plus indirekt geladene
# (minimap.lua via dofile in agitator_core/init.lua) und der Mod-
# Einstiegspunkt (tag_agitator/init.lua).
MOD_FILES = [
    'mods/tag_agitator/src/config.lua',
    'mods/tag_agitator/src/detection.lua',
    'mods/tag_agitator/src/police_move.lua',
    'mods/tag_agitator/src/police_perception.lua',
    'mods/tag_agitator/src/police.lua',
    'mods/tag_agitator/src/graffiti.lua',
    'mods/tag_agitator/src/painter_path.lua',
    'mods/tag_agitator/src/painter.lua',
    'mods/tag_agitator/src/hud.lua',
    'mods/tag_agitator/src/sprint.lua',
    'mods/tag_agitator/src/cop_ai.lua',
    'mods/tag_agitator/src/captured.lua',
    'mods/tag_agitator/src/commands.lua',
    'mods/tag_agitator/init.lua',
    'mods/agitator_nodes/init.lua',
    'mods/agitator_mapgen/init.lua',
    'mods/agitator_npcs/init.lua',
    'mods/agitator_npcs/wander.lua',
    'mods/agitator_core/init.lua',
    'mods/agitator_core/hud.lua',
    'mods/agitator_core/players.lua',
    'mods/agitator_core/menu.lua',
    'mods/agitator_core/minimap.lua',
]


def extract_functions(path):
    """Liste (zeile, label) aller Funktionsdefinitionen in der Datei."""
    out = []
    try:
        lines = io.open(path, encoding='utf-8').read().split('\n')
    except FileNotFoundError:
        return out
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        m = re.match(r'local function (\w+)', s)
        if m:
            out.append((i, 'local ' + m.group(1)))
            continue
        m = re.match(r'function ([\w\.]+)', s)
        if m:
            out.append((i, m.group(1)))
            continue
        for m in re.finditer(r'function\s*\(', s):
            pre = s[:m.start()].rstrip()
            if pre.endswith('local') or re.search(r'function\s+[\w\.]+\s*$', pre):
                continue
            ctx = pre[-40:] if pre else '(Anfang)'
            out.append((i, 'anon: ...' + ctx))
            break
    return out


DEF_RE = re.compile(r'^(local\s+)?function\b')
ANON_RE = re.compile(r'(=\s*function\s*\(|\(function\s*\(|,\s*function\s*\()')


def executable_lines(path):
    """Approximation: Zeilennummern mit Code (ohne Leerzeilen/Kommentare).

    Blockkommentare (--[[ ... ]]) werden uebersprungen; mehrzeilige
    Statements zaehlen je Zeile (bewusst einfache Approximation).
    Funktions-Definitionszeilen werden ausgeschlossen: Lua feuert fuer sie
    keine zuverlaessigen Line-Events, sie waeren sonst dauerhafte
    False-Positive in der Missing-Liste.
    """
    out = {}
    try:
        lines = io.open(path, encoding='utf-8').read().split('\n')
    except FileNotFoundError:
        return out
    in_block = False
    for i, ln in enumerate(lines, 1):
        s = ln.strip()
        if in_block:
            if ']]' in s:
                in_block = False
                s = s.split(']]', 1)[1].strip()
                if not s:
                    continue
            else:
                continue
        if s.startswith('--'):
            if '[[' in s and ']]' not in s.split('[[', 1)[1]:
                in_block = True
            continue
        if not s:
            continue
        if DEF_RE.match(s) or ANON_RE.search(s):
            continue
        out[i] = s
    return out


def read_dump(path):
    """Dump-Format: 'pfad zeile,zeile,...' -> {pfad: set(int)}."""
    res = {}
    if not os.path.exists(path):
        return res
    for line in io.open(path, encoding='utf-8'):
        parts = line.strip().split(' ', 1)
        if len(parts) != 2:
            continue
        src, lns = parts
        res[src] = set(int(x) for x in lns.split(',') if x)
    return res


def main():
    fd1, calls_path = tempfile.mkstemp(suffix='.txt', prefix='kueken_calls_')
    os.close(fd1)
    fd2, lines_path = tempfile.mkstemp(suffix='.txt', prefix='kueken_lines_')
    os.close(fd2)
    fd3, active_path = tempfile.mkstemp(suffix='.txt', prefix='kueken_active_')
    os.close(fd3)
    env = dict(os.environ, KUEKEN_COVERAGE='1',
               KUEKEN_COVERAGE_OUT=calls_path,
               KUEKEN_COVERAGE_LINES_OUT=lines_path,
               KUEKEN_COVERAGE_ACTIVE_OUT=active_path)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'behavior_test.py')],
                       cwd=GAME_ROOT, env=env, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if 'bestanden' in line or line.startswith('FAIL'):
            print(line)
    if r.returncode != 0:
        print('WARNUNG: Behavior-Tests nicht gruen — Coverage-Lauf '
              'mit Fehlern, Ergebnis mit Vorsicht lesen.', file=sys.stderr)

    try:
        called = read_dump(calls_path)
        executed = read_dump(lines_path)
        active = read_dump(active_path)
    finally:
        os.unlink(calls_path)
        os.unlink(lines_path)
        os.unlink(active_path)

    total_f = total_c = 0
    print('\n== Funktions-Coverage (aufgerufen waehrend des Testlaufs) ==\n')
    for rel in MOD_FILES:
        path = os.path.join(GAME_ROOT, rel)
        funcs = extract_functions(path)
        if not funcs:
            continue
        cov = called.get(rel, set())
        uncovered = [(ln, lab) for ln, lab in funcs if ln not in cov]
        total_f += len(funcs)
        total_c += len(funcs) - len(uncovered)
        pct = 100 * (len(funcs) - len(uncovered)) / max(1, len(funcs))
        print(f'{rel}: {len(funcs) - len(uncovered)}/{len(funcs)} ({pct:.0f}%)')
        for ln, lab in uncovered:
            print(f'    Z{ln}: {lab}')
    print(f'\n== Funktionen gesamt: {total_c}/{total_f} '
          f'({100 * total_c / max(1, total_f):.0f}%) ==')

    total_l = total_e = 0
    print('\n== Zeilen-Coverage (Nenner = Lua activelines der '
          'aufgerufenen Funktionen) ==\n')
    fallback_used = False
    for rel in MOD_FILES:
        path = os.path.join(GAME_ROOT, rel)
        denom = active.get(rel, set())
        if denom:
            code = {ln: '' for ln in denom}
        else:
            # Fallback, wenn die Datei im Lauf nie aufgerufen wurde:
            # Text-Heuristik (mit bekannten False-Positive bei
            # strukturellen Zeilen).
            code = executable_lines(path)
            fallback_used = True
        if not code:
            continue
        ex = executed.get(rel, set())
        lines_txt = io.open(path, encoding='utf-8').read().split('\n')
        missing = []
        for ln in sorted(code):
            if ln not in ex:
                text = lines_txt[ln - 1].strip() if ln <= len(lines_txt) else ''
                missing.append((ln, text))
        extra = sorted(ex - set(code))
        total_l += len(code)
        total_e += len(code) - len(missing)
        pct = 100 * (len(code) - len(missing)) / max(1, len(code))
        print(f'{rel}: {len(code) - len(missing)}/{len(code)} ({pct:.0f}%)'
              f'  -- {len(missing)} nie ausgefuehrt'
              + (f'  (Fallback-Nenner!)' if not denom else '')
              + (f'  [{len(extra)} gefeuert ausserhalb Nenner]' if extra else ''))
        for ln, text in missing:
            print(f'    Z{ln}: {text[:100]}')
    if fallback_used:
        print('Hinweis: Fallback-Nenner (Text-Heuristik) fuer Dateien ohne '
              'Call-Events — dort koennen strukturelle Zeilen als falsche '
              'Missing-Eintraege erscheinen.')
    print(f'\n== Zeilen gesamt: {total_e}/{total_l} '
          f'({100 * total_e / max(1, total_l):.0f}%) ==')
    return 0


if __name__ == '__main__':
    sys.exit(main())
