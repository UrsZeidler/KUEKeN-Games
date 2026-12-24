#!/usr/bin/env python3
"""Funktions-Coverage fuer den Behavior-Test-Harness (Qualitaetsoffensive).

Startet tools/behavior_test.py im Coverage-Modus (KUEKEN_COVERAGE=1): Ein
Lua-Debug-Hook protokolliert waehrend des kompletten Testlaufs, welche
Funktionen aus mods/ tatsaechlich aufgerufen werden. Dieses Skript wertet
den Dump aus und listet pro Datei, welche Funktionen NIE aufgerufen
wurden — das sind die ungesicherten Stellen fuer Refactorings.

Wichtig: "aufgerufen" bedeutet nicht "Verhalten verifiziert" — eine
Funktion kann einmal im Happy Path laufen und trotzdem ungesicherte
Zweige haben. Die Liste ist deshalb ein Gap-Indikator, kein Beweis.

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
    'mods/tag_agitator/src/police.lua',
    'mods/tag_agitator/src/graffiti.lua',
    'mods/tag_agitator/src/painter.lua',
    'mods/tag_agitator/src/hud.lua',
    'mods/tag_agitator/src/sprint.lua',
    'mods/tag_agitator/src/captured.lua',
    'mods/tag_agitator/src/commands.lua',
    'mods/tag_agitator/init.lua',
    'mods/agitator_nodes/init.lua',
    'mods/agitator_mapgen/init.lua',
    'mods/agitator_npcs/init.lua',
    'mods/agitator_core/init.lua',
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


def main():
    fd, out_path = tempfile.mkstemp(suffix='.txt', prefix='kueken_cov_')
    os.close(fd)
    env = dict(os.environ, KUEKEN_COVERAGE='1', KUEKEN_COVERAGE_OUT=out_path)
    r = subprocess.run([sys.executable, os.path.join(HERE, 'behavior_test.py')],
                       cwd=GAME_ROOT, env=env, capture_output=True, text=True)
    for line in r.stdout.splitlines():
        if 'bestanden' in line or line.startswith('FAIL'):
            print(line)
    if r.returncode != 0:
        print('WARNUNG: Behavior-Tests nicht gruen — Coverage-Lauf '
              'mit Fehlern, Ergebnis mit Vorsicht lesen.', file=sys.stderr)

    called = {}
    try:
        for line in io.open(out_path, encoding='utf-8'):
            parts = line.strip().split(' ', 1)
            if len(parts) != 2:
                continue
            src, lns = parts
            called[src] = set(int(x) for x in lns.split(',') if x)
    finally:
        os.unlink(out_path)

    total_f = total_c = 0
    print('\n== Funktions-Coverage (aufgerufen waehrend des Testlaufs) ==\n')
    for rel in MOD_FILES:
        path = os.path.join(GAME_ROOT, rel)
        funcs = extract_functions(path)
        if not funcs:
            print(f'{rel}: (keine Funktionen gefunden)')
            continue
        cov = called.get(rel, set())
        uncovered = [(ln, lab) for ln, lab in funcs if ln not in cov]
        total_f += len(funcs)
        total_c += len(funcs) - len(uncovered)
        pct = 100 * (len(funcs) - len(uncovered)) / max(1, len(funcs))
        print(f'{rel}: {len(funcs) - len(uncovered)}/{len(funcs)} ({pct:.0f}%)')
        for ln, lab in uncovered:
            print(f'    Z{ln}: {lab}')
    print(f'\n== Gesamt: {total_c}/{total_f} '
          f'({100 * total_c / max(1, total_f):.0f}%) ==')
    return 0


if __name__ == '__main__':
    sys.exit(main())
