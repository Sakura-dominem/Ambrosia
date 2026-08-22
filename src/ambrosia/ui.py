import pygame

from .settings import (
    UI_FONT,
    UI_FONT_SIZE,
    TEXT_COLOR,
    UI_BG_COLOR,
    UI_BORDER_COLOR,
    HEIGHT,
    WIDTH,
    TILESIZE,
)
from .resources import load_image, resource_path, graphics_path
from .data import weapon_data, magic_data


class UI:
    def __init__(self):
        self.display_surface = pygame.display.get_surface()
        self.font = pygame.font.Font(resource_path(UI_FONT), UI_FONT_SIZE)

        self.weapon_graphics = []
        for weapon in weapon_data.values():
            try:
                self.weapon_graphics.append(
                    load_image(*weapon["graphic"].split("/")[1:])
                )
            except Exception:
                self.weapon_graphics.append(
                    pygame.Surface((48, 48), pygame.SRCALPHA)
                )

        self.magic_graphics = []
        for magic in magic_data.values():
            try:
                self.magic_graphics.append(
                    load_image(*magic["graphic"].split("/")[1:])
                )
            except Exception:
                self.magic_graphics.append(
                    pygame.Surface((48, 48), pygame.SRCALPHA)
                )

        # UI assets
        self.health_bg = load_image(
            "receptacle", "Receptacle_Sphere", "BackgroundIron.png"
        )
        self.health_pg = load_image(
            "receptacle", "Receptacle_Sphere", "ProgressHealth.png"
        )
        self.mana_bg = load_image(
            "receptacle", "Receptacle_Sphere", "BackgroundRed.png"
        )
        self.mana_pg = load_image(
            "receptacle", "Receptacle_Sphere", "ProgressMana.png"
        )
        self.experience_bg = load_image(
            "receptacle", "Receptacle_Sphere", "BackgroundWood.png"
        )
        self.experience_pg = load_image(
            "receptacle", "Receptacle_Sphere", "ProgressWhite.png"
        )
        self.over = load_image(
            "receptacle", "Receptacle_Sphere", "Over.png"
        )

        # message queue: list of dicts {text, expires_ms, surf, rect}
        self._messages = []

    def show_bar(self, current, max_amount, bar_type):
        if bar_type == "health":
            bg = self.health_bg
            progress = self.health_pg
            pos = (10, 10)
            progress_pos = (30, 30)

        elif bar_type == "mana":
            bg = self.mana_bg
            progress = self.mana_pg
            pos = (148, 10)
            progress_pos = (168, 30)

        else:
            return

        self.display_surface.blit(bg, pos)
        self.display_surface.blit(progress, progress_pos)

        width, height = bg.get_size()
        ratio = max(0, min(1, current / max_amount if max_amount else 0))

        current_height = int(height * (1 - ratio))

        if current_height > 0:
            current_surface = bg.subsurface(
                pygame.Rect(0, 0, width, current_height)
            )
            self.display_surface.blit(current_surface, pos)

        self.display_surface.blit(self.over, pos)

    def show_exp(self, exp):
        text_surf = self.font.render(str(int(exp)), False, TEXT_COLOR)

        x = self.display_surface.get_size()[0] - 20
        y = self.display_surface.get_size()[1] - 100

        text_rect = text_surf.get_rect(bottomright=(x, y))

        pygame.draw.rect(
            self.display_surface,
            UI_BG_COLOR,
            text_rect.inflate(20, 20),
        )

        self.display_surface.blit(text_surf, text_rect)

        pygame.draw.rect(
            self.display_surface,
            UI_BORDER_COLOR,
            text_rect.inflate(20, 20),
            3,
        )

    def selection_box(self, left, top, has_switched):
        bg_rect = pygame.Rect(left, top, 80, 80)

        pygame.draw.rect(
            self.display_surface,
            UI_BG_COLOR,
            bg_rect,
        )

        pygame.draw.rect(
            self.display_surface,
            UI_BORDER_COLOR if not has_switched else (255, 215, 0),
            bg_rect,
            3,
        )

        return bg_rect

    def weapon_overlay(self, weapon_index, has_switched):
        bg_rect = self.selection_box(
            10,
            self.display_surface.get_size()[1] - 200,
            has_switched,
        )

        weapon_surf = self.weapon_graphics[weapon_index]
        weapon_rect = weapon_surf.get_rect(center=bg_rect.center)

        self.display_surface.blit(weapon_surf, weapon_rect)

    def magic_overlay(self, magic_index, has_switched):
        bg_rect = self.selection_box(
            80,
            self.display_surface.get_size()[1] - 195,
            has_switched,
        )

        magic_surf = self.magic_graphics[magic_index]
        magic_rect = magic_surf.get_rect(center=bg_rect.center)

        self.display_surface.blit(magic_surf, magic_rect)

    def build_minimap(
        self,
        level,
        size=(240, 240),
        pos=None,
        padding=4,
        bg_color=(10, 10, 10),
    ):
        ds = self.display_surface

        if ds is None:
            return

        self._minimap_size = size

        screen_w, screen_h = ds.get_size()

        if pos is None:
            self._minimap_pos = (
                screen_w - size[0] - 10,
                10,
            )
        else:
            self._minimap_pos = pos

        self._minimap_padding = padding

        tilemap = getattr(level, "tilemap", None)

        if tilemap is None:
            return

        world_w = int(tilemap.tmx_map.width) * int(tilemap.tile_size)
        world_h = int(tilemap.tmx_map.height) * int(tilemap.tile_size)

        self._minimap_world_size = (world_w, world_h)

        inner_w = max(1, size[0] - 2 * padding)
        inner_h = max(1, size[1] - 2 * padding)

        sx = inner_w / max(1, world_w)
        sy = inner_h / max(1, world_h)

        self._minimap_scale = min(sx, sy)

        self._minimap_base = pygame.Surface(
            size,
            pygame.SRCALPHA,
        )
        self._minimap_base.fill((0, 0, 0, 0))

        bg = pygame.Surface(
            size,
            pygame.SRCALPHA,
        )
        bg.fill((*bg_color, 255))

        self._minimap_base.blit(bg, (0, 0))

        pixel_map = {}

        pixels = getattr(
            tilemap,
            "_all_static_pixel_tiles",
            None,
        )

        if pixels:
            scale = self._minimap_scale

            for px, py, surf in pixels:
                mx = int(px * scale)
                my = int(py * scale)

                key = (mx, my)

                if key in pixel_map:
                    continue

                try:
                    color = surf.get_at((0, 0))
                except Exception:
                    color = (120, 120, 120)

                pixel_map[key] = color

            for (mx, my), color in pixel_map.items():
                draw_x = padding + mx
                draw_y = padding + my

                if (
                    draw_x < 0
                    or draw_y < 0
                    or draw_x >= size[0]
                    or draw_y >= size[1]
                ):
                    continue

                self._minimap_base.fill(
                    color,
                    pygame.Rect(
                        draw_x,
                        draw_y,
                        max(1, int(scale)),
                        max(1, int(scale)),
                    ),
                )
        else:
            self._minimap_base.fill(
                (50, 120, 50),
                pygame.Rect(
                    padding,
                    padding,
                    inner_w,
                    inner_h,
                ),
            )

        self._minimap_fog = pygame.Surface(
            size,
            pygame.SRCALPHA,
        )
        self._minimap_fog.fill((0, 0, 0, 225))

        self._minimap_last_reveal = None

        self._minimap_reveal_radius_world = (
            HEIGHT * HEIGHT * self._minimap_scale / 8
        )

    def reveal_minimap(
        self,
        player,
        radius_world=None,
        min_move=8,
    ):
        if not hasattr(self, "_minimap_base"):
            return

        if radius_world is None:
            radius_world = getattr(
                self,
                "_minimap_reveal_radius_world",
                TILESIZE * 2,
            )

        if hasattr(player, "rect"):
            wx = player.rect.centerx
            wy = player.rect.centery
        else:
            wx = player.hitbox.centerx
            wy = player.hitbox.centery

        last = self._minimap_last_reveal

        if last is not None:
            dx = wx - last[0]
            dy = wy - last[1]

            if dx * dx + dy * dy < min_move * min_move:
                return

        self._minimap_last_reveal = (wx, wy)

        scale = self._minimap_scale
        padding = self._minimap_padding

        mx = padding + int(wx * scale)
        my = padding + int(wy * scale)

        r = max(2, int(radius_world * scale))

        pygame.draw.circle(
            self._minimap_fog,
            (0, 0, 0, 0),
            (mx, my),
            r,
        )

    def draw_minimap(
        self,
        player,
        border_color=(100, 100, 100),
        player_color=(255, 15, 20),
    ):
        if not hasattr(self, "_minimap_base"):
            return

        ds = self.display_surface
        pos = self._minimap_pos

        ds.blit(self._minimap_base, pos)
        ds.blit(self._minimap_fog, pos)

        pygame.draw.rect(
            ds,
            border_color,
            pygame.Rect(
                pos[0],
                pos[1],
                self._minimap_size[0],
                self._minimap_size[1],
            ),
            2,
        )

        if hasattr(player, "rect"):
            px = player.rect.centerx
            py = player.rect.centery
        else:
            px = player.hitbox.centerx
            py = player.hitbox.centery

        scale = self._minimap_scale
        padding = self._minimap_padding

        mx = pos[0] + padding + int(px * scale)
        my = pos[1] + padding + int(py * scale)

        r = max(2, int(3 * scale))

        pygame.draw.circle(
            ds,
            player_color,
            (mx, my),
            r,
        )

    # ---------- Timed message system ----------

    def show_message(self, text, duration=3.0):
        expires = pygame.time.get_ticks() + int(duration * 1000)

        surf = self.font.render(
            text,
            True,
            TEXT_COLOR,
        )

        rect = surf.get_rect()

        self._messages.append(
            {
                "text": text,
                "expires": expires,
                "surf": surf,
                "rect": rect,
            }
        )

    def _prune_messages(self):
        now = pygame.time.get_ticks()

        self._messages = [
            message
            for message in self._messages
            if message["expires"] > now
        ]

    def _draw_messages(self):
        self._prune_messages()

        if not self._messages:
            return

        ds = self.display_surface

        if ds is None:
            return

        x = ds.get_width() - 10

        if hasattr(self, "_minimap_pos"):
            mmx, mmy = self._minimap_pos
            mmw, mmh = self._minimap_size

            x = mmx + mmw - 8
            start_y = mmy + mmh + 8
        else:
            start_y = 10

        y = start_y

        for message in self._messages:
            surf = message["surf"]

            rect = surf.get_rect(
                topright=(x, y)
            )

            bg_rect = rect.inflate(12, 8)

            pygame.draw.rect(
                ds,
                UI_BG_COLOR,
                bg_rect,
            )

            pygame.draw.rect(
                ds,
                UI_BORDER_COLOR,
                bg_rect,
                2,
            )

            ds.blit(surf, rect)

            y += rect.height + 8

    def display(self, player):
        self.show_bar(
            player.health,
            player.stats["health"],
            "health",
        )

        self.show_bar(
            player.energy,
            player.stats["energy"],
            "mana",
        )

        self.show_exp(player.exp)

        self.weapon_overlay(
            player.weapon_index,
            not player.can_switch_weapon,
        )

        self.magic_overlay(
            player.magic_index,
            not player.can_switch_magic,
        )

        self.draw_minimap(player)
        self._draw_messages()