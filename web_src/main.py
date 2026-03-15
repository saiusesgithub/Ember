import asyncio
import math
import random
from dataclasses import dataclass

import pygame


SCREEN_WIDTH = 800
SCREEN_HEIGHT = 600
FPS = 60
LEVEL_HEIGHT = 2400

PLAYER_SIZE = (30, 40)
PLAYER_SPEED = 5
JUMP_SPEED = -14
DOUBLE_JUMP_SPEED = -13
GRAVITY = 0.7
MAX_FALL_SPEED = 15
PLAYER_INVINCIBILITY_MS = 1200
COYOTE_FRAMES = 8
JUMP_BUFFER_FRAMES = 8
DASH_SPEED = 12
DASH_DURATION_FRAMES = 8
DASH_COOLDOWN_FRAMES = 45

PLAYER_COLOR = (50, 120, 255)
PLATFORM_COLOR = (120, 120, 120)
MOVING_PLATFORM_COLOR = (50, 180, 90)
ENEMY_COLOR = (220, 60, 60)
COIN_COLOR = (255, 220, 60)
PORTAL_COLOR = (255, 255, 255)
BOSS_COLOR = (245, 145, 40)
PROJECTILE_COLOR = (220, 30, 30)
GEM_COLOR = (100, 230, 255)

BACKGROUND_TOP = (12, 14, 30)
BACKGROUND_BOTTOM = (35, 62, 110)


@dataclass
class LevelData:
    height: int
    player_start: tuple[int, int]
    platforms: list[tuple[int, int, int, int]]
    moving_platforms: list[dict]
    enemies: list[tuple[int, int]]
    coins: list[tuple[int, int]]
    gems: list[tuple[int, int]]
    portal_pos: tuple[int, int] | None = None
    boss_arena: dict | None = None


@dataclass
class Particle:
    position: pygame.Vector2
    velocity: pygame.Vector2
    color: tuple[int, int, int]
    life: int
    max_life: int
    radius: int
    gravity: float = 0.0


@dataclass
class FloatingText:
    text: str
    position: pygame.Vector2
    velocity: pygame.Vector2
    color: tuple[int, int, int]
    life: int
    max_life: int


class Camera:
    def __init__(self, width: int, height: int):
        self.width = width
        self.height = height
        self.y = max(0, height - SCREEN_HEIGHT)

    def update(self, player: pygame.sprite.Sprite):
        target_y = player.rect.centery - int(SCREEN_HEIGHT * 0.55)
        self.y = max(0, min(target_y, self.height - SCREEN_HEIGHT))

    def apply_rect(self, rect: pygame.Rect) -> pygame.Rect:
        return rect.move(0, -self.y)


class Entity(pygame.sprite.Sprite):
    def __init__(self, x: int, y: int, width: int, height: int):
        super().__init__()
        self.image = pygame.Surface((width, height), pygame.SRCALPHA)
        self.rect = self.image.get_rect(topleft=(x, y))

    def draw(self, surface: pygame.Surface, camera: Camera):
        raise NotImplementedError


class Platform(Entity):
    def __init__(self, x: int, y: int, width: int, height: int = 20, color=PLATFORM_COLOR):
        super().__init__(x, y, width, height)
        self.color = color
        self.delta = pygame.Vector2()

    def update(self, _dt: float = 0):
        self.delta.update(0, 0)

    def draw(self, surface: pygame.Surface, camera: Camera):
        pygame.draw.rect(surface, self.color, camera.apply_rect(self.rect), border_radius=6)


class MovingPlatform(Platform):
    def __init__(self, x: int, y: int, width: int, height: int, end_x: int, end_y: int, speed: float):
        super().__init__(x, y, width, height, MOVING_PLATFORM_COLOR)
        self.start_pos = pygame.Vector2(x, y)
        self.end_pos = pygame.Vector2(end_x, end_y)
        self.position = pygame.Vector2(x, y)
        self.speed = speed
        self.direction = 1

    def update(self, dt: float = 1.0):
        self.delta.update(0, 0)
        target = self.end_pos if self.direction == 1 else self.start_pos
        offset = target - self.position
        distance = offset.length()
        if distance <= self.speed * dt:
            previous = self.position.copy()
            self.position = target
            self.direction *= -1
            self.delta = self.position - previous
        elif distance > 0:
            previous = self.position.copy()
            self.position += offset.normalize() * self.speed * dt
            self.delta = self.position - previous

        self.rect.topleft = (round(self.position.x), round(self.position.y))


class Coin(Entity):
    def __init__(self, x: int, y: int):
        super().__init__(x - 8, y - 8, 16, 16)
        self.center = pygame.Vector2(x, y)
        self.phase = random.random() * math.tau

    def update(self, dt: float = 1.0):
        self.phase += 0.08 * dt

    def draw(self, surface: pygame.Surface, camera: Camera):
        bob = math.sin(self.phase) * 3
        center = (int(self.center.x), int(self.center.y + bob))
        screen_pos = (center[0], int(center[1] - camera.y))
        pygame.draw.circle(surface, (255, 245, 160), screen_pos, 10)
        pygame.draw.circle(surface, COIN_COLOR, screen_pos, 7)


class Gem(Entity):
    def __init__(self, x: int, y: int):
        super().__init__(x - 9, y - 9, 18, 18)
        self.center = pygame.Vector2(x, y)
        self.phase = random.random() * math.tau

    def update(self, dt: float = 1.0):
        self.phase += 0.06 * dt

    def draw(self, surface: pygame.Surface, camera: Camera):
        bob = math.sin(self.phase) * 4
        cx = int(self.center.x)
        cy = int(self.center.y + bob - camera.y)
        points = [(cx, cy - 10), (cx + 8, cy), (cx, cy + 10), (cx - 8, cy)]
        pygame.draw.polygon(surface, (195, 250, 255), points)
        inner = [(cx, cy - 6), (cx + 5, cy), (cx, cy + 6), (cx - 5, cy)]
        pygame.draw.polygon(surface, GEM_COLOR, inner)


class Portal(Entity):
    def __init__(self, x: int, y: int):
        super().__init__(x, y, 50, 70)
        self.pulse = 0.0

    def update(self, dt: float = 1.0):
        self.pulse += 0.06 * dt

    def draw(self, surface: pygame.Surface, camera: Camera):
        screen_rect = camera.apply_rect(self.rect)
        glow_rect = screen_rect.inflate(20, 20)
        glow = pygame.Surface(glow_rect.size, pygame.SRCALPHA)
        alpha = 85 + int((math.sin(self.pulse) + 1) * 45)
        pygame.draw.ellipse(glow, (255, 255, 255, alpha), glow.get_rect())
        surface.blit(glow, glow_rect.topleft)
        pygame.draw.rect(surface, PORTAL_COLOR, screen_rect, border_radius=10)
        pygame.draw.rect(surface, (180, 220, 255), screen_rect.inflate(-14, -10), width=3, border_radius=8)


class Projectile(Entity):
    def __init__(self, x: int, y: int, speed_y: float):
        super().__init__(x, y, 12, 18)
        self.speed_y = speed_y

    def update(self, dt: float = 1.0):
        self.rect.y += round(self.speed_y * dt)

    def draw(self, surface: pygame.Surface, camera: Camera):
        pygame.draw.rect(surface, PROJECTILE_COLOR, camera.apply_rect(self.rect), border_radius=4)


class Enemy(Entity):
    def __init__(self, x: int, y: int):
        super().__init__(x, y, 30, 30)
        self.velocity = pygame.Vector2(random.choice((1.7, 2.0, 2.3)), 0)
        self.gravity = 0.5

    def update(self, dt: float, platforms: pygame.sprite.Group):
        self.velocity.y = min(MAX_FALL_SPEED, self.velocity.y + self.gravity * dt)
        self.rect.x += round(self.velocity.x * dt)
        if pygame.sprite.spritecollideany(self, platforms):
            self.rect.x -= round(self.velocity.x * dt)
            self.velocity.x *= -1

        self.rect.y += round(self.velocity.y * dt)
        support = None
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.velocity.y >= 0 and self.rect.bottom <= platform.rect.bottom:
                    self.rect.bottom = platform.rect.top
                    self.velocity.y = 0
                    support = platform
                elif self.velocity.y < 0:
                    self.rect.top = platform.rect.bottom
                    self.velocity.y = 0

        if support is None:
            check_rect = self.rect.move(0, 2)
            for platform in platforms:
                if check_rect.colliderect(platform.rect):
                    support = platform
                    break

        if support:
            direction = 1 if self.velocity.x >= 0 else -1
            probe_x = self.rect.right + 6 if direction == 1 else self.rect.left - 6
            probe = pygame.Rect(probe_x, self.rect.bottom + 2, 4, 4)
            if not any(probe.colliderect(platform.rect) for platform in platforms):
                self.velocity.x *= -1

        self.rect.x = max(0, min(self.rect.x, SCREEN_WIDTH - self.rect.width))

    def draw(self, surface: pygame.Surface, camera: Camera):
        draw_rect = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, ENEMY_COLOR, draw_rect, border_radius=6)
        eye_y = draw_rect.y + 11
        if self.velocity.x >= 0:
            eyes = ((draw_rect.x + 11, eye_y), (draw_rect.x + 21, eye_y))
        else:
            eyes = ((draw_rect.x + 9, eye_y), (draw_rect.x + 19, eye_y))
        for eye in eyes:
            pygame.draw.circle(surface, (255, 255, 255), eye, 3)
            pygame.draw.circle(surface, (10, 10, 10), eye, 1)


class Boss(Entity):
    def __init__(self, x: int, y: int, arena_left: int, arena_right: int):
        super().__init__(x, y, 60, 60)
        self.arena_left = arena_left
        self.arena_right = arena_right
        self.velocity_x = 3
        self.health = 5
        self.max_health = 5
        self.shot_timer = 0
        self.stomp_cooldown = 0
        self.flash_timer = 0

    def update(self, dt: float, projectile_group: pygame.sprite.Group):
        self.rect.x += round(self.velocity_x * dt)
        if self.rect.left <= self.arena_left or self.rect.right >= self.arena_right:
            self.velocity_x *= -1
            self.rect.x += round(self.velocity_x * dt)

        self.shot_timer += dt
        if self.shot_timer >= 55:
            self.shot_timer = 0
            offsets = [-18, 0, 18]
            for offset in offsets:
                projectile_group.add(Projectile(self.rect.centerx + offset - 6, self.rect.bottom, 7))

        self.stomp_cooldown = max(0, self.stomp_cooldown - dt)
        self.flash_timer = max(0, self.flash_timer - dt)

    def take_hit(self):
        if self.stomp_cooldown > 0:
            return False

        self.health -= 1
        self.stomp_cooldown = 18
        self.flash_timer = 14
        return self.health <= 0

    def draw(self, surface: pygame.Surface, camera: Camera):
        color = (255, 210, 120) if self.flash_timer > 0 else BOSS_COLOR
        draw_rect = camera.apply_rect(self.rect)
        pygame.draw.rect(surface, color, draw_rect, border_radius=10)
        pygame.draw.rect(surface, (255, 215, 170), draw_rect.inflate(-12, -16), border_radius=8)
        eye_y = draw_rect.y + 20
        pygame.draw.circle(surface, (255, 255, 255), (draw_rect.x + 20, eye_y), 5)
        pygame.draw.circle(surface, (255, 255, 255), (draw_rect.x + 40, eye_y), 5)
        pygame.draw.circle(surface, (20, 20, 20), (draw_rect.x + 20, eye_y), 2)
        pygame.draw.circle(surface, (20, 20, 20), (draw_rect.x + 40, eye_y), 2)
        pygame.draw.rect(surface, (160, 60, 20), (draw_rect.x + 18, draw_rect.y + 38, 24, 7), border_radius=3)


class Player(Entity):
    def __init__(self, x: int, y: int):
        super().__init__(x, y, *PLAYER_SIZE)
        self.position = pygame.Vector2(x, y)
        self.velocity = pygame.Vector2(0, 0)
        self.prev_rect = self.rect.copy()
        self.jump_count = 0
        self.jump_requested = False
        self.jump_buffer = 0
        self.coyote_timer = 0
        self.on_ground = False
        self.facing = 1
        self.dash_requested = False
        self.dash_timer = 0
        self.dash_cooldown = 0
        self.shields = 0
        self.health = 3
        self.coins = 0
        self.invincible_timer = 0
        self.current_platform: Platform | None = None

    def request_jump(self):
        self.jump_requested = True
        self.jump_buffer = JUMP_BUFFER_FRAMES

    def request_dash(self):
        self.dash_requested = True

    def bounce(self):
        self.velocity.y = -10
        self.jump_count = 1

    def take_damage(self):
        if self.invincible_timer > 0:
            return False

        if self.shields > 0:
            self.shields -= 1
            self.invincible_timer = 320
            return False

        self.health -= 1
        self.invincible_timer = PLAYER_INVINCIBILITY_MS
        self.velocity.y = -8
        return self.health <= 0

    def respawn(self, position: tuple[int, int]):
        self.position.update(position)
        self.rect.topleft = position
        self.velocity.update(0, 0)
        self.jump_count = 0
        self.jump_buffer = 0
        self.coyote_timer = 0
        self.dash_timer = 0
        self.dash_cooldown = 0
        self.current_platform = None
        self.invincible_timer = PLAYER_INVINCIBILITY_MS // 2

    def update(self, dt: float, pressed_keys, platforms: pygame.sprite.Group):
        self.prev_rect = self.rect.copy()
        self.invincible_timer = max(0, self.invincible_timer - int(dt * (1000 / 60)))
        self.jump_buffer = max(0, self.jump_buffer - 1)
        self.dash_cooldown = max(0, self.dash_cooldown - 1)
        self.dash_timer = max(0, self.dash_timer - 1)

        if self.current_platform and self.current_platform.alive():
            self.position.x += self.current_platform.delta.x
            self.position.y += self.current_platform.delta.y
            self.rect.topleft = (round(self.position.x), round(self.position.y))

        moving_left = pressed_keys[pygame.K_LEFT] or pressed_keys[pygame.K_a]
        moving_right = pressed_keys[pygame.K_RIGHT] or pressed_keys[pygame.K_d]

        if moving_left:
            self.facing = -1
        elif moving_right:
            self.facing = 1

        if moving_left == moving_right:
            if self.dash_timer == 0:
                self.velocity.x = 0
        elif moving_left:
            if self.dash_timer == 0:
                self.velocity.x = -PLAYER_SPEED
        else:
            if self.dash_timer == 0:
                self.velocity.x = PLAYER_SPEED

        if self.dash_requested and self.dash_cooldown == 0 and self.dash_timer == 0:
            self.dash_timer = DASH_DURATION_FRAMES
            self.dash_cooldown = DASH_COOLDOWN_FRAMES
            self.velocity.x = DASH_SPEED * self.facing
            self.velocity.y = 0
            self.invincible_timer = max(self.invincible_timer, 180)
        self.dash_requested = False

        if self.on_ground:
            self.coyote_timer = COYOTE_FRAMES
        else:
            self.coyote_timer = max(0, self.coyote_timer - 1)

        if self.jump_requested:
            self.jump_requested = False

        if self.jump_buffer > 0:
            if self.jump_count == 0 and (self.on_ground or self.coyote_timer > 0):
                self.velocity.y = JUMP_SPEED
                self.jump_count = 1
                self.jump_buffer = 0
                self.on_ground = False
            elif self.jump_count == 1:
                self.velocity.y = DOUBLE_JUMP_SPEED
                self.jump_count = 2
                self.jump_buffer = 0
                self.on_ground = False

        if self.dash_timer == 0:
            self.velocity.y = min(MAX_FALL_SPEED, self.velocity.y + GRAVITY * dt)
        self.position.x += self.velocity.x * dt
        self.rect.x = round(self.position.x)
        self.resolve_horizontal(platforms)

        self.position.y += self.velocity.y * dt
        self.rect.y = round(self.position.y)
        self.resolve_vertical(platforms)

    def resolve_horizontal(self, platforms: pygame.sprite.Group):
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.velocity.x > 0:
                    self.rect.right = platform.rect.left
                elif self.velocity.x < 0:
                    self.rect.left = platform.rect.right
                self.position.x = self.rect.x

    def resolve_vertical(self, platforms: pygame.sprite.Group):
        self.current_platform = None
        self.on_ground = False
        for platform in platforms:
            if self.rect.colliderect(platform.rect):
                if self.velocity.y > 0 and self.prev_rect.bottom <= platform.rect.top + 8:
                    self.rect.bottom = platform.rect.top
                    self.position.y = self.rect.y
                    self.velocity.y = 0
                    self.jump_count = 0
                    self.on_ground = True
                    self.current_platform = platform
                elif self.velocity.y < 0 and self.prev_rect.top >= platform.rect.bottom - 8:
                    self.rect.top = platform.rect.bottom
                    self.position.y = self.rect.y
                    self.velocity.y = 0

        self.position.y = self.rect.y

    def draw(self, surface: pygame.Surface, camera: Camera):
        if self.invincible_timer > 0 and (self.invincible_timer // 120) % 2 == 0:
            return

        draw_rect = camera.apply_rect(self.rect)
        body = draw_rect.inflate(-4, -2)
        pygame.draw.rect(surface, PLAYER_COLOR, body, border_radius=6)
        pygame.draw.rect(surface, (35, 75, 170), (body.x, body.y + 23, body.width, 12), border_radius=4)
        pygame.draw.rect(surface, (240, 240, 255), (body.x + 5, body.y + 8, 7, 7), border_radius=2)
        pupil_x = body.x + 8 if self.facing > 0 else body.x + 5
        pygame.draw.circle(surface, (15, 15, 20), (pupil_x, body.y + 11), 1)
        band = pygame.Rect(body.x, body.y + 2, body.width, 4)
        pygame.draw.rect(surface, (255, 95, 95), band, border_radius=2)


class Game:
    def __init__(self):
        pygame.init()
        pygame.display.set_caption("Ascent")
        self.screen = pygame.display.set_mode((SCREEN_WIDTH, SCREEN_HEIGHT))
        self.clock = pygame.time.Clock()
        self.title_font = pygame.font.SysFont("arial", 56, bold=True)
        self.large_font = pygame.font.SysFont("arial", 34, bold=True)
        self.ui_font = pygame.font.SysFont("arial", 26, bold=True)
        self.small_font = pygame.font.SysFont("arial", 20)
        self.running = True
        self.state = "start"
        self.level_index = 0
        self.levels = self.build_levels()
        self.camera = Camera(SCREEN_WIDTH, LEVEL_HEIGHT)
        self.score = 0
        self.combo_count = 0
        self.combo_timer = 0
        self.screen_shake = 0
        self.particles: list[Particle] = []
        self.floating_texts: list[FloatingText] = []
        self.restart(full_reset=True)

    def build_levels(self) -> list[LevelData]:
        levels = []

        base_platforms_1 = [
            (0, LEVEL_HEIGHT - 40, SCREEN_WIDTH, 40),
            (80, 2140, 180, 20),
            (340, 2050, 170, 20),
            (580, 1960, 160, 20),
            (160, 1860, 190, 20),
            (420, 1760, 220, 20),
            (80, 1655, 180, 20),
            (320, 1560, 140, 20),
            (530, 1460, 180, 20),
            (130, 1370, 200, 20),
            (420, 1280, 210, 20),
            (100, 1170, 170, 20),
            (360, 1080, 180, 20),
            (570, 980, 150, 20),
            (160, 890, 190, 20),
            (420, 780, 220, 20),
            (100, 670, 170, 20),
            (360, 560, 180, 20),
            (560, 450, 170, 20),
            (300, 320, 190, 20),
        ]
        moving_1 = [
            {"rect": (260, 1960, 110, 18), "end": (430, 1960), "speed": 2.1},
            {"rect": (520, 1180, 110, 18), "end": (520, 1020), "speed": 1.8},
        ]
        enemies_1 = [(380, 2020), (460, 750)]
        coins_1 = [
            (150, 2105), (420, 2015), (640, 1925), (250, 1825), (560, 1725),
            (185, 1335), (500, 1245), (210, 855), (470, 745), (395, 285),
        ]
        gems_1 = [(600, 1600)]
        levels.append(
            LevelData(
                height=LEVEL_HEIGHT,
                player_start=(70, LEVEL_HEIGHT - 100),
                platforms=base_platforms_1,
                moving_platforms=moving_1,
                enemies=enemies_1,
                coins=coins_1,
                gems=gems_1,
                portal_pos=(360, 220),
            )
        )

        base_platforms_2 = [
            (0, LEVEL_HEIGHT - 40, SCREEN_WIDTH, 40),
            (110, 2160, 150, 20),
            (350, 2060, 150, 20),
            (560, 1970, 150, 20),
            (150, 1880, 170, 20),
            (390, 1780, 160, 20),
            (620, 1690, 120, 20),
            (320, 1590, 150, 20),
            (100, 1490, 140, 20),
            (520, 1390, 170, 20),
            (240, 1290, 130, 20),
            (450, 1190, 150, 20),
            (130, 1090, 150, 20),
            (350, 990, 140, 20),
            (570, 890, 150, 20),
            (180, 790, 150, 20),
            (420, 690, 150, 20),
            (110, 590, 150, 20),
            (330, 500, 140, 20),
            (560, 400, 150, 20),
            (300, 280, 200, 20),
        ]
        moving_2 = [
            {"rect": (250, 1960, 110, 18), "end": (250, 1810), "speed": 2.4},
            {"rect": (470, 1460, 110, 18), "end": (620, 1460), "speed": 2.5},
            {"rect": (190, 845, 100, 18), "end": (340, 845), "speed": 2.2},
        ]
        enemies_2 = [(390, 2030), (170, 1850), (470, 1160), (580, 370)]
        coins_2 = [
            (185, 2125), (420, 2025), (620, 1935), (240, 1845), (680, 1655),
            (170, 1455), (560, 1355), (295, 1255), (490, 1155), (200, 1055),
            (610, 855), (460, 655), (390, 245),
        ]
        gems_2 = [(130, 1540), (570, 530)]
        levels.append(
            LevelData(
                height=LEVEL_HEIGHT,
                player_start=(70, LEVEL_HEIGHT - 100),
                platforms=base_platforms_2,
                moving_platforms=moving_2,
                enemies=enemies_2,
                coins=coins_2,
                gems=gems_2,
                portal_pos=(360, 180),
            )
        )

        base_platforms_3 = [
            (0, LEVEL_HEIGHT - 40, SCREEN_WIDTH, 40),
            (120, 2160, 160, 20),
            (370, 2070, 150, 20),
            (600, 1980, 120, 20),
            (180, 1890, 140, 20),
            (470, 1800, 150, 20),
            (100, 1710, 120, 20),
            (320, 1620, 140, 20),
            (560, 1520, 140, 20),
            (140, 1420, 140, 20),
            (380, 1320, 150, 20),
            (620, 1220, 110, 20),
            (190, 1130, 130, 20),
            (440, 1030, 140, 20),
            (130, 930, 120, 20),
            (330, 830, 140, 20),
            (570, 730, 120, 20),
            (220, 620, 130, 20),
            (440, 520, 120, 20),
            (110, 420, 120, 20),
            (280, 300, 240, 20),
            (120, 200, 560, 24),
        ]
        moving_3 = [
            {"rect": (250, 1980, 110, 18), "end": (430, 1980), "speed": 2.8},
            {"rect": (520, 1560, 110, 18), "end": (520, 1390), "speed": 2.4},
            {"rect": (160, 1180, 100, 18), "end": (320, 1180), "speed": 2.5},
            {"rect": (460, 860, 100, 18), "end": (600, 860), "speed": 2.8},
        ]
        enemies_3 = [(390, 2040), (210, 1860), (130, 1680), (470, 1000), (240, 590)]
        coins_3 = [
            (200, 2125), (440, 2035), (630, 1945), (240, 1855), (530, 1765),
            (165, 1385), (450, 1285), (660, 1185), (240, 1095), (505, 995),
            (390, 795), (610, 695), (285, 585), (485, 485), (400, 255),
        ]
        gems_3 = [(630, 1460), (180, 710)]
        levels.append(
            LevelData(
                height=LEVEL_HEIGHT,
                player_start=(70, LEVEL_HEIGHT - 100),
                platforms=base_platforms_3,
                moving_platforms=moving_3,
                enemies=enemies_3,
                coins=coins_3,
                gems=gems_3,
                boss_arena={"x": 350, "y": 120, "left": 120, "right": 680},
            )
        )

        return levels

    def restart(self, full_reset: bool = False):
        if full_reset:
            self.level_index = 0
            self.score = 0
            self.combo_count = 0
            self.combo_timer = 0
            self.screen_shake = 0
            self.particles.clear()
            self.floating_texts.clear()

        self.current_level = self.levels[self.level_index]
        self.camera = Camera(SCREEN_WIDTH, self.current_level.height)
        self.all_sprites = pygame.sprite.Group()
        self.player_group = pygame.sprite.GroupSingle()
        self.platforms = pygame.sprite.Group()
        self.enemies = pygame.sprite.Group()
        self.collectibles = pygame.sprite.Group()
        self.gems = pygame.sprite.Group()
        self.portals = pygame.sprite.Group()
        self.projectiles = pygame.sprite.Group()
        self.boss_group = pygame.sprite.GroupSingle()
        self.player = getattr(self, "player", None)

        if full_reset or self.player is None:
            self.player = Player(*self.current_level.player_start)
            self.player.health = 3
            self.player.coins = 0
            self.player.shields = 0
        else:
            self.player.respawn(self.current_level.player_start)

        self.player_group.add(self.player)
        self.all_sprites.add(self.player)

        for rect in self.current_level.platforms:
            platform = Platform(*rect)
            self.platforms.add(platform)
            self.all_sprites.add(platform)

        for moving in self.current_level.moving_platforms:
            platform = MovingPlatform(*moving["rect"], *moving["end"], moving["speed"])
            self.platforms.add(platform)
            self.all_sprites.add(platform)

        for enemy_pos in self.current_level.enemies:
            enemy = Enemy(*enemy_pos)
            self.enemies.add(enemy)
            self.all_sprites.add(enemy)

        for coin_pos in self.current_level.coins:
            coin = Coin(*coin_pos)
            self.collectibles.add(coin)
            self.all_sprites.add(coin)

        for gem_pos in self.current_level.gems:
            gem = Gem(*gem_pos)
            self.gems.add(gem)
            self.all_sprites.add(gem)

        if self.current_level.portal_pos:
            portal = Portal(*self.current_level.portal_pos)
            self.portals.add(portal)
            self.all_sprites.add(portal)

        if self.current_level.boss_arena:
            arena = self.current_level.boss_arena
            boss = Boss(arena["x"], arena["y"], arena["left"], arena["right"])
            self.boss_group.add(boss)
            self.all_sprites.add(boss)

    def next_level(self):
        self.level_index += 1
        if self.level_index >= len(self.levels):
            self.state = "win"
            return

        self.restart(full_reset=False)

    def draw_background(self):
        for y in range(SCREEN_HEIGHT):
            blend = y / SCREEN_HEIGHT
            color = (
                int(BACKGROUND_TOP[0] + (BACKGROUND_BOTTOM[0] - BACKGROUND_TOP[0]) * blend),
                int(BACKGROUND_TOP[1] + (BACKGROUND_BOTTOM[1] - BACKGROUND_TOP[1]) * blend),
                int(BACKGROUND_TOP[2] + (BACKGROUND_BOTTOM[2] - BACKGROUND_TOP[2]) * blend),
            )
            pygame.draw.line(self.screen, color, (0, y), (SCREEN_WIDTH, y))

        for star_x, star_y, radius in ((90, 70, 2), (220, 120, 2), (670, 80, 3), (740, 150, 2), (510, 55, 2)):
            pygame.draw.circle(self.screen, (255, 255, 255), (star_x, star_y), radius)

    def spawn_particles(
        self,
        position: tuple[int, int],
        color: tuple[int, int, int],
        amount: int,
        speed: float,
        life: int,
        radius: int,
        gravity: float = 0.0,
    ):
        for _ in range(amount):
            angle = random.uniform(0, math.tau)
            magnitude = random.uniform(speed * 0.45, speed)
            velocity = pygame.Vector2(math.cos(angle) * magnitude, math.sin(angle) * magnitude)
            self.particles.append(
                Particle(
                    position=pygame.Vector2(position),
                    velocity=velocity,
                    color=color,
                    life=life,
                    max_life=life,
                    radius=radius,
                    gravity=gravity,
                )
            )

    def add_floating_text(self, text: str, position: tuple[int, int], color=(255, 255, 255), life: int = 55):
        self.floating_texts.append(
            FloatingText(
                text=text,
                position=pygame.Vector2(position),
                velocity=pygame.Vector2(0, -0.7),
                color=color,
                life=life,
                max_life=life,
            )
        )

    def update_effects(self):
        for particle in list(self.particles):
            particle.life -= 1
            if particle.life <= 0:
                self.particles.remove(particle)
                continue
            particle.velocity.y += particle.gravity
            particle.position += particle.velocity

        for text in list(self.floating_texts):
            text.life -= 1
            if text.life <= 0:
                self.floating_texts.remove(text)
                continue
            text.position += text.velocity

        self.screen_shake = max(0, self.screen_shake - 1)

    def draw_text_center(self, text: str, font: pygame.font.Font, color: tuple[int, int, int], y: int):
        surface = font.render(text, True, color)
        rect = surface.get_rect(center=(SCREEN_WIDTH // 2, y))
        self.screen.blit(surface, rect)

    def draw_hearts(self):
        for index in range(self.player.health):
            heart_x = 28 + index * 34
            heart_y = 28
            pygame.draw.circle(self.screen, (220, 45, 60), (heart_x, heart_y), 9)
            pygame.draw.circle(self.screen, (220, 45, 60), (heart_x + 12, heart_y), 9)
            points = [(heart_x - 10, heart_y + 5), (heart_x + 22, heart_y + 5), (heart_x + 6, heart_y + 24)]
            pygame.draw.polygon(self.screen, (220, 45, 60), points)

        for index in range(self.player.shields):
            x = 26 + index * 26
            y = 70
            points = [(x + 10, y), (x + 18, y + 10), (x + 10, y + 20), (x + 2, y + 10)]
            pygame.draw.polygon(self.screen, (180, 250, 255), points)
            inner = [(x + 10, y + 4), (x + 14, y + 10), (x + 10, y + 16), (x + 6, y + 10)]
            pygame.draw.polygon(self.screen, GEM_COLOR, inner)

    def draw_coin_count(self):
        label = self.ui_font.render(f"Coins: {self.player.coins}", True, (255, 245, 170))
        rect = label.get_rect(topright=(SCREEN_WIDTH - 20, 20))
        self.screen.blit(label, rect)

    def draw_score(self):
        score_label = self.small_font.render(f"Score: {self.score}", True, (240, 240, 255))
        self.screen.blit(score_label, (20, 92))

        if self.combo_count > 1 and self.combo_timer > 0:
            combo_label = self.small_font.render(f"Combo x{self.combo_count}", True, (255, 220, 130))
            self.screen.blit(combo_label, (20, 116))

    def draw_dash_meter(self):
        meter_rect = pygame.Rect(SCREEN_WIDTH - 170, 54, 140, 14)
        pygame.draw.rect(self.screen, (70, 70, 85), meter_rect, border_radius=7)
        cooldown_pct = 1 - min(1.0, self.player.dash_cooldown / DASH_COOLDOWN_FRAMES)
        fill_width = int(meter_rect.width * cooldown_pct)
        if fill_width > 0:
            pygame.draw.rect(self.screen, (95, 210, 255), (meter_rect.x, meter_rect.y, fill_width, meter_rect.height), border_radius=7)
        pygame.draw.rect(self.screen, (230, 230, 240), meter_rect, width=1, border_radius=7)
        label = self.small_font.render("Dash", True, (220, 240, 255))
        self.screen.blit(label, (meter_rect.x - 45, meter_rect.y - 4))

    def draw_boss_health(self):
        boss = self.boss_group.sprite
        if not boss:
            return

        bar_rect = pygame.Rect(220, 18, 360, 20)
        fill_width = int(bar_rect.width * (boss.health / boss.max_health))
        pygame.draw.rect(self.screen, (70, 70, 70), bar_rect, border_radius=8)
        pygame.draw.rect(self.screen, (255, 140, 40), (bar_rect.x, bar_rect.y, fill_width, bar_rect.height), border_radius=8)
        pygame.draw.rect(self.screen, (255, 255, 255), bar_rect, width=2, border_radius=8)
        label = self.small_font.render("Boss", True, (255, 255, 255))
        self.screen.blit(label, (bar_rect.x - 48, bar_rect.y - 2))

    def handle_collisions(self):
        collected = pygame.sprite.spritecollide(self.player, self.collectibles, dokill=True)
        self.player.coins += len(collected)
        if collected:
            self.score += len(collected) * 25
            self.spawn_particles(self.player.rect.center, COIN_COLOR, 8, 2.6, 24, 3)

        picked_gems = pygame.sprite.spritecollide(self.player, self.gems, dokill=True)
        if picked_gems:
            self.player.shields = min(3, self.player.shields + len(picked_gems))
            self.score += 40 * len(picked_gems)
            self.spawn_particles(self.player.rect.center, GEM_COLOR, 12, 2.8, 28, 3)
            self.add_floating_text("Shield +1", self.player.rect.midtop, (180, 250, 255), life=48)

        for enemy in list(self.enemies):
            if self.player.rect.colliderect(enemy.rect):
                stomp = self.player.velocity.y > 0 and self.player.prev_rect.bottom <= enemy.rect.top + 10
                if stomp:
                    enemy.kill()
                    self.player.bounce()
                    self.combo_count += 1
                    self.combo_timer = 120
                    points = 100 * self.combo_count
                    self.score += points
                    self.spawn_particles(enemy.rect.center, (255, 110, 110), 14, 3.2, 30, 3, gravity=0.05)
                    self.add_floating_text(f"+{points}", enemy.rect.midtop, (255, 210, 160), life=50)
                else:
                    self.combo_count = 0
                    self.combo_timer = 0
                    defeated = self.player.take_damage()
                    self.screen_shake = 12
                    self.spawn_particles(self.player.rect.center, (255, 90, 90), 16, 3.0, 28, 3, gravity=0.06)
                    if defeated:
                        self.state = "game_over"

        for projectile in list(self.projectiles):
            if self.player.rect.colliderect(projectile.rect):
                projectile.kill()
                self.combo_count = 0
                self.combo_timer = 0
                defeated = self.player.take_damage()
                self.screen_shake = 10
                self.spawn_particles(self.player.rect.center, (255, 100, 100), 10, 2.4, 24, 2, gravity=0.05)
                if defeated:
                    self.state = "game_over"

        boss = self.boss_group.sprite
        if boss and self.player.rect.colliderect(boss.rect):
            stomp = self.player.velocity.y > 0 and self.player.prev_rect.bottom <= boss.rect.top + 12
            if stomp and boss.stomp_cooldown == 0:
                defeated = boss.take_hit()
                self.player.bounce()
                self.score += 250
                self.screen_shake = 8
                self.spawn_particles(boss.rect.center, (255, 170, 100), 18, 3.0, 34, 4, gravity=0.05)
                self.add_floating_text("Boss hit!", boss.rect.midtop, (255, 210, 120), life=45)
                if defeated:
                    boss.kill()
                    self.score += 1200
                    self.state = "win"
            else:
                self.combo_count = 0
                self.combo_timer = 0
                defeated = self.player.take_damage()
                self.screen_shake = 12
                if defeated:
                    self.state = "game_over"

        if self.portals and pygame.sprite.spritecollideany(self.player, self.portals):
            self.next_level()

    def update_game(self):
        pressed_keys = pygame.key.get_pressed()

        if self.combo_timer > 0:
            self.combo_timer -= 1
            if self.combo_timer == 0:
                self.combo_count = 0

        for platform in self.platforms:
            platform.update(1.0)

        for coin in self.collectibles:
            coin.update(1.0)

        for gem in self.gems:
            gem.update(1.0)

        for portal in self.portals:
            portal.update(1.0)

        for enemy in self.enemies:
            enemy.update(1.0, self.platforms)

        boss = self.boss_group.sprite
        if boss:
            boss.update(1.0, self.projectiles)

        for projectile in list(self.projectiles):
            projectile.update(1.0)
            if projectile.rect.top > self.current_level.height + 40:
                projectile.kill()

        self.player.update(1.0, pressed_keys, self.platforms)

        if self.player.dash_timer > 0:
            self.spawn_particles(self.player.rect.center, (140, 220, 255), 2, 1.3, 12, 2)

        self.player.rect.x = max(0, min(self.player.rect.x, SCREEN_WIDTH - self.player.rect.width))
        self.player.position.x = self.player.rect.x
        self.handle_collisions()

        if self.player.rect.top > self.current_level.height + 100:
            defeated = self.player.take_damage()
            self.screen_shake = 15
            if defeated:
                self.state = "game_over"
            else:
                self.player.respawn(self.current_level.player_start)

        self.camera.update(self.player)
        self.update_effects()

    def draw_world(self):
        self.draw_background()

        shake_x = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0
        shake_y = random.randint(-self.screen_shake, self.screen_shake) if self.screen_shake > 0 else 0
        camera_y = self.camera.y
        self.camera.y += shake_y

        visible_entities = [sprite for sprite in self.all_sprites if -120 <= sprite.rect.bottom - self.camera.y <= SCREEN_HEIGHT + 120]
        for sprite in sorted(visible_entities, key=lambda item: item.rect.centery):
            sprite.draw(self.screen, self.camera)

        for projectile in self.projectiles:
            projectile.draw(self.screen, self.camera)

        for particle in self.particles:
            alpha = max(40, int(255 * (particle.life / particle.max_life)))
            color = (*particle.color, alpha)
            temp = pygame.Surface((particle.radius * 2 + 2, particle.radius * 2 + 2), pygame.SRCALPHA)
            pygame.draw.circle(temp, color, (particle.radius + 1, particle.radius + 1), particle.radius)
            self.screen.blit(temp, (int(particle.position.x - particle.radius), int(particle.position.y - particle.radius - self.camera.y)))

        for text in self.floating_texts:
            alpha = max(50, int(255 * (text.life / text.max_life)))
            label = self.small_font.render(text.text, True, text.color)
            label.set_alpha(alpha)
            self.screen.blit(label, (int(text.position.x), int(text.position.y - self.camera.y)))

        self.camera.y = camera_y

        self.draw_hearts()
        self.draw_coin_count()
        self.draw_dash_meter()
        self.draw_score()
        if self.level_index == 2 and self.boss_group.sprite:
            self.draw_boss_health()

        level_label = self.small_font.render(f"Level {self.level_index + 1}", True, (240, 240, 255))
        self.screen.blit(level_label, (20, 58))

    def draw_start_screen(self):
        self.draw_background()
        self.draw_text_center("ASCENT", self.title_font, (255, 255, 255), 220)
        self.draw_text_center("Climb. Survive. Reach the summit.", self.large_font, (220, 230, 255), 290)
        self.draw_text_center("Press ENTER to start", self.ui_font, (255, 245, 170), 365)
        self.draw_text_center("Space: jump/double jump   Shift: dash", self.small_font, (205, 220, 255), 410)

    def draw_game_over_screen(self):
        self.draw_background()
        self.draw_text_center("GAME OVER", self.title_font, (255, 110, 110), 240)
        self.draw_text_center("Press R to restart", self.ui_font, (255, 255, 255), 340)
        self.draw_text_center(f"Coins collected: {self.player.coins}", self.ui_font, (255, 245, 170), 390)

    def draw_win_screen(self):
        self.draw_background()
        self.draw_text_center("YOU WIN!", self.title_font, (255, 255, 255), 230)
        self.draw_text_center(f"Coins collected: {self.player.coins}", self.large_font, (255, 245, 170), 320)
        self.draw_text_center(f"Final score: {self.score}", self.ui_font, (200, 240, 255), 365)
        self.draw_text_center("Press R to play again", self.ui_font, (255, 255, 255), 410)

    def handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
            elif event.type == pygame.KEYDOWN:
                if self.state == "start" and event.key == pygame.K_RETURN:
                    self.state = "playing"
                    self.restart(full_reset=True)
                elif self.state in {"game_over", "win"} and event.key == pygame.K_r:
                    self.state = "playing"
                    self.restart(full_reset=True)
                elif self.state == "playing" and event.key == pygame.K_SPACE:
                    self.player.request_jump()
                elif self.state == "playing" and event.key in (pygame.K_LSHIFT, pygame.K_RSHIFT):
                    self.player.request_dash()

    async def run(self):
        while self.running:
            self.clock.tick(FPS)
            self.handle_events()

            if self.state == "playing":
                self.update_game()
                self.draw_world()
            elif self.state == "start":
                self.draw_start_screen()
            elif self.state == "game_over":
                self.draw_game_over_screen()
            elif self.state == "win":
                self.draw_win_screen()

            pygame.display.flip()
            await asyncio.sleep(0)

        pygame.quit()


if __name__ == "__main__":
    asyncio.run(Game().run())