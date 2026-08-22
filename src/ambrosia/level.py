import pygame
from .settings import TILESIZE, WIDTH, HEIGHT
from .tile import Tile
from .player import Player
from random import randint
from .weapon import Weapon
from .ui import UI
from .enemy import Enemy
from .particles import AnimationPlayer
from .magic import MagicPlayer
from .upgrade import Upgrade
from collections import defaultdict
from .tilemap_tmx import parse_tmx
from .resources import data_path, audio_path
import math
import json


# ---------- CAMERA GROUP ----------

class Level:
	def __init__(self):
		self.display_surface = pygame.display.get_surface()
		self.upgrade_menu = False
		self.map_menu = False

		self.visible_sprites = YSortCameraGroup()
		self.obstacle_sprites = pygame.sprite.Group()

		self.current_attack = None
		self.attack_sprites = pygame.sprite.Group()
		self.attackable_sprites = pygame.sprite.Group()

		self.animation_player = AnimationPlayer()
		self.magic_player = MagicPlayer(self.animation_player)

		# ---------- AUDIO ----------
		self.current_sound = "23 - Road.ogg"

		self.main_sound = pygame.mixer.Sound(
			audio_path("Musics", self.current_sound)
		)
		self.main_sound.set_volume(1)
		self.main_sound.play(loops=-1)

		self.teleport_sound = pygame.mixer.Sound(
			audio_path("Sounds", "Magic & Skill", "Spirit.wav")
		)
		self.teleport_sound.set_volume(3)

		self.triggers = []

		# ---------- MAP ----------
		tilemap, collisions, objects, grass, entities, triggers = parse_tmx(
			data_path("maps", "Ambrosia.tmx"),
			tile_size=TILESIZE,
			chunk_size=16,
			max_cache=256,
			verbose=False
		)

		self.tilemap = tilemap

		# collisions -> invisible tiles
		for rect in collisions:
			surf = pygame.Surface(
				(
					rect.width or TILESIZE,
					rect.height or TILESIZE,
				),
				pygame.SRCALPHA
			)

			Tile(
				(rect.x, rect.y),
				[self.obstacle_sprites],
				'invisible',
				surf
			)

		# objects
		for pos, surf in objects:
			Tile(
				pos,
				[self.visible_sprites, self.obstacle_sprites],
				'object',
				surf
			)

		# grass
		for pos, surf in grass:
			Tile(
				pos,
				[self.attackable_sprites],
				'grass',
				surf
			)

		# spatial index
		try:
			self.build_obstacle_index(cell_size=TILESIZE)
		except Exception:
			pass

		# ---------- ENTITIES ----------
		for ent in entities:
			name = ent['name'].lower() if ent['name'] else ''

			x, y = ent['x'], ent['y']

			center = (
				x + TILESIZE // 2,
				y + TILESIZE // 2
			)

			if name == 'player':
				self.player = Player(
					center,
					[self.visible_sprites],
					self.obstacle_sprites,
					self.create_attack,
					self.destroy_attack,
					self.create_magic
				)

				self.player.level = self

			elif name:
				enemy = Enemy(
					name,
					center,
					[
						self.visible_sprites,
						self.attackable_sprites
					],
					self.obstacle_sprites,
					self.damage_player,
					self.trigger_death_particles,
					self.add_exp
				)

				enemy.level = self

		# ---------- TRIGGERS ----------
		for tr in triggers:
			rect = pygame.Rect(
				tr['x'],
				tr['y'],
				tr.get('width', TILESIZE),
				tr.get('height', TILESIZE)
			)

			props = tr.get('properties', {})

			self.triggers.append(
				{
					"name": tr.get('name', ''),
					"rect": rect,
					"properties": props,
					"last_activated": 0
				}
			)

		self.ui = UI()

		try:
			self.ui.build_minimap(self)
		except Exception:
			pass

		self.upgrade = Upgrade(self.player)

	def create_attack(self):
		self.current_attack = Weapon(
			self.player,
			[
				self.visible_sprites,
				self.attack_sprites
			]
		)

	def create_magic(self, style, strength, cost):
		if style == 'heal':
			self.magic_player.heal(
				self.player,
				strength,
				cost,
				[self.visible_sprites]
			)

		elif style == 'flame':
			self.magic_player.flame(
				self.player,
				cost,
				[
					self.visible_sprites,
					self.attack_sprites
				]
			)

	def destroy_attack(self):
		if self.current_attack:
			self.current_attack.kill()

		self.current_attack = None

	def player_attack_logic(self):
		if not self.attack_sprites:
			return

		for attack_sprite in self.attack_sprites:
			collision_sprites = pygame.sprite.spritecollide(
				attack_sprite,
				self.attackable_sprites,
				False
			)

			if collision_sprites:
				for target_sprite in collision_sprites:

					if getattr(
						target_sprite,
						'sprite_type',
						''
					) == 'grass':

						pos = target_sprite.rect.center
						offset = pygame.math.Vector2(0, 75)

						for _ in range(randint(3, 6)):
							self.animation_player.create_grass_particles(
								pos - offset,
								[self.visible_sprites]
							)

						target_sprite.kill()

						try:
							self.tilemap.remove_grass_tile_at(pos)
						except Exception:
							pass

					else:
						try:
							target_sprite.get_damage(
								self.player,
								attack_sprite.sprite_type
							)
						except Exception:
							pass

	def damage_player(self, amount, attack_type):
		if self.player.vulnerable:
			self.player.health -= amount
			self.player.vulnerable = False
			self.player.hurt_time = pygame.time.get_ticks()

			self.animation_player.create_particles(
				attack_type,
				self.player.rect.center,
				[self.visible_sprites]
			)

	def trigger_death_particles(self, pos, particle_type):
		self.animation_player.create_particles(
			particle_type,
			pos,
			self.visible_sprites
		)

	def add_exp(self, amount):
		self.player.exp += amount

	# ---------- SPATIAL INDEX ----------

	def build_obstacle_index(self, cell_size=None):
		if cell_size is None:
			cell_size = TILESIZE

		index = defaultdict(list)

		for sprite in self.obstacle_sprites.sprites():
			rect = getattr(
				sprite,
				'hitbox',
				getattr(sprite, 'rect', None)
			)

			if rect is None:
				continue

			cx0 = int(math.floor(rect.left / cell_size))
			cy0 = int(math.floor(rect.top / cell_size))
			cx1 = int(math.floor((rect.right - 1) / cell_size))
			cy1 = int(math.floor((rect.bottom - 1) / cell_size))

			for cx in range(cx0, cx1 + 1):
				for cy in range(cy0, cy1 + 1):
					index[(cx, cy)].append(sprite)

		self._obstacle_index = index
		self._obstacle_index_cell = cell_size

		def _get_nearby(rect):
			out = []

			if rect is None:
				return out

			cx0 = int(math.floor(rect.left / cell_size))
			cy0 = int(math.floor(rect.top / cell_size))
			cx1 = int(math.floor((rect.right - 1) / cell_size))
			cy1 = int(math.floor((rect.bottom - 1) / cell_size))

			seen = set()

			for cx in range(cx0, cx1 + 1):
				for cy in range(cy0, cy1 + 1):
					for spr in self._obstacle_index.get(
						(cx, cy),
						()
					):
						if id(spr) not in seen:
							seen.add(id(spr))
							out.append(spr)

			return out

		try:
			self.obstacle_sprites.get_nearby = _get_nearby
		except Exception:
			pass

	def get_nearby_obstacles(self, rect):
		if rect is None:
			return []

		if (
			hasattr(self, "_obstacle_index")
			and hasattr(self, "_obstacle_index_cell")
		):
			cell_size = self._obstacle_index_cell

			cx0 = int(math.floor(rect.left / cell_size))
			cy0 = int(math.floor(rect.top / cell_size))
			cx1 = int(math.floor((rect.right - 1) / cell_size))
			cy1 = int(math.floor((rect.bottom - 1) / cell_size))

			seen = set()
			out = []

			for cx in range(cx0, cx1 + 1):
				for cy in range(cy0, cy1 + 1):
					for spr in self._obstacle_index.get(
						(cx, cy),
						()
					):
						if id(spr) not in seen:
							seen.add(id(spr))
							out.append(spr)

			return out

		return list(self.obstacle_sprites.sprites())

	def add_obstacle_to_index(self, sprite):
		rect = getattr(
			sprite,
			'hitbox',
			getattr(sprite, 'rect', None)
		)

		if rect is None:
			return

		cell_size = getattr(
			self,
			"_obstacle_index_cell",
			TILESIZE
		)

		cx0 = int(math.floor(rect.left / cell_size))
		cy0 = int(math.floor(rect.top / cell_size))
		cx1 = int(math.floor((rect.right - 1) / cell_size))
		cy1 = int(math.floor((rect.bottom - 1) / cell_size))

		for cx in range(cx0, cx1 + 1):
			for cy in range(cy0, cy1 + 1):
				self._obstacle_index.setdefault(
					(cx, cy),
					[]
				).append(sprite)

	def remove_obstacle_from_index(self, sprite):
		if not hasattr(self, "_obstacle_index"):
			return

		for cell, lst in list(self._obstacle_index.items()):
			newlst = [
				s for s in lst
				if s is not sprite
			]

			if newlst:
				self._obstacle_index[cell] = newlst
			else:
				del self._obstacle_index[cell]

	def remove_grass_visual_at(self, pos):
		try:
			self.tilemap.remove_grass_tile_at(pos)
		except Exception:
			pass

	# ---------- MENUS ----------

	def toggle_menu(self):
		self.upgrade_menu = not self.upgrade_menu

	def toggle_map(self):
		self.map_menu = not self.map_menu

	# ---------- SAVE ----------

	def save_game(self, filename="savegame.json"):
		data = {
			"player": {
				"x": int(self.player.rect.centerx),
				"y": int(self.player.rect.centery),
				"stats": self.player.stats,
				"exp": self.player.exp
			}
		}

		try:
			with open(filename, "w") as f:
				json.dump(data, f, indent=4)

		except Exception as e:
			print("[SAVE] Erreur:", e)

	def teleport_player(self, tx, ty):
		self.player.rect.center = (
			int(tx),
			int(ty)
		)

		self.player.hitbox.center = self.player.rect.center

		if self.teleport_sound:
			self.teleport_sound.play()

		if hasattr(self.player, "pos"):
			self.player.pos = pygame.math.Vector2(
				self.player.rect.topleft
			)

	def change_zone(self, name, music):
		if self.current_sound == music:
			return

		self.current_sound = music

		self.main_sound.fadeout(1000)

		self.main_sound = pygame.mixer.Sound(
			audio_path("Musics", music)
		)

		self.main_sound.set_volume(1)
		self.main_sound.play(loops=-1)

		self.ui.show_message(
			f"You are in {name}",
			duration=4.0
		)

	def handle_trigger(self, trigger):
		props = trigger.get("properties", {})
		action = props.get("Event")

		now = pygame.time.get_ticks()

		if (
			trigger.get("last_activated", 0)
			and now - trigger["last_activated"] < 500
		):
			return

		if action == "Teleport":
			tx = props.get("tx")
			ty = props.get("ty")

			if tx is not None and ty is not None:
				self.teleport_player(
					int(tx),
					int(ty)
				)

				trigger["last_activated"] = now

		elif action == "Save":
			self.save_game()
			trigger["last_activated"] = now

		elif action == "Zone Change":
			self.change_zone(
				props.get("Name"),
				props.get("Music")
			)

			trigger["last_activated"] = now

		else:
			print(
				"[TRIGGER] Action inconnue:",
				action,
				"props:",
				props
			)

			trigger["last_activated"] = now

	def check_triggers(self):
		if not hasattr(self, "player"):
			return

		player_hit = (
			self.player.hitbox
			if hasattr(self.player, "hitbox")
			else self.player.rect
		)

		for trig in self.triggers:
			if trig["rect"].colliderect(player_hit):
				self.handle_trigger(trig)

	# ---------- MAIN LOOP ----------

	def run(self):
		if self.upgrade_menu:
			self.upgrade.display()

		elif self.map_menu:
			self.ui.build_minimap(
				self,
				size=(900, 900)
			)

		else:
			if hasattr(self, 'player') and self.player:
				camera_offset = pygame.Vector2(
					self.player.rect.centerx - WIDTH // 2,
					self.player.rect.centery - HEIGHT // 2
				)
			else:
				camera_offset = pygame.Vector2(0, 0)

			if getattr(self, 'tilemap', None):
				self.tilemap.draw(
					self.display_surface,
					camera_offset,
					buffer=0,
					screen_size=(WIDTH, HEIGHT)
				)

				self.tilemap.draw_animated(
					self.display_surface,
					camera_offset,
					screen_size=(WIDTH, HEIGHT)
				)

			self.visible_sprites.update()
			self.visible_sprites.enemy_update(self.player)

			self.visible_sprites.external_offset = camera_offset
			self.visible_sprites.custom_draw(self.player)

			entity_rects = []

			if hasattr(self, 'player') and self.player:
				entity_rects.append(self.player.hitbox)

			enemy_sprites = [
				s
				for s in self.visible_sprites.sprites()
				if getattr(s, 'sprite_type', '') == 'enemy'
			]

			for enemy in enemy_sprites:
				rect = getattr(
					enemy,
					'hitbox',
					getattr(enemy, 'rect', None)
				)

				if rect:
					entity_rects.append(rect)

			if getattr(self, 'tilemap', None):
				self.tilemap.draw_grass(
					self.display_surface,
					camera_offset,
					entity_rects=entity_rects,
					base_alpha=140,
					screen_size=(WIDTH, HEIGHT)
				)

				self.tilemap.draw_over(
					self.display_surface,
					camera_offset,
					entity_rects=entity_rects,
					base_alpha=140,
					screen_size=(WIDTH, HEIGHT)
				)

			self.ui.display(self.player)
			self.ui.reveal_minimap(self.player)

			if not self.upgrade_menu:
				self.player_attack_logic()
				self.check_triggers()


