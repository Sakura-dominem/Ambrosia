import pygame
from math import sin

class Entity(pygame.sprite.Sprite):
    def __init__(self, groups):
        super().__init__(groups)
        self.frame_index = 0
        self.animation_speed = 0.15
        self.direction = pygame.math.Vector2()
        self._rem_x = 0.0
        self._rem_y = 0.0
        self.level = None  # set by Level when entity is created/added

    def move(self, speed):
        if self.direction.magnitude() != 0:
            self.direction = self.direction.normalize()

        total_dx = self.direction.x * speed + self._rem_x
        total_dy = self.direction.y * speed + self._rem_y

        int_dx = int(total_dx)
        int_dy = int(total_dy)
        self._rem_x = total_dx - int_dx
        self._rem_y = total_dy - int_dy

        if int_dx != 0:
            self.hitbox.x += int_dx
            self.collision('horizontal')

        if int_dy != 0:
            step = 1 if int_dy > 0 else -1
            for _ in range(abs(int_dy)):
                self.hitbox.y += step
                self.collision('vertical')

        self.rect.center = (int(self.hitbox.centerx), int(self.hitbox.centery))

    def entity_collision_with_spatial(self, direction):
        try:
            if hasattr(self.obstacle_sprites, "get_nearby"):
                obstacles = self.obstacle_sprites.get_nearby(self.hitbox)
            else:
                if getattr(self, "level", None) and hasattr(self.level, "get_nearby_obstacles"):
                    obstacles = self.level.get_nearby_obstacles(self.hitbox)
                else:
                    obstacles = list(self.obstacle_sprites.sprites())
        except Exception:
            obstacles = list(self.obstacle_sprites.sprites())

        if direction == 'horizontal':
            for sprite in obstacles:
                obstacle = getattr(sprite, 'hitbox', getattr(sprite, 'rect', None))
                if obstacle and obstacle.colliderect(self.hitbox):
                    if self.direction.x > 0:
                        self.hitbox.right = obstacle.left
                    if self.direction.x < 0:
                        self.hitbox.left = obstacle.right
        else:
            for sprite in obstacles:
                obstacle = getattr(sprite, 'hitbox', getattr(sprite, 'rect', None))
                if obstacle and obstacle.colliderect(self.hitbox):
                    if self.direction.y > 0:
                        self.hitbox.bottom = obstacle.top
                    if self.direction.y < 0:
                        self.hitbox.top = obstacle.bottom

    collision = entity_collision_with_spatial

    def wave_value(self):
        value = sin(pygame.time.get_ticks() / 250.0)
        return 255 if value >= 150 else 150
