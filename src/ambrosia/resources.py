##==========================RESOURCES=======================
##==========================================================

"""This program is used to manage the resources of the Ambrosia system."""


##===================RUNNING=====================
##================================================

from pathlib import Path
import pygame


##====================DEFINE=====================
##================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

DATA_DIR = PROJECT_ROOT / "data"
GRAPHICS_DIR = PROJECT_ROOT / "graphics"
AUDIO_DIR = PROJECT_ROOT / "audio"

IMAGE_EXTENSIONS = {
    ".png",
    ".jpg",
    ".jpeg",
    ".bmp",
}


def data_path(*parts):
    return DATA_DIR.joinpath(*parts)


def graphics_path(*parts):
    return GRAPHICS_DIR.joinpath(*parts)


def audio_path(*parts):
    return AUDIO_DIR.joinpath(*parts)


def resource_path(path):
    """
    Resolve a resource path relative to the project root.

    Examples:
        graphics/player/down/down_0.png
        audio/death.wav
        data/maps/Ambrosia.tmx
    """

    path = Path(path)

    if not path.parts:
        return path

    root = path.parts[0]

    if root == "graphics":
        return graphics_path(*path.parts[1:])

    if root == "audio":
        return audio_path(*path.parts[1:])

    if root == "data":
        return data_path(*path.parts[1:])

    return path


def load_images(folder):
	surface_list = []

	for path in sorted(Path(folder).rglob("*")):
		if path.is_file() and path.suffix.lower() in IMAGE_EXTENSIONS:
			print(f"[LOAD IMAGE] {path}")
			try:
				surface_list.append(pygame.image.load(str(path)).convert_alpha())
			except pygame.error as e:
				print(f"[ERROR] {path}: {e}")
				raise

	return surface_list


def load_image(*parts):
    """
    Load one image from the graphics directory.
    """

    return pygame.image.load(
        graphics_path(*parts)
    ).convert_alpha()


def load_sound(*parts):
    """
    Load one sound from the audio directory.
    """

    return pygame.mixer.Sound(
        audio_path(*parts)
    )