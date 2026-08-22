import pygame
from random import choice
from .resources import graphics_path, load_images


# ---------- ASSET / PARTICLES ----------
class AnimationPlayer:
    def __init__(self):
        self.frames = {
            'flame': load_images(graphics_path('particles', 'flame', 'frames')),
            'aura': load_images(graphics_path('particles', 'aura')),
            'heal': load_images(graphics_path('particles', 'heal', 'frames')),
            'claw': load_images(graphics_path('particles', 'claw')),
            'slash': load_images(graphics_path('particles', 'slash')),
            'leaf_attack': load_images(graphics_path('particles', 'leaf_attack')),
            'thunder': load_images(graphics_path('particles', 'thunder')),
            'squid': load_images(graphics_path('particles', 'smoke_orange')),
            'raccoon': load_images(graphics_path('particles', 'raccoon')),
            'spirit': load_images(graphics_path('particles', 'nova')),
            'bamboo': load_images(graphics_path('particles', 'bamboo')),
            'leaf': (
                load_images(graphics_path('particles', 'leaf1')),
                load_images(graphics_path('particles', 'leaf2')),
                load_images(graphics_path('particles', 'leaf3')),
                load_images(graphics_path('particles', 'leaf4')),
                load_images(graphics_path('particles', 'leaf5')),
                load_images(graphics_path('particles', 'leaf6')),
            )
    }
        leafs = list(self.frames['leaf'])
        reflected = []
        for frameset in leafs:
            newset = []
            for f in frameset:
                newset.append(pygame.transform.flip(f, True, False))
            reflected.append(newset)
        self.frames['leaf'] = tuple(list(self.frames['leaf']) + reflected)

    def create_grass_particles(self, pos, groups):
        animation_frames = choice(self.frames['leaf'])
        ParticleEffect(pos, animation_frames, groups)

    def create_particles(self, animation_type, pos, groups):
        animation_frames = self.frames[animation_type]
        ParticleEffect(pos, animation_frames, groups)

class ParticleEffect(pygame.sprite.Sprite):
    def __init__(self, pos, animation_frames, groups):
        super().__init__(groups)
        self.sprite_type = 'magic'
        self.frame_index = 0
        self.animation_speed = 0.15
        self.frames = animation_frames
        self.image = self.frames[self.frame_index]
        self.rect = self.image.get_rect(center=pos)

    def animate(self):
        self.frame_index += self.animation_speed
        if self.frame_index >= len(self.frames):
            self.kill()
        else:
            self.image = self.frames[int(self.frame_index)]

    def update(self, *args):
        self.animate()
