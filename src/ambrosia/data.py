##==========================DATA=======================
##==========================================================
"""Data management for the ambrosia system"""

##===================RUNNING=====================
##===============================================
from pathlib import Path
import json
from .resources import data_path, graphics_path, audio_path

##====================DEFINE=====================
##===============================================

def load_json(filename):
    with data_path(filename).open("r", encoding="utf-8") as file:
        return json.load(file)


def resolve_resource_path(path):
    path = Path(path)

    if path.parts[0] == "graphics":
        return graphics_path(*path.parts[1:])

    if path.parts[0] == "audio":
        return audio_path(*path.parts[1:])

    return path


def resolve_resource_path(path):
    path = Path(path)

    if not path.parts:
        return path

    if path.parts[0] == "graphics":
        return graphics_path(*path.parts[1:])

    if path.parts[0] == "audio":
        return audio_path(*path.parts[1:])

    return path


monster_data = load_json("Enemies.json")
magic_data = load_json("Spells.json")
weapon_data = load_json("Weapons.json")

##===================MAIN LOOP===================
##===============================================
