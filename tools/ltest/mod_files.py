"""Gemeinsame Mod-Reihenfolge fuer Behavior-Tests und Coverage."""

MODS = (
    ("agitator_tag", (
        "mods/agitator_tag/src/config.lua",
        "mods/agitator_tag/src/detection.lua",
        "mods/agitator_tag/src/police_move.lua",
        "mods/agitator_tag/src/police_perception.lua",
        "mods/agitator_tag/src/police.lua",
        "mods/agitator_tag/src/graffiti.lua",
        "mods/agitator_tag/src/painter_path.lua",
        "mods/agitator_tag/src/painter.lua",
        "mods/agitator_tag/src/hud.lua",
        "mods/agitator_tag/src/sprint.lua",
        "mods/agitator_tag/src/cop_ai.lua",
        "mods/agitator_tag/src/captured.lua",
        "mods/agitator_tag/src/commands.lua",
    )),
    ("agitator_nodes", ("mods/agitator_nodes/init.lua",)),
    ("agitator_mapgen", ("mods/agitator_mapgen/init.lua",)),
    ("agitator_npcs", ("mods/agitator_npcs/init.lua",)),
    ("agitator_core", ("mods/agitator_core/init.lua",)),
)

INDIRECT_MOD_FILES = {
    "agitator_tag": ("mods/agitator_tag/init.lua",),
    "agitator_npcs": ("mods/agitator_npcs/wander.lua",),
    "agitator_core": (
        "mods/agitator_core/hud.lua",
        "mods/agitator_core/players.lua",
        "mods/agitator_core/menu.lua",
        "mods/agitator_core/minimap.lua",
    ),
}

MOD_FILES = tuple(
    path
    for mod, files in MODS
    for path in files + INDIRECT_MOD_FILES.get(mod, ())
)
