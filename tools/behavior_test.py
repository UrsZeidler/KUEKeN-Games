#!/usr/bin/env python3
"""Lupa-Einstieg für die geteilten KUEKeN-Behavior-Tests.

Engine-Stub, produktive Mods und fachliche Testdomänen lädt
`tools/ltest/loader.py` in der durch `manifest.py` festgelegten Reihenfolge.

Ausführen (Repo-Root):  python3 tools/behavior_test.py
Abhängigkeiten:         pip install -r tools/requirements-test.txt
"""

import os
import sys

import lupa

HERE = os.path.dirname(os.path.abspath(__file__))
GAME_ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)

from ltest.loader import run


def main():
    lua = lupa.LuaRuntime(unpack_returned_tuples=True)
    run(lua, GAME_ROOT, coverage=bool(os.environ.get("KUEKEN_COVERAGE")))


if __name__ == "__main__":
    main()
