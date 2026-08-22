import os
import xml.etree.ElementTree as ET
from collections import OrderedDict, defaultdict
import pygame
from pytmx.util_pygame import load_pygame

def _strip_tag(t):
    if '}' in t:
        return t.split('}', 1)[1]
    return t

def _parse_tileset_animations_from_element(tileset_elem, firstgid):
    animations = {}
    for tile in tileset_elem.findall('.//'):
        if _strip_tag(tile.tag) != 'tile':
            continue
        tile_id = tile.get('id')
        if tile_id is None:
            continue
        tile_id = int(tile_id)
        anim_elem = None
        for child in tile:
            if _strip_tag(child.tag) == 'animation':
                anim_elem = child
                break
        if anim_elem is None:
            continue
        frames = []
        for frame in anim_elem:
            if _strip_tag(frame.tag) != 'frame':
                continue
            frame_tid = frame.get('tileid')
            dur = frame.get('duration', '100')
            try:
                frame_gid = firstgid + int(frame_tid)
                d = int(dur)
            except Exception:
                continue
            frames.append((frame_gid, d))
        if frames:
            animations[firstgid + tile_id] = frames
    return animations

def _collect_animations_from_tmx_xml(tmx_path):
    animations = {}
    base_dir = os.path.dirname(os.path.abspath(tmx_path))
    try:
        tree = ET.parse(tmx_path)
        root = tree.getroot()
    except Exception:
        return animations
    for tileset in root.findall('.//'):
        if _strip_tag(tileset.tag) != 'tileset':
            continue
        firstgid_attr = tileset.get('firstgid')
        firstgid = int(firstgid_attr) if firstgid_attr is not None else 0
        source = tileset.get('source')
        if source:
            tsx_path = os.path.join(base_dir, source)
            if not os.path.isfile(tsx_path):
                tsx_path = os.path.join(base_dir, os.path.basename(source))
                if not os.path.isfile(tsx_path):
                    continue
            try:
                tsx_tree = ET.parse(tsx_path)
                tsx_root = tsx_tree.getroot()
            except Exception:
                continue
            anims = _parse_tileset_animations_from_element(tsx_root, firstgid)
            animations.update(anims)
        else:
            anims = _parse_tileset_animations_from_element(tileset, firstgid)
            animations.update(anims)
    return animations

