"""Gemeinsame Mod-Reihenfolge fuer Behavior-Tests und Coverage."""

MODS = (
    ("tag_agitator", (
        "mods/tag_agitator/src/config.lua",
        "mods/tag_agitator/src/detection.lua",
        "mods/tag_agitator/src/police_move.lua",
        "mods/tag_agitator/src/police_perception.lua",
        "mods/tag_agitator/src/police.lua",
        "mods/tag_agitator/src/graffiti.lua",
        "mods/tag_agitator/src/painter_path.lua",
        "mods/tag_agitator/src/painter.lua",
        "mods/tag_agitator/src/hud.lua",
        "mods/tag_agitator/src/sprint.lua",
        "mods/tag_agitator/src/cop_ai.lua",
        "mods/tag_agitator/src/captured.lua",
        "mods/tag_agitator/src/commands.lua",
    )),
    ("agitator_nodes", ("mods/agitator_nodes/init.lua",)),
    ("agitator_mapgen", ("mods/agitator_mapgen/init.lua",)),
    ("agitator_npcs", ("mods/agitator_npcs/init.lua",)),
    ("agitator_core", ("mods/agitator_core/init.lua",)),
)

INDIRECT_MOD_FILES = {
    "tag_agitator": ("mods/tag_agitator/init.lua",),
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
