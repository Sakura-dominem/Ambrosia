import pygame 
from .settings import controls
from .data import weapon_data, magic_data
from .resources import graphics_path, audio_path, load_images
from .entity import Entity

class Player(Entity):
	def __init__(self, pos, groups, obstacle_sprites, create_attack, destroy_attack, create_magic):
		super().__init__(groups)
		self.image = pygame.image.load(graphics_path("player", "down", "down_0.png")).convert_alpha()

		# Keep rect centered on pos (world coords)
		self.rect = self.image.get_rect(center=pos)

		# Explicit, stable hitbox (centered shrink of the visual rect)
		# Adjust these factors if you want a tighter/looser fit:
		HITBOX_WIDTH_FACTOR = 0.72   # fraction of sprite width
		HITBOX_HEIGHT_FACTOR = 0.78  # fraction of sprite height

		hb_w = max(4, int(self.rect.width * HITBOX_WIDTH_FACTOR))
		hb_h = max(4, int(self.rect.height * HITBOX_HEIGHT_FACTOR))

		self.hitbox = pygame.Rect(0, 0, hb_w, hb_h)
		self.hitbox.center = self.rect.center

		# Keep other initializations
		self.import_player_assets()
		self.status = 'down'
		self.attacking = False
		self.attack_cooldown = 400
		self.attack_time = None
		self.obstacle_sprites = obstacle_sprites
		self.create_attack = create_attack
		self.destroy_attack = destroy_attack
		self.create_magic = create_magic
		self.weapon_index = 0
		self.weapon = list(weapon_data.keys())[self.weapon_index]
		self.can_switch_weapon = True
		self.weapon_switch_time = None
		self.switch_duration_cooldown = 200
		self.magic_index = 0
		self.magic = list(magic_data.keys())[self.magic_index]
		self.can_switch_magic = True
		self.magic_switch_time = None
		self.stats = {'health': 100,'energy':60,'attack': 10,'magic': 4,'speed': 5}
		self.max_stats = {'health': 300, 'energy': 140, 'attack': 20, 'magic' : 10, 'speed': 10}
		self.upgrade_cost = {'health': 100, 'energy': 100, 'attack': 100, 'magic' : 100, 'speed': 100}
		self.health = self.stats['health'] * 0.5
		self.energy = self.stats['energy'] * 0.8
		self.exp = 0
		self.speed = self.stats['speed']
		self.vulnerable = True
		self.hurt_time = None
		self.invulnerability_duration = 500
		self.weapon_attack_sound = pygame.mixer.Sound(audio_path("sword.wav"))
		self.weapon_attack_sound.set_volume(0.4)
		self.death_sound = pygame.mixer.Sound(audio_path("death.wav"))
		self.weapon_attack_sound.set_volume(1.0)

	def import_player_assets(self):
		character_path = 'graphics/player/'
		self.animations = {'up': [],'down': [],'left': [],'right': [], 'right_idle':[],'left_idle':[],'up_idle':[],'down_idle':[],'right_attack':[],'left_attack':[],'up_attack':[],'down_attack':[]}
		for animation in self.animations.keys():
			full_path = graphics_path("player", animation)
			self.animations[animation] = load_images(full_path)

	def input(self):
		if not self.attacking:
			keys=pygame.key.get_pressed()
			mouse=pygame.mouse.get_pressed(num_buttons=5) #if mouse==(0,1,0,0,0)  # noqa: F841
			self.direction.x = int(keys[controls["move_right"]]) - int(keys[controls["move_left"]])
			self.direction.y = int(keys[controls["move_down"]]) - int(keys[controls["move_up"]])
			if self.direction.x > 0: 
				self.status = 'right'
			elif self.direction.x < 0: 
				self.status = 'left'
			if self.direction.y > 0: 
				self.status = 'down'
			elif self.direction.y < 0: 
				self.status = 'up'
			if keys[controls["attack"]]:
				self.attacking = True
				self.attack_time = pygame.time.get_ticks()
				self.create_attack()
				if self.weapon_attack_sound: 
					self.weapon_attack_sound.play()
			if keys[controls["magic"]]:
				self.attacking = True
				self.attack_time = pygame.time.get_ticks()
				style = list(magic_data.keys())[self.magic_index]
				strength = list(magic_data.values())[self.magic_index]['strength'] + self.stats['magic']
				cost = list(magic_data.values())[self.magic_index]['cost']
				self.create_magic(style, strength, cost)
			if keys[controls["weapon_change"]] and self.can_switch_weapon:
				self.can_switch_weapon = False
				self.weapon_switch_time = pygame.time.get_ticks()
				self.weapon_index = (self.weapon_index + 1) % len(weapon_data)
				self.weapon = list(weapon_data.keys())[self.weapon_index]
			if keys[pygame.K_e] and self.can_switch_magic:
				self.can_switch_magic = False
				self.magic_switch_time = pygame.time.get_ticks()
				self.magic_index = (self.magic_index + 1) % len(magic_data)
				self.magic = list(magic_data.keys())[self.magic_index]

	def get_status(self):
		if self.direction.x == 0 and self.direction.y == 0:
			if 'idle' not in self.status and 'attack' not in self.status:
				self.status = self.status + '_idle'
		if self.attacking:
			self.direction.x = 0
			self.direction.y = 0
			if 'attack' not in self.status:
				if 'idle' in self.status:
					self.status = self.status.replace('_idle','_attack')
				else:
					self.status = self.status + '_attack'
		else:
			if 'attack' in self.status:
				self.status = self.status.replace('_attack','')

	def cooldowns(self):
		current_time = pygame.time.get_ticks()
		if self.attacking and current_time - self.attack_time >= self.attack_cooldown + weapon_data[self.weapon]['cooldown']:
			self.attacking = False
			self.destroy_attack()
		if not self.can_switch_weapon and current_time - self.weapon_switch_time >= self.switch_duration_cooldown:
			self.can_switch_weapon = True
		if not self.can_switch_magic and current_time - self.magic_switch_time >= self.switch_duration_cooldown:
			self.can_switch_magic = True
		if not self.vulnerable and current_time - self.hurt_time >= self.invulnerability_duration:
			self.vulnerable = True

	def animate(self):
		animation = self.animations[self.status]
		self.frame_index += self.animation_speed
		if self.frame_index >= len(animation):
			self.frame_index = 0
		self.image = animation[int(self.frame_index)]
		self.rect = self.image.get_rect(center=self.hitbox.center)
		if not self.vulnerable:
			self.image.set_alpha(self.wave_value())
		else:
			self.image.set_alpha(255)

	def get_full_weapon_damage(self):
		return self.stats['attack'] + weapon_data[self.weapon]['damage']

	def get_full_magic_damage(self):
		return self.stats['magic'] + magic_data[self.magic]['strength']

	def get_value_by_index(self,index):
		return list(self.stats.values())[index]

	def get_cost_by_index(self,index):
		return list(self.upgrade_cost.values())[index]
		
	def energy_recovery(self):
		if self.energy < self.stats['energy']:
			self.energy += 0.01 * self.stats['magic']
		else:
			self.energy = self.stats['energy']
	
	def check_death(self):
		if self.health <= 0:
			self.level.ui.show_message("You are dead", duration=3.0)
			self.kill()
			self.death_sound.play()

	def update(self, *args):
		self.input()
		self.cooldowns()
		self.get_status()
		self.check_death()
		self.animate()
		self.move(self.stats['speed'])
		self.energy_recovery()
