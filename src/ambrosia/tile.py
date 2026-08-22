import pygame 
from .settings import TILESIZE, HITBOX_OFFSET

class Tile(pygame.sprite.Sprite):
    def __init__(self, pos, groups, sprite_type, surface=None):
        if surface is None:
            surface = pygame.Surface((TILESIZE, TILESIZE), pygame.SRCALPHA)
        super().__init__(groups)
        self.sprite_type = sprite_type
        self.image = surface
        self.rect = self.image.get_rect(topleft=(int(pos[0]), int(pos[1])))
        y_offset = HITBOX_OFFSET.get(sprite_type, 0)
        try:
            self.hitbox = self.rect.inflate(0, y_offset)
            self.hitbox.x = int(self.hitbox.x)
            self.hitbox.y = int(self.hitbox.y)
            self.hitbox.width = int(self.hitbox.width)
            self.hitbox.height = int(self.hitbox.height)
        except Exception:
            self.hitbox = pygame.Rect(self.rect.left, self.rect.top, self.rect.width, self.rect.height)