class YSortCameraGroup(pygame.sprite.Group):
	def __init__(self):
		super().__init__()

		self.display_surface = pygame.display.get_surface()

		self.half_width = (
			self.display_surface.get_size()[0] // 2
		)

		self.half_height = (
			self.display_surface.get_size()[1] // 2
		)

		self.offset = pygame.math.Vector2()
		self.external_offset = None

	def custom_draw(self, player):
		if self.external_offset is not None:
			self.offset = self.external_offset
		else:
			self.offset.x = (
				player.rect.centerx - self.half_width
			)

			self.offset.y = (
				player.rect.centery - self.half_height
			)

		screen_world = pygame.Rect(
			int(self.offset.x),
			int(self.offset.y),
			WIDTH,
			HEIGHT
		)

		for sprite in sorted(
			self.sprites(),
			key=lambda s: s.rect.centery
		):
			if sprite.rect.colliderect(screen_world):
				screen_pos = (
					sprite.rect.topleft - self.offset
				)

				self.display_surface.blit(
					sprite.image,
					screen_pos
				)

	def enemy_update(self, player):
		enemy_sprites = [
			s
			for s in self.sprites()
			if getattr(s, 'sprite_type', '') == 'enemy'
		]

		for enemy in enemy_sprites:
			enemy.enemy_update(player)