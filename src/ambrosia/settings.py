##==========================SETTINGS=======================
##==========================================================
"""Settings for the ambrosia system"""

##===================RUNNING=====================
##===============================================
import pygame
from .resources import resource_path

##====================DEFINE=====================
##===============================================
# ---------- CONFIG ----------

WIDTH, HEIGHT = 1920, 1080
FPS = 60
TILESIZE = 64

HITBOX_OFFSET = {
    "player": -26,
    "object": -40,
    "grass": -10,
    "invisible": 0,
}


# ---------- UI ----------

BAR_HEIGHT = 20
HEALTH_BAR_WIDTH = 200
ENERGY_BAR_WIDTH = 140
ITEM_BOX_SIZE = 80

UI_FONT_SIZE = 18
UI_FONT = "graphics/font/joystix.ttf"

HEALTH_COLOR = "red"
ENERGY_COLOR = "blue"
UI_BORDER_COLOR_ACTIVE = "gold"


# ---------- COLORS ----------

WATER_COLOR = "#71ddee"
UI_BG_COLOR = "#222222"
UI_BORDER_COLOR = "#111111"
TEXT_COLOR = "#EEEEEE"

TEXT_COLOR_SELECTED = "#111111"
BAR_COLOR = "#EEEEEE"
BAR_COLOR_SELECTED = "#111111"
UPGRADE_BG_COLOR_SELECTED = "#EEEEEE"

##Keytable:
controls={"move_up":pygame.K_UP, 
	"move_down":pygame.K_DOWN,
	"move_left":pygame.K_LEFT,
	"move_right":pygame.K_RIGHT, 
	"attack":pygame.K_SPACE, 
	"magic":pygame.K_LCTRL, 
	"weapon_change":pygame.K_q, 
	"magic_change":pygame.K_e
 }

##===================MAIN LOOP===================
##===============================================