class TileMap:
    """Chunked cache for TMX map with chunked Over/Grass support and alpha-surface caching."""

    def __init__(self, tmx_map, tile_size=64, chunk_size=8, max_cache=128):
        self.tmx_map = tmx_map
        self.tile_size = tile_size
        self.chunk_size = chunk_size
        self._chunk_cache = OrderedDict()        # static ground chunks
        self._over_chunk_cache = OrderedDict()   # over chunks
        self._grass_chunk_cache = OrderedDict()  # grass chunks
        self._max_cache = max_cache

        # filled by parse_tmx
        self._static_tiles_tilespace = []   # (tx, ty, surf)
        self._all_static_pixel_tiles = []   # (px, py, surf)
        self.animated_tiles = []            # {"pos":(px,py),"frames":[...],"durations":[...],"total":ms}

        # raw lists for over/grass, and per-chunk mapping for faster decisions
        self._over_tiles = []               # (px,py,surf)
        self._grass_tiles = []              # (px,py,surf)
        self._over_by_chunk = defaultdict(list)
        self._grass_by_chunk = defaultdict(list)

        # alpha cache to avoid re-allocating images each frame
        self._alpha_cache = {}
        self._alpha_cache_limit = 2048

    # -- alpha cache --
    def _get_alpha_surface(self, img, alpha):
        if alpha >= 255:
            return img
        key = (id(img), int(alpha))
        surf = self._alpha_cache.get(key)
        if surf is not None:
            return surf
        try:
            surf = img.copy()
            surf.set_alpha(int(alpha))
        except Exception:
            surf = img.convert_alpha().copy()
            surf.set_alpha(int(alpha))
        if len(self._alpha_cache) > self._alpha_cache_limit:
            self._alpha_cache.clear()
        self._alpha_cache[key] = surf
        return surf

    # ---------- Helpers ----------
    def _normalize_entity_rects(self, entity_rects):
        rects = []
        if entity_rects is None:
            return rects
        if isinstance(entity_rects, pygame.Rect):
            return [entity_rects]
        if hasattr(entity_rects, 'hitbox') or hasattr(entity_rects, 'rect'):
            ob = getattr(entity_rects, 'hitbox', getattr(entity_rects, 'rect', None))
            if isinstance(ob, pygame.Rect):
                return [ob]
        try:
            for er in entity_rects:
                if isinstance(er, pygame.Rect):
                    rects.append(er)
                    continue
                if hasattr(er, 'hitbox') and isinstance(er.hitbox, pygame.Rect):
                    rects.append(er.hitbox)
                    continue
                if hasattr(er, 'rect') and isinstance(er.rect, pygame.Rect):
                    rects.append(er.rect)
                    continue
                if isinstance(er, (tuple, list)):
                    if len(er) == 4:
                        try:
                            rects.append(pygame.Rect(int(er[0]), int(er[1]), int(er[2]), int(er[3])))
                            continue
                        except Exception:
                            pass
                    elif len(er) == 2:
                        try:
                            rects.append(pygame.Rect(int(er[0]), int(er[1]), self.tile_size, self.tile_size))
                            continue
                        except Exception:
                            pass
        except TypeError:
            pass
        return rects

    # ---------- chunk generation ----------
    def _make_chunk(self, cx, cy):
        size_tiles = self.chunk_size
        size_px = size_tiles * self.tile_size
        surf = pygame.Surface((size_px, size_px), pygame.SRCALPHA).convert_alpha()
        base_tile_x = cx * size_tiles
        base_tile_y = cy * size_tiles
        for tx, ty, img in self._static_tiles_tilespace:
            if base_tile_x <= tx < base_tile_x + size_tiles and base_tile_y <= ty < base_tile_y + size_tiles:
                lx = (tx - base_tile_x) * self.tile_size
                ly = (ty - base_tile_y) * self.tile_size
                surf.blit(img, (lx, ly))
        return surf

    def _get_chunk(self, cx, cy):
        key = (cx, cy)
        if key in self._chunk_cache:
            surf = self._chunk_cache.pop(key)
            self._chunk_cache[key] = surf
            return surf
        surf = self._make_chunk(cx, cy)
        self._chunk_cache[key] = surf
        if len(self._chunk_cache) > self._max_cache:
            self._chunk_cache.popitem(last=False)
        return surf

    def _make_layer_chunk(self, cx, cy, tiles_by_chunk):
        size_tiles = self.chunk_size
        size_px = size_tiles * self.tile_size
        surf = pygame.Surface((size_px, size_px), pygame.SRCALPHA).convert_alpha()
        base_x = cx * size_tiles * self.tile_size
        base_y = cy * size_tiles * self.tile_size
        for px, py, img, _ in tiles_by_chunk.get((cx, cy), []):
            lx = px - base_x
            ly = py - base_y
            surf.blit(img, (lx, ly))
        return surf

    def _get_layer_chunk(self, cx, cy, cache, tiles_by_chunk):
        key = (cx, cy)
        if key in cache:
            surf = cache.pop(key)
            cache[key] = surf
            return surf
        surf = self._make_layer_chunk(cx, cy, tiles_by_chunk)
        cache[key] = surf
        if len(cache) > self._max_cache:
            cache.popitem(last=False)
        return surf

    # ---------- drawing ----------
    def draw(self, surf, camera_offset, buffer=1, screen_size=(1920, 1080)):
        pix = self.chunk_size * self.tile_size
        screen_w, screen_h = screen_size
        sx = int(camera_offset.x // pix) - buffer
        sy = int(camera_offset.y // pix) - buffer
        ex = int((camera_offset.x + screen_w) // pix) + buffer
        ey = int((camera_offset.y + screen_h) // pix) + buffer
        for cx in range(sx, ex + 1):
            for cy in range(sy, ey + 1):
                chunk = self._get_chunk(cx, cy)
                pos_world = pygame.Vector2(cx * pix, cy * pix)
                screen_pos = pos_world - camera_offset
                surf.blit(chunk, screen_pos)

    def draw_animated(self, surf, camera_offset, screen_size=(1920, 1080)):
        if not self.animated_tiles:
            return
        screen_w, screen_h = screen_size
        screen_rect = pygame.Rect(0, 0, screen_w, screen_h)
        t = pygame.time.get_ticks()
        for anim in self.animated_tiles:
            px, py = anim["pos"]
            screen_pos = (px - camera_offset.x, py - camera_offset.y)
            tile_rect_screen = pygame.Rect(screen_pos[0], screen_pos[1], self.tile_size, self.tile_size)
            if not tile_rect_screen.colliderect(screen_rect):
                continue
            total = anim.get("total", 0)
            if total <= 0:
                frame_surf = anim["frames"][0]
            else:
                time_in_cycle = t % total
                cum = 0
                frame_index = 0
                for i, d in enumerate(anim["durations"]):
                    cum += d
                    if time_in_cycle < cum:
                        frame_index = i
                        break
                frame_surf = anim["frames"][frame_index]
            surf.blit(frame_surf, screen_pos)

    def _compute_alpha_from_overlap(self, tile_rect_world, entity_rect, base_alpha):
        inter = tile_rect_world.clip(entity_rect)
        # if there is no intersection at all -> opaque
        if inter.width == 0 and inter.height == 0:
            return 255

        # compute vertical ratio if there is vertical overlap
        if inter.height > 0:
            try:
                vert_denom = max(0.1, min(entity_rect.height, tile_rect_world.height))
                vert_ratio = inter.height / vert_denom
            except Exception:
                vert_ratio = 0.0
        else:
            vert_ratio = 1.0

        # compute horizontal ratio if there is horizontal overlap
        if inter.width > 0:
            try:
                hor_denom = max(0.1, min(entity_rect.width, tile_rect_world.width))
                hor_ratio = inter.width / hor_denom
            except Exception:
                hor_ratio = 0.0
        else:
            hor_ratio = 1.0

        # pick the ratio that best reflects how much the tile is "covered" (either axis)
        ratio = max(vert_ratio, hor_ratio)
        ratio = max(0.0, min(1.0, ratio))
        alpha = int(255 - ratio * (255 - base_alpha))
        return max(base_alpha, min(255, alpha))

    def draw_over(self, surf, camera_offset, entity_rects=None, base_alpha=140, screen_size=(1920, 1080)):
        if not self._over_tiles:
            return
        entity_rects = self._normalize_entity_rects(entity_rects)
        screen_w, screen_h = screen_size
        pix = self.chunk_size * self.tile_size

        sx = int(camera_offset.x // pix) - 1
        sy = int(camera_offset.y // pix) - 1
        ex = int((camera_offset.x + screen_w) // pix) + 1
        ey = int((camera_offset.y + screen_h) // pix) + 1

        for cx in range(sx, ex + 1):
            for cy in range(sy, ey + 1):
                tiles_list = self._over_by_chunk.get((cx, cy), [])
                if not tiles_list:
                    continue

                need_fine = False
                for px, py, img, tile_rect_world in tiles_list:
                    for er in entity_rects:
                        if tile_rect_world.colliderect(er):
                            need_fine = True
                            break
                    if need_fine:
                        break

                if not need_fine:
                    chunk_surf = self._get_layer_chunk(cx, cy, self._over_chunk_cache, self._over_by_chunk)
                    screen_pos = (cx * pix - camera_offset.x, cy * pix - camera_offset.y)
                    surf.blit(chunk_surf, screen_pos)
                else:
                    for px, py, img, tile_rect_world in tiles_list:
                        screen_pos = (px - camera_offset.x, py - camera_offset.y)
                        alpha_to_apply = 255
                        for er in entity_rects:
                            if tile_rect_world.colliderect(er):
                                alpha_to_apply = min(alpha_to_apply, self._compute_alpha_from_overlap(tile_rect_world, er, base_alpha))
                        if alpha_to_apply < 255:
                            tmp = self._get_alpha_surface(img, alpha_to_apply)
                            surf.blit(tmp, screen_pos)
                        else:
                            surf.blit(img, screen_pos)

    def draw_grass(self, surf, camera_offset, entity_rects=None, base_alpha=140, screen_size=(1920,1080)):
        if not self._grass_tiles:
            return
        entity_rects = self._normalize_entity_rects(entity_rects)
        screen_w, screen_h = screen_size
        pix = self.chunk_size * self.tile_size

        sx = int(camera_offset.x // pix) - 1
        sy = int(camera_offset.y // pix) - 1
        ex = int((camera_offset.x + screen_w) // pix) + 1
        ey = int((camera_offset.y + screen_h) // pix) + 1

        for cx in range(sx, ex + 1):
            for cy in range(sy, ey + 1):
                tiles_list = self._grass_by_chunk.get((cx, cy), [])
                if not tiles_list:
                    continue

                need_fine = False
                for px, py, img, tile_rect_world in tiles_list:
                    for er in entity_rects:
                        if tile_rect_world.colliderect(er):
                            need_fine = True
                            break
                    if need_fine:
                        break

                if not need_fine:
                    chunk_surf = self._get_layer_chunk(cx, cy, self._grass_chunk_cache, self._grass_by_chunk)
                    screen_pos = (cx * pix - camera_offset.x, cy * pix - camera_offset.y)
                    surf.blit(chunk_surf, screen_pos)
                else:
                    for px, py, img, tile_rect_world in tiles_list:
                        screen_pos = (px - camera_offset.x, py - camera_offset.y)
                        alpha_to_apply = 255
                        for er in entity_rects:
                            if tile_rect_world.colliderect(er):
                                alpha_to_apply = min(alpha_to_apply, self._compute_alpha_from_overlap(tile_rect_world, er, base_alpha))
                        if alpha_to_apply < 255:
                            tmp = self._get_alpha_surface(img, alpha_to_apply)
                            surf.blit(tmp, screen_pos)
                        else:
                            surf.blit(img, screen_pos)

    def remove_grass_tile_at(self, pos):
        px, py = pos
        removed = []
        new_list = []
        for (gx, gy, surf) in list(self._grass_tiles):
            if gx == px and gy == py:
                removed.append((gx, gy))
            else:
                new_list.append((gx, gy, surf))
        self._grass_tiles = new_list
        # rebuild chunk mapping for affected chunks (simple full rebuild is acceptable here)
        self._grass_by_chunk = defaultdict(list)
        for gx, gy, surf in self._grass_tiles:
            cx = gx // (self.chunk_size * self.tile_size)
            cy = gy // (self.chunk_size * self.tile_size)
            tile_rect = pygame.Rect(gx, gy, surf.get_width(), surf.get_height())
            self._grass_by_chunk[(cx, cy)].append((gx, gy, surf, tile_rect))

def parse_tmx(tmx_path, tile_size=64, chunk_size=8, max_cache=128, over_correction=None, verbose=False):
    tmx = load_pygame(tmx_path)
    normalized_animations = _collect_animations_from_tmx_xml(tmx_path)
    tilemap = TileMap(tmx, tile_size=tile_size, chunk_size=chunk_size, max_cache=max_cache)

    collisions = []
    objects = []
    grass = []
    entities = []
    triggers = []

    # Collisions
    try:
        layer = tmx.get_layer_by_name("Collisions")
        for obj in layer:
            rect = pygame.Rect(int(obj.x), int(obj.y), int(getattr(obj, "width", 0)), int(getattr(obj, "height", 0)))
            collisions.append(rect)
    except Exception:
        collisions = []

    # Objects (object layer)
    try:
        layer = tmx.get_layer_by_name("Objects")
        for tx, ty, img in layer.tiles():
            if img is None:
                continue
            surf = img.convert_alpha() if hasattr(img, "convert_alpha") else img
            pos = (int(tx * tile_size), int(ty * tile_size))
            objects.append((pos, surf))
    except Exception:
        objects = []

    # Grass (tile layer)
    grass_tiles_temp = []
    try:
        layer = tmx.get_layer_by_name("Grass")
        for tx, ty, img in layer.tiles():
            if img is None:
                continue
            surf = img.convert_alpha() if hasattr(img, "convert_alpha") else img
            px = int(tx * tile_size)
            py = int(ty * tile_size)
            grass.append(((px, py), surf))
            grass_tiles_temp.append((px, py, surf))
    except Exception:
        grass = []
        grass_tiles_temp = []

    # Entities (object layer)
    try:
        layer = tmx.get_layer_by_name("Entities")
        for obj in layer:
            name = getattr(obj, "name", "") or ""
            x = int(obj.x)
            y = int(obj.y)
            props = dict(getattr(obj, "properties", {}) or {})
            entities.append({"name": name, "x": x, "y": y, "properties": props})
    except Exception:
        entities = []

    # Triggers (object layer)
    try:
        layer = tmx.get_layer_by_name("Triggers")
        for obj in layer:
            name = getattr(obj, "name", "") or ""
            x = int(obj.x)
            y = int(obj.y)
            w = int(getattr(obj, "width", tile_size))
            h = int(getattr(obj, "height", tile_size))
            props = dict(getattr(obj, "properties", {}) or {})
            triggers.append({"name": name, "x": x, "y": y, "width": w, "height": h, "properties": props})
    except Exception:
        triggers = []

    # Build static tiles list (Ground, Ground2, Details)
    all_static = []
    for candidate in ("Ground", "Ground2", "Details"):
        try:
            layer = tmx.get_layer_by_name(candidate)
        except Exception:
            layer = None
        if layer is None:
            continue
        try:
            for a, b, c in layer.tiles():
                if c is None:
                    continue
                surf = tmx.get_tile_image_by_gid(c) if isinstance(c, int) else c
                if surf:
                    all_static.append((int(a), int(b), surf))
        except Exception:
            try:
                for ty in range(tmx.height):
                    for tx in range(tmx.width):
                        try:
                            surf = tmx.get_tile_image(tx, ty, candidate)
                        except Exception:
                            surf = None
                        if surf:
                            all_static.append((int(tx), int(ty), surf))
            except Exception:
                pass

    tilemap._static_tiles_tilespace = all_static
    tilemap._all_static_pixel_tiles = []
    for tx, ty, surf in all_static:
        px = int(tx * tile_size)
        py = int(ty * tile_size)
        if hasattr(surf, "convert_alpha"):
            surf = surf.convert_alpha()
        tilemap._all_static_pixel_tiles.append((px, py, surf))

    # Animated tiles (from XML)
    animated_list = []
    if normalized_animations:
        for candidate in ("Ground", "Ground2", "Details"):
            try:
                layer = tmx.get_layer_by_name(candidate)
            except Exception:
                layer = None
            if layer is None:
                continue
            try:
                for tx, ty, gid in layer.tiles():
                    if gid is None:
                        continue
                    if gid in normalized_animations:
                        frames = []
                        durations = []
                        for frame_gid, dur in normalized_animations[gid]:
                            img = tmx.get_tile_image_by_gid(frame_gid)
                            if img is None:
                                continue
                            frames.append(img.convert_alpha() if hasattr(img, "convert_alpha") else img)
                            durations.append(int(dur))
                        if frames:
                            pos = (int(tx * tile_size), int(ty * tile_size))
                            total = sum(durations) if durations else 100
                            animated_list.append({"pos": pos, "frames": frames, "durations": durations, "total": total})
                            px = pos[0]
                            py = pos[1]
                            tilemap._all_static_pixel_tiles = [(ax, ay, s) for (ax, ay, s) in tilemap._all_static_pixel_tiles if not (ax == px and ay == py)]
            except Exception:
                pass
    tilemap.animated_tiles = animated_list

    # Over layer -> tilemap._over_tiles and by-chunk mapping
    over_tiles = []
    over_by_chunk = defaultdict(list)
    try:
        over_layer = tmx.get_layer_by_name("Over")
        for tx, ty, img in over_layer.tiles():
            if img is None:
                continue
            surf = img.convert_alpha() if hasattr(img, "convert_alpha") else img
            px = int(tx * tile_size)
            py = int(ty * tile_size)
            over_tiles.append((px, py, surf))
            cx = px // (chunk_size * tile_size)
            cy = py // (chunk_size * tile_size)
            tile_rect = pygame.Rect(px, py, surf.get_width(), surf.get_height())
            over_by_chunk[(cx, cy)].append((px, py, surf, tile_rect))
    except Exception:
        over_tiles = []
        over_by_chunk = defaultdict(list)
    tilemap._over_tiles = over_tiles
    tilemap._over_by_chunk = over_by_chunk

    # Assign grass tiles to tilemap._grass_tiles and by-chunk mapping
    grass_by_chunk = defaultdict(list)
    for px, py, surf in grass_tiles_temp:
        cx = px // (chunk_size * tile_size)
        cy = py // (chunk_size * tile_size)
        tile_rect = pygame.Rect(px, py, surf.get_width(), surf.get_height())
        grass_by_chunk[(cx, cy)].append((px, py, surf, tile_rect))
    tilemap._grass_tiles = grass_tiles_temp
    tilemap._grass_by_chunk = grass_by_chunk

    return tilemap, collisions, objects, grass, entities, triggers