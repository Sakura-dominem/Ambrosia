import pygame

from .data import monster_data
from .resources import audio_path, graphics_path, load_images
from .entity import Entity


class Enemy(Entity):
	def __init__(
		self,
		monster_name,
		pos,
		groups,
		obstacle_sprites,
		damage_player,
		trigger_death_particles,
		add_exp
	):
		super().__init__(groups)

		self.sprite_type = 'enemy'
		self.monster_name = monster_name

		self.import_graphics(monster_name)

		self.status = 'idle'
		self.frame_index = 0

		self.image = self.animations[self.status][
			int(self.frame_index)
		]

		self.rect = self.image.get_rect(center=pos)
		self.hitbox = self.rect.inflate(0, -10)

		self.obstacle_sprites = obstacle_sprites

		info = monster_data.get(monster_name, {})

		self.health = info.get('health', 50)
		self.exp = info.get('exp', 10)
		self.speed = info.get('speed', 2)
		self.attack_damage = info.get('damage', 5)
		self.resistance = info.get('resistance', 1)

		self.attack_radius = info.get(
			'attack_radius',
			60
		)

		self.notice_radius = info.get(
			'notice_radius',
			200
		)

		self.attack_type = info.get(
			'attack_type',
			'slash'
		)

		self.can_attack = True
		self.attack_time = None
		self.attack_cooldown = 400

		self.damage_player = damage_player
		self.trigger_death_particles = trigger_death_particles
		self.add_exp = add_exp

		self.vulnerable = True
		self.hit_time = None
		self.invincibility_duration = 300

		# ---------- SOUNDS ----------
		self.death_sound = pygame.mixer.Sound(
			audio_path("death.wav")
		)

		self.hit_sound = pygame.mixer.Sound(
			audio_path("hit.wav")
		)

		attack_sound = info.get(
			"attack_sound",
			"audio/attack/slash.wav"
		)

		self.attack_sound = pygame.mixer.Sound(
			self._resolve_audio_path(attack_sound)
		)

	def _resolve_audio_path(self, path):
		"""
		Convert a data path such as:
		    audio/attack/slash.wav

		into the corresponding absolute project path.
		"""

		if isinstance(path, str):
			parts = path.replace("\\", "/").split("/")

			if parts and parts[0] == "audio":
				return audio_path(*parts[1:])

		return path

	def import_graphics(self, name):
		self.animations = {
			'idle': [],
			'move': [],
			'attack': []
		}

		for animation in self.animations:
			self.animations[animation] = load_images(
				graphics_path(
					"monsters",
					name,
					animation
				)
			)

	def get_player_distance_direction(self, player):
		enemy_vec = pygame.math.Vector2(
			self.rect.center
		)

		player_vec = pygame.math.Vector2(
			player.rect.center
		)

		distance = (
			player_vec - enemy_vec
		).magnitude()

		if distance > 0:
			direction = (
				player_vec - enemy_vec
			).normalize()
		else:
			direction = pygame.math.Vector2()

		return distance, direction

	def get_status(self, player):
		distance = self.get_player_distance_direction(
			player
		)[0]

		if (
			distance <= self.attack_radius
			and self.can_attack
		):
			if self.status != 'attack':
				self.frame_index = 0

			self.status = 'attack'

		elif distance <= self.notice_radius:
			self.status = 'move'

		else:
			self.status = 'idle'

	def actions(self, player):
		if self.status == 'attack':
			self.attack_time = pygame.time.get_ticks()

			self.damage_player(
				self.attack_damage,
				self.attack_type
			)

			self.attack_sound.play()

		elif self.status == 'move':
			self.direction = (
				self.get_player_distance_direction(player)[1]
			)

		else:
			self.direction = pygame.math.Vector2()

	def animate(self):
		animation = self.animations[self.status]

		self.frame_index += self.animation_speed

		if self.frame_index >= len(animation):
			if self.status == 'attack':
				self.can_attack = False

			self.frame_index = 0

		self.image = animation[
			int(self.frame_index)
		]

		self.rect = self.image.get_rect(
			center=self.hitbox.center
		)

		if not self.vulnerable:
			alpha = self.wave_value()
			self.image.set_alpha(alpha)
		else:
			self.image.set_alpha(255)

	def cooldowns(self):
		current_time = pygame.time.get_ticks()

		if not self.can_attack:
			if (
				current_time - self.attack_time
				>= self.attack_cooldown
			):
				self.can_attack = True

		if not self.vulnerable:
			if (
				current_time - self.hit_time
				>= self.invincibility_duration
			):
				self.vulnerable = True

	def get_damage(self, player, attack_type):
		if self.vulnerable:
			self.hit_sound.play()

			self.direction = (
				self.get_player_distance_direction(player)[1]
			)

			if attack_type == 'weapon':
				self.health -= (
					player.get_full_weapon_damage()
				)
			else:
				self.health -= (
					player.get_full_magic_damage()
				)

			self.hit_time = pygame.time.get_ticks()
			self.vulnerable = False

	def check_death(self):
		if self.health <= 0:
			self.level.ui.show_message(
				f"{self.monster_name.capitalize()} "
				f"defeated! {self.exp} XP won.",
				duration=3.0
			)

			self.kill()

			self.trigger_death_particles(
				self.rect.center,
				self.monster_name
			)

			self.add_exp(self.exp)
			self.death_sound.play()

	def hit_reaction(self):
		if not self.vulnerable:
			self.direction *= -self.resistance

	def update(self):
		self.hit_reaction()
		self.move(self.speed)
		self.animate()
		self.cooldowns()
		self.check_death()

	def enemy_update(self, player):
		self.get_status(player)
		self.actions(player)