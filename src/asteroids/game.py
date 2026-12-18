import asyncio
import random

import pygame
from pygame import Surface

from asteroids.assets import load_assets
from asteroids.constants import (
    ASTEROID_ACC_ADJUSTMENT,
    ASTEROID_ACC_MULTIPLIER,
    ASTEROID_SPAWN_MIN_COUNT,
    ASTEROID_SPAWN_MIN_DISTANCE,
    ASTEROID_VELOCITY_ADJUSTMENT,
    ASTEROID_VELOCITY_MULTIPLIER,
    DEBRIS_SCROLL_SPEED,
    FPS,
    HEIGHT,
    INITIAL_LIVES,
    INITIAL_SCORE,
    MAX_STEPS_PER_FRAME,
    ROCK_SPAWN_INTERVAL_FRAMES,
    SOUNDTRACK_FADE_IN_TIME,
    SOUNDTRACK_FADE_OUT_TIME,
    STEP_JITTER_MS,
    STEP_MS,
    WIDTH,
)
from asteroids.entities.ship import Ship
from asteroids.entities.sprite import Sprite
from asteroids.utils import wrapped_dist


class AsteroidsGame:
    def __init__(self):
        pygame.init()
        self.screen: Surface = pygame.display.set_mode((WIDTH, HEIGHT), 0, 32)
        self.assets = load_assets()
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("arial", 22)

        # Game state variables
        self.score = INITIAL_SCORE
        self.lives = INITIAL_LIVES
        self.time = 0
        self.started = False
        self.frames_since_spawn = 0
        self.unsimulated_ms = 0.0

        # Display timers
        self.time = 0
        self.wtime = 0

        pygame.mixer.music.load(self.assets.soundtrack_path)

        ship_position = [int(WIDTH * 0.5), int(HEIGHT * 0.5)]
        ship_velocity = [0.0, 0.0]
        ship_angle = 0

        # Initialize ship and groups
        self.my_ship = Ship(
            ship_position,
            ship_velocity,
            ship_angle,
            self.assets.ship_image_inactive,
            self.assets.ship_image_active,
            self.assets.ship_info,
        )
        self.rock_group: set[Sprite] = set()
        self.missile_group: set[Sprite] = set()
        self.explosion_group: set[Sprite] = set()

    def handle_keydown(self, event):
        if event.key == pygame.K_LEFT:
            self.my_ship.decrement_angle_vel()
        elif event.key == pygame.K_RIGHT:
            self.my_ship.increment_angle_vel()
        elif event.key == pygame.K_UP:
            self.my_ship.set_thrust(True, self.assets.ship_thrust_sound)
        elif event.key == pygame.K_SPACE:
            missile_details = self.my_ship.shoot(self.assets.missile_info)
            self.missile_group.add(
                Sprite(
                    missile_details.position,
                    missile_details.velocity,
                    missile_details.angle,
                    missile_details.angle_velocity,
                    self.assets.missile_image,
                    self.assets.missile_info,
                    self.assets.missile_sound,
                )
            )

    def handle_keyup(self, event):
        if event.key == pygame.K_LEFT:
            self.my_ship.increment_angle_vel()
        elif event.key == pygame.K_RIGHT:
            self.my_ship.decrement_angle_vel()
        elif event.key == pygame.K_UP:
            self.my_ship.set_thrust(False, self.assets.ship_thrust_sound)

    def handle_mouseclick(self, pos):
        if not self.started:
            center = [WIDTH / 2, HEIGHT / 2]
            size = self.assets.splash_info.get_size()
            inwidth = (center[0] - size[0] / 2) < pos[0] < (center[0] + size[0] / 2)
            inheight = (center[1] - size[1] / 2) < pos[1] < (center[1] + size[1] / 2)
            if inwidth and inheight:
                self.started = True
                self.lives = INITIAL_LIVES
                self.score = INITIAL_SCORE
                pygame.mixer.music.play(loops=-1, fade_ms=SOUNDTRACK_FADE_IN_TIME)
                self.frames_since_spawn = 0

    def advance(self, elapsed_ms: float):
        """Run as many fixed steps as the elapsed time covers."""
        if abs(elapsed_ms - STEP_MS) <= STEP_JITTER_MS:
            elapsed_ms = STEP_MS
        self.unsimulated_ms = min(self.unsimulated_ms + elapsed_ms, STEP_MS * MAX_STEPS_PER_FRAME)
        # The small allowance covers floating point error.
        while self.unsimulated_ms >= STEP_MS - 1e-6:
            self.update()
            self.unsimulated_ms -= STEP_MS

    def update(self):
        """Move the game forward by one step."""
        self.time += 1
        # Update display offset for debris based on time and width
        self.wtime = (self.time * DEBRIS_SCROLL_SPEED) % WIDTH

        self.update_sprite_group(self.rock_group)
        self.update_sprite_group(self.missile_group)
        self.update_sprite_group(self.explosion_group)
        self.my_ship.update()

        if self.group_collide(self.rock_group, self.my_ship):
            self.lives -= 1

        if self.lives == 0 and self.started:
            self.started = False
            self.rock_group = set()
            pygame.mixer.music.fadeout(SOUNDTRACK_FADE_OUT_TIME)

        self.score += self.rock_missile_group_collide()

        # pygame.time.set_timer is not available in the browser, so count frames.
        if self.started:
            self.frames_since_spawn += 1
            if self.frames_since_spawn >= ROCK_SPAWN_INTERVAL_FRAMES:
                self.frames_since_spawn = 0
                self.asteroid_spawner()

    def draw(self):

        self.screen.blit(self.assets.nebula_image, (0, 0))
        self.screen.blit(self.assets.debris_image, (self.wtime - WIDTH, 0))  # Debris offset image
        self.screen.blit(self.assets.debris_image, (self.wtime, 0))  # Debris image

        self.screen.blit(self.font.render("Lives", True, (255, 255, 255)), (50, 50))
        self.screen.blit(self.font.render("Score", True, (255, 255, 255)), (680, 50))
        self.screen.blit(self.font.render(str(self.lives), True, (255, 255, 255)), (50, 80))
        self.screen.blit(self.font.render(str(self.score), True, (255, 255, 255)), (680, 80))

        self.blit_wrapped(*self.my_ship.draw())

        self.draw_sprite_group(self.rock_group)
        self.draw_sprite_group(self.missile_group)
        self.draw_sprite_group(self.explosion_group)

        if not self.started:
            self.screen.blit(
                self.assets.splash_image,
                (
                    (WIDTH - self.assets.splash_info.get_size()[0]) * 0.5,
                    (HEIGHT - self.assets.splash_info.get_size()[1]) * 0.5,
                ),
            )

    def draw_sprite_group(self, group: set[Sprite]):
        for sprite in group:
            self.blit_wrapped(*sprite.draw())

    def blit_wrapped(self, image: Surface, pos):
        """Draw an image, repeating the part that crosses an edge on the opposite side."""
        width, height = image.get_size()
        for x in (pos[0] - WIDTH, pos[0], pos[0] + WIDTH):
            for y in (pos[1] - HEIGHT, pos[1], pos[1] + HEIGHT):
                if -width < x < WIDTH and -height < y < HEIGHT:
                    self.screen.blit(image, (x, y))

    def update_sprite_group(self, group: set[Sprite]):
        for sprite in group.copy():
            if sprite.update():
                group.discard(sprite)

    def asteroid_spawner(self):
        if len(self.rock_group) <= ASTEROID_SPAWN_MIN_COUNT:
            rock_pos = [random.randrange(0, WIDTH), random.randrange(0, HEIGHT)]
            rock_vel = [
                random.random() * ASTEROID_VELOCITY_MULTIPLIER - ASTEROID_VELOCITY_ADJUSTMENT,
                random.random() * ASTEROID_VELOCITY_MULTIPLIER - ASTEROID_VELOCITY_ADJUSTMENT,
            ]
            rock_acc_vel = random.random() * ASTEROID_ACC_MULTIPLIER - ASTEROID_ACC_ADJUSTMENT
            new_rock = Sprite(
                rock_pos,
                rock_vel,
                0,
                rock_acc_vel,
                self.assets.asteroid_image.subsurface(
                    (0, 0, *self.assets.asteroid_image.get_size())
                ),
                self.assets.asteroid_info,
            )
            distance = wrapped_dist(new_rock.pos_center, self.my_ship.pos_center)
            if distance > ASTEROID_SPAWN_MIN_DISTANCE:
                self.rock_group.add(new_rock)

    def group_collide(self, group: set[Sprite], other_object: Sprite):
        for obj in set(group):
            if obj.collide(other_object):
                group.discard(obj)
                centered_explosion_pos = [
                    other_object.pos_center[0] - self.assets.explosion_info.get_center()[0],
                    other_object.pos_center[1] - self.assets.explosion_info.get_center()[1],
                ]
                self.explosion_group.add(
                    Sprite(
                        centered_explosion_pos,
                        other_object.vel,
                        0,
                        0,
                        self.assets.explosion_image,
                        self.assets.explosion_info,
                        self.assets.explosion_sound,
                    )
                )
                return True
        return False

    def rock_missile_group_collide(self):
        collisions_count = 0
        for rock in set(self.rock_group):
            if self.group_collide(self.missile_group, rock):
                self.rock_group.discard(rock)
                collisions_count += 1
        return collisions_count

    async def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    exit()
                elif event.type == pygame.KEYDOWN:
                    self.handle_keydown(event)
                elif event.type == pygame.KEYUP:
                    self.handle_keyup(event)
                elif event.type == pygame.MOUSEBUTTONUP:
                    pos = pygame.mouse.get_pos()
                    self.handle_mouseclick(pos)

            self.advance(self.clock.tick(FPS))
            self.draw()
            pygame.display.update()

            await asyncio.sleep(0)
