import asyncio
import math
import random
from enum import Enum, auto

import pygame
from pygame import Surface

from asteroids.assets import load_assets
from asteroids.constants import (
    ASTEROID_MAX_SPEED,
    ASTEROID_MAX_SPIN,
    ASTEROID_MIN_SPEED,
    ASTEROID_SPAWN_MIN_DISTANCE,
    BLINK_STEPS,
    DEBRIS_SCROLL_SPEED,
    EXTRA_LIFE_CUE_STEPS,
    EXTRA_LIFE_SCORE,
    FPS,
    GAME_TITLE,
    HEIGHT,
    HUD_MARGIN_X,
    HUD_MARGIN_Y,
    INITIAL_LIVES,
    INITIAL_SCORE,
    INVULNERABLE_STEPS,
    LEVEL_BANNER_STEPS,
    MAX_STEPS_PER_FRAME,
    SHIELD_FROM_LEVEL,
    SHIELD_HIT_COST,
    SHIELD_HIT_GRACE,
    SHIELD_MAX_CHARGE,
    SHIELD_MIN_CHARGE,
    SHIELD_RADIUS,
    SHIELD_RECHARGE,
    SHIP_NAMES,
    SOUNDTRACK_FADE_IN_TIME,
    SOUNDTRACK_FADE_OUT_TIME,
    SPLASH_SIZE,
    START_PROMPT,
    START_PROMPT_TOUCH,
    STEP_JITTER_MS,
    STEP_MS,
    TOUCH_TAP_DISTANCE,
    WIDTH,
)
from asteroids.dev import DevOptions, clamp_level
from asteroids.entities.asteroid import Asteroid
from asteroids.entities.ship import Ship
from asteroids.entities.sprite import Sprite
from asteroids.levels import BREAKS_INTO, LARGE, SIZES, AsteroidSize, level
from asteroids.scores import INITIALS_LENGTH, Entry, Scoreboard, default_storage
from asteroids.touch import Action, TouchPad, is_touch_device
from asteroids.touch_view import make_button_images
from asteroids.utils import dist, wrapped_dist

PAUSE_KEYS = (pygame.K_p, pygame.K_ESCAPE)
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
QUIT_RUN_KEY = pygame.K_q  # Only while paused.
MUTE_KEY = pygame.K_m
TOUCH_KEY = pygame.K_t  # Shows or hides the touch controls.
# The keys that the touch buttons stand in for.
TOUCH_KEYS = {
    Action.LEFT: pygame.K_LEFT,
    Action.RIGHT: pygame.K_RIGHT,
    Action.THRUST: pygame.K_UP,
    Action.SHIELD: pygame.K_DOWN,
}
WHITE = (255, 255, 255)
HIGHLIGHT = (255, 215, 80)
CYAN = (0, 224, 255)
TITLE_COLOR = (236, 250, 255)


class State(Enum):
    TITLE = auto()
    PLAYING = auto()
    PAUSED = auto()
    GAME_OVER = auto()


class AsteroidsGame:
    def __init__(self, scoreboard: Scoreboard | None = None, dev: DevOptions | None = None):
        pygame.init()
        self.dev = dev or DevOptions()
        self.first_level = self.dev.start_level
        self.invincible = False
        self.muted = False
        self.screen: Surface = pygame.display.set_mode((WIDTH, HEIGHT), 0, 32)
        # On the web this becomes the browser tab's title. Without it, it says "pygame window".
        pygame.display.set_caption(GAME_TITLE.title())
        self.assets = load_assets()
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(self.assets.font_path, 18)
        self.large_font = pygame.font.Font(self.assets.font_path, 44)
        self.label_font = pygame.font.Font(self.assets.font_path, 22)
        self.small_font = pygame.font.Font(self.assets.font_path, 13)
        self.shade = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        self.shade.fill((0, 0, 0, 150))
        self.splash_rect = pygame.Rect((0, 0), SPLASH_SIZE)
        self.splash_rect.center = (WIDTH // 2, HEIGHT // 2)
        # The touch controls appear on a touch screen, or after the first touch anywhere else.
        self.touch_enabled = self.dev.touch or is_touch_device()
        self.pad = TouchPad()
        self.button_images = make_button_images(self.pad.buttons)
        # Where each finger that went down outside the play controls started, to tell taps apart.
        self.taps: dict[int, tuple[State, tuple[float, float]]] = {}
        # Tap targets: the ship arrows on the title screen, and quitting from the pause screen.
        row = HEIGHT // 2 + 60
        self.previous_ship_rect = pygame.Rect(0, 0, 150, 56)
        self.previous_ship_rect.center = (WIDTH // 2 - 110, row)
        self.next_ship_rect = self.previous_ship_rect.copy()
        self.next_ship_rect.center = (WIDTH // 2 + 110, row)
        self.quit_rect = pygame.Rect(0, 0, 360, 48)
        self.quit_rect.center = (WIDTH // 2, 290)
        self.splash_panel = self.make_splash_panel()
        self.ship_name = SHIP_NAMES[0]
        self.shield_image = self.make_shield_image()

        # Game state variables
        self.state = State.TITLE
        self.held_keys: set[int] = set()
        self.time = 0
        self.wtime = 0
        self.unsimulated_ms = 0.0

        pygame.mixer.music.load(self.assets.soundtrack_path)
        self.scoreboard = scoreboard or Scoreboard(default_storage())
        # The high score just set, while its initials are being typed.
        self.new_entry: Entry | None = None
        self.last_entry: Entry | None = None
        self.reset()

    def play(self, name: str):
        self.assets.sounds[name].play()

    def reset(self):
        """Put the ship, sprites and counters back to how a new game starts."""
        self.score = INITIAL_SCORE
        self.lives = INITIAL_LIVES
        self.next_extra_life_score = EXTRA_LIFE_SCORE
        self.extra_life_cue_steps = 0
        self.extra_lives_awarded = 0
        self.level = level(1)
        self.sync_shield_button()
        self.banner_steps = 0
        self.cleared_bonus = 0
        self.invulnerable_steps = 0
        self.shield_charge = SHIELD_MAX_CHARGE
        self.shield_up = False
        self.shield_spent = False
        self.my_ship = self.make_ship()
        self.rock_group: set[Asteroid] = set()
        self.missile_group: set[Sprite] = set()
        self.explosion_group: set[Sprite] = set()

    def make_ship(self) -> Ship:
        images = self.assets.ship_skins[self.ship_name]
        return Ship(
            [int(WIDTH * 0.5), int(HEIGHT * 0.5)],
            [0.0, 0.0],
            0,
            images.idle,
            images.thrust,
            self.assets.ship_info,
        )

    def choose_ship(self, step: int):
        """Move forwards or backwards through the ship designs."""
        index = SHIP_NAMES.index(self.ship_name)
        self.ship_name = SHIP_NAMES[(index + step) % len(SHIP_NAMES)]
        self.my_ship = self.make_ship()
        self.play("menu_move")

    def start_game(self):
        self.reset()
        self.new_entry = self.last_entry = None
        self.state = State.PLAYING
        self.start_level(self.first_level)
        pygame.mixer.music.play(loops=-1, fade_ms=SOUNDTRACK_FADE_IN_TIME)

    def start_level(self, number: int, bonus: int = 0):
        """Show the level banner. Its asteroids appear when the banner goes away."""
        self.level = level(number)
        self.sync_shield_button()
        self.banner_steps = LEVEL_BANNER_STEPS
        # Given only when the previous level was actually cleared.
        self.cleared_bonus = bonus
        self.play("level_clear" if bonus else "level_start")

    def handle_dev_key(self, key: int):
        """
        On the title screen, Up and Down pick the starting level. During play, N and B
        jump forwards and back a level, and I stops the ship being hit.
        """
        if self.state is State.TITLE and key in (pygame.K_UP, pygame.K_DOWN):
            self.first_level = clamp_level(self.first_level + (1 if key == pygame.K_UP else -1))
            self.play("menu_move")
        elif self.state is State.PLAYING and key in (pygame.K_n, pygame.K_b):
            self.rock_group.clear()
            self.missile_group.clear()
            self.start_level(clamp_level(self.level.number + (1 if key == pygame.K_n else -1)))
        elif self.state is State.PLAYING and key == pygame.K_i:
            self.invincible = not self.invincible

    def spawn_wave(self):
        for _ in range(self.level.asteroids):
            self.rock_group.add(self.make_asteroid(self.random_safe_position(), LARGE))

    def random_safe_position(self):
        """A random point away from the ship."""
        while True:
            point = (random.uniform(0, WIDTH), random.uniform(0, HEIGHT))
            if wrapped_dist(point, self.my_ship.pos_center) >= ASTEROID_SPAWN_MIN_DISTANCE:
                return point

    def make_asteroid(self, center, size: AsteroidSize, direction: float | None = None):
        if direction is None:
            direction = random.uniform(0, math.tau)
        speed = random.uniform(ASTEROID_MIN_SPEED, ASTEROID_MAX_SPEED)
        speed *= size.speed * self.level.speed
        return Asteroid(
            center,
            [math.cos(direction) * speed, math.sin(direction) * speed],
            random.uniform(-ASTEROID_MAX_SPIN, ASTEROID_MAX_SPIN),
            size,
            self.assets.asteroid_images[size],
            self.assets.asteroid_infos[size],
        )

    def break_asteroid(self, rock: Asteroid):
        """Remove an asteroid, leaving two smaller ones if this level breaks them apart."""
        self.rock_group.discard(rock)
        smaller = BREAKS_INTO[rock.size]
        # Early levels don't break asteroids apart, or only break them once.
        if smaller is None or SIZES.index(rock.size) >= self.level.splits:
            return
        heading = math.atan2(rock.vel[1], rock.vel[0])
        # The pieces fly apart, one to each side of the old heading.
        for side in (-1, 1):
            direction = heading + side * random.uniform(math.pi / 6, math.pi / 2)
            self.rock_group.add(self.make_asteroid(rock.pos_center, smaller, direction))

    def end_game(self):
        self.state = State.GAME_OVER
        self.shield_up = False
        self.extra_life_cue_steps = 0
        self.rock_group = set()
        self.missile_group = set()
        self.my_ship.set_thrust(False, self.assets.sounds["thrust"])
        pygame.mixer.music.fadeout(SOUNDTRACK_FADE_OUT_TIME)
        # Saved straight away, so closing the game can't lose it.
        # Developer mode can skip levels, so its scores don't count.
        if not self.dev.enabled:
            entry = self.scoreboard.add(self.score, self.level.number)
            self.new_entry = self.last_entry = entry
        self.play("high_score" if self.new_entry else "game_over")

    def type_initials(self, key: int):
        entry = self.new_entry
        if entry is None:
            return
        if key in ENTER_KEYS:
            self.confirm_initials()
        elif key == pygame.K_BACKSPACE:
            entry.initials = entry.initials[:-1]
            self.play("type")
        elif pygame.K_a <= key <= pygame.K_z or pygame.K_0 <= key <= pygame.K_9:
            entry.initials = (entry.initials + chr(key).upper())[:INITIALS_LENGTH]
            self.play("type")

    def confirm_initials(self):
        self.scoreboard.save()
        self.new_entry = None
        self.play("confirm")

    def toggle_pause(self):
        if self.state is State.PLAYING:
            self.state = State.PAUSED
            pygame.mixer.pause()
            pygame.mixer.music.pause()
        elif self.state is State.PAUSED:
            self.state = State.PLAYING
            pygame.mixer.unpause()
            pygame.mixer.music.unpause()

    def quit_to_title(self):
        """Abandon the run without recording its score."""
        # Unpause first, so that nothing is left paused for the next run.
        pygame.mixer.unpause()
        pygame.mixer.stop()
        pygame.mixer.music.unpause()
        pygame.mixer.music.stop()
        self.held_keys.clear()
        self.release_touches()
        self.reset()
        self.state = State.TITLE
        self.play("confirm")

    def set_touch(self, enabled: bool):
        if enabled != self.touch_enabled:
            self.touch_enabled = enabled
            # The hint on the title panel changes.
            self.splash_panel = self.make_splash_panel()
        self.release_touches()

    def release_touches(self):
        """Forget every finger, for when their release may never arrive."""
        self.pad.clear()
        self.taps.clear()

    def toggle_mute(self):
        self.muted = not self.muted
        self.assets.set_muted(self.muted)

    def handle_focus_lost(self):
        """Pause when the window is left, so nothing happens while nobody is watching."""
        # The releases of any keys still held may never arrive.
        self.held_keys.clear()
        self.release_touches()
        if self.state is State.PLAYING:
            self.toggle_pause()

    def handle_keydown(self, event):
        if self.new_entry:
            self.type_initials(event.key)
            return
        if event.key in PAUSE_KEYS:
            if self.state in (State.PLAYING, State.PAUSED):
                self.toggle_pause()
                # Played after pausing, which would otherwise silence it too.
                self.play("pause")
            return
        if event.key == MUTE_KEY:
            self.toggle_mute()
            return
        if event.key == TOUCH_KEY:
            self.set_touch(not self.touch_enabled)
            return
        if event.key == QUIT_RUN_KEY and self.state is State.PAUSED:
            self.quit_to_title()
            return
        if event.key in ENTER_KEYS:
            if self.state is State.GAME_OVER:
                self.state = State.TITLE
                self.play("confirm")
            elif self.state is State.TITLE:
                self.start_game()

        if self.state is State.TITLE and event.key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.choose_ship(1 if event.key == pygame.K_RIGHT else -1)
        if self.dev.enabled:
            self.handle_dev_key(event.key)

        # Turning and thrust are read from the held keys on each step.
        self.held_keys.add(event.key)
        if event.key == pygame.K_SPACE and self.state is State.PLAYING:
            self.fire_missile()

    def handle_keyup(self, event):
        self.held_keys.discard(event.key)

    def is_held(self, key: int) -> bool:
        """Whether a key is down, or a touch button standing in for it is."""
        return key in self.held_keys or any(TOUCH_KEYS.get(a) == key for a in self.pad.held)

    def apply_controls(self):
        turn = self.is_held(pygame.K_LEFT) - self.is_held(pygame.K_RIGHT)
        self.my_ship.set_turn(turn)
        self.my_ship.set_thrust(self.is_held(pygame.K_UP), self.assets.sounds["thrust"])

    def fire_missile(self):
        missile_details = self.my_ship.shoot(self.assets.missile_info)
        missile = Sprite(
            missile_details.position,
            missile_details.velocity,
            missile_details.angle,
            missile_details.angle_velocity,
            self.assets.missile_image,
            self.assets.missile_info,
            self.assets.sounds["shot"],
            wraps=False,
        )
        # The nose of a ship crossing an edge is drawn on the other side, so fire from there.
        center_x, center_y = missile.pos_center
        missile.pos[0] += center_x % WIDTH - center_x
        missile.pos[1] += center_y % HEIGHT - center_y
        self.missile_group.add(missile)

    def handle_mouseclick(self, pos):
        """A click or a tap."""
        if self.new_entry:
            self.confirm_initials()
        elif self.state is State.GAME_OVER:
            self.state = State.TITLE
            self.play("confirm")
        elif self.state is State.TITLE:
            if self.previous_ship_rect.collidepoint(pos):
                self.choose_ship(-1)
            elif self.next_ship_rect.collidepoint(pos):
                self.choose_ship(1)
            elif self.splash_rect.collidepoint(pos):
                self.start_game()
        elif self.state is State.PAUSED and self.touch_enabled:
            if self.quit_rect.collidepoint(pos):
                self.quit_to_title()
            else:
                self.toggle_pause()
                self.play("pause")

    def handle_finger(self, event):
        """A finger touched, moved or lifted. Positions arrive as fractions of the screen."""
        pos = (event.x * WIDTH, event.y * HEIGHT)
        finger = event.finger_id
        if not self.touch_enabled:
            self.set_touch(True)
        playing = self.state is State.PLAYING
        if event.type == pygame.FINGERDOWN:
            pressed = self.pad.press(finger, pos) if playing else None
            if pressed:
                self.press_button(pressed)
            else:
                self.taps[finger] = (self.state, pos)
        elif event.type == pygame.FINGERMOTION:
            entered = self.pad.move(finger, pos) if playing else None
            if entered:
                self.press_button(entered)
        elif event.type == pygame.FINGERUP:
            self.pad.release(finger)
            began = self.taps.pop(finger, None)
            if began and began[0] is self.state and dist(began[1], pos) < TOUCH_TAP_DISTANCE:
                self.handle_mouseclick(pos)

    def press_button(self, action: Action):
        """What happens at the moment a button goes down. Holding is read on each step."""
        if action is Action.FIRE:
            self.fire_missile()
        elif action is Action.PAUSE:
            self.toggle_pause()
            self.play("pause")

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
        if self.state is State.PAUSED:
            return

        self.time += 1
        # Update display offset for debris based on time and width
        self.wtime = (self.time * DEBRIS_SCROLL_SPEED) % WIDTH

        self.update_sprite_group(self.rock_group)
        self.update_sprite_group(self.missile_group)
        self.update_sprite_group(self.explosion_group)

        if self.state is State.PLAYING:
            self.update_play()

    def update_play(self):
        self.apply_controls()
        self.my_ship.update()

        self.update_shield()
        if self.extra_life_cue_steps:
            self.extra_life_cue_steps -= 1

        if self.invulnerable_steps:
            self.invulnerable_steps -= 1
        elif self.shield_up:
            self.check_shield_hit()
        elif not self.invincible and self.check_ship_hit():
            return
        self.check_missile_hits()
        self.update_level()

    @property
    def shield_unlocked(self) -> bool:
        return self.level.number >= SHIELD_FROM_LEVEL

    def sync_shield_button(self):
        """The shield button does nothing, and isn't drawn, before the shield's level."""
        self.pad.disabled = set() if self.shield_unlocked else {Action.SHIELD}

    def update_shield(self):
        """Raise the shield while Down is held and it has charge, otherwise recharge it."""
        held = self.shield_unlocked and self.is_held(pygame.K_DOWN)
        was_up, was_spent = self.shield_up, self.shield_spent
        # After running out, the key has to be released before the shield works again.
        self.shield_spent = held and (self.shield_spent or self.shield_charge <= 0)
        needed = 1 if self.shield_up else SHIELD_MIN_CHARGE
        self.shield_up = held and not self.shield_spent and self.shield_charge >= needed
        if self.shield_up:
            self.shield_charge -= 1
        else:
            self.shield_charge = min(SHIELD_MAX_CHARGE, self.shield_charge + SHIELD_RECHARGE)
        if self.shield_up and not was_up:
            self.play("shield_up")
        elif self.shield_spent and not was_spent:
            self.play("shield_empty")

    def check_shield_hit(self):
        """An asteroid hitting the shield breaks, at the cost of some charge."""
        # The shield reaches further than the ship inside it.
        center = self.my_ship.pos_center
        rock = next(
            (
                rock
                for rock in self.rock_group
                if wrapped_dist(rock.pos_center, center) <= rock.radius + SHIELD_RADIUS
            ),
            None,
        )
        if rock is None:
            return
        self.play("shield_hit")
        self.explode(rock)
        self.break_asteroid(rock)
        self.shield_charge = max(0, self.shield_charge - SHIELD_HIT_COST)
        self.invulnerable_steps = SHIELD_HIT_GRACE

    def check_ship_hit(self) -> bool:
        """Handle an asteroid hitting the ship. Returns True if that ended the game."""
        rock = self.first_collision(self.rock_group, self.my_ship)
        if rock is None:
            return False
        self.explode(self.my_ship)
        self.break_asteroid(rock)
        self.lives -= 1
        if self.lives == 0:
            self.end_game()
            return True
        self.invulnerable_steps = INVULNERABLE_STEPS
        return False

    def add_score(self, points: int):
        """Add points and award an extra life for each score milestone crossed."""
        if points <= 0:
            return
        self.score += points
        awarded = 0
        while self.score >= self.next_extra_life_score:
            self.lives += 1
            self.next_extra_life_score += EXTRA_LIFE_SCORE
            awarded += 1
        if awarded:
            self.extra_lives_awarded = awarded
            self.extra_life_cue_steps = EXTRA_LIFE_CUE_STEPS
            self.play("extra_life")

    def check_missile_hits(self):
        for rock in list(self.rock_group):
            missile = self.first_collision(self.missile_group, rock)
            if missile:
                self.missile_group.discard(missile)
                self.explode(rock)
                self.break_asteroid(rock)
                self.add_score(rock.size.points)

    def update_level(self):
        # Asteroids are spawned from a step count, as pygame's timers don't work in the browser.
        if self.banner_steps:
            self.banner_steps -= 1
            if not self.banner_steps:
                self.spawn_wave()
                self.invulnerable_steps = INVULNERABLE_STEPS
        elif not self.rock_group:
            bonus = self.level.bonus
            self.add_score(bonus)
            self.start_level(self.level.number + 1, bonus)

    def first_collision(self, group: set, other: Sprite):
        return next((sprite for sprite in group if sprite.collide(other)), None)

    def explode(self, target: Sprite):
        info = self.assets.explosion_info
        rock = isinstance(target, Asteroid)
        sound = f"explosion_{target.size.name}" if rock else "ship_destroyed"
        position = [target.pos_center[i] - info.get_center()[i] for i in (0, 1)]
        self.explosion_group.add(
            Sprite(
                position,
                target.vel,
                0,
                0,
                self.assets.explosion_image,
                info,
                self.assets.sounds[sound],
            )
        )

    def draw(self):
        self.screen.blit(self.assets.nebula_image, (0, 0))
        self.screen.blit(self.assets.debris_image, (self.wtime - WIDTH, 0))  # Debris offset image
        self.screen.blit(self.assets.debris_image, (self.wtime, 0))  # Debris image

        # The shield already shows that the ship is safe, so don't blink inside it.
        blinked_off = not self.shield_up and (self.invulnerable_steps // BLINK_STEPS) % 2 == 1
        if self.state in (State.PLAYING, State.PAUSED) and not blinked_off:
            self.blit_wrapped(*self.my_ship.draw())
        if self.state in (State.PLAYING, State.PAUSED) and self.shield_up:
            self.draw_shield()

        self.draw_sprite_group(self.rock_group)
        self.draw_sprite_group(self.missile_group)
        self.draw_sprite_group(self.explosion_group)
        self.draw_hud()
        if self.touch_enabled and self.state is State.PLAYING:
            self.draw_touch_controls()

        if self.state is State.PLAYING and self.banner_steps:
            self.draw_banner()

        if self.state is State.TITLE:
            self.draw_splash()
            self.draw_scores(468)
        elif self.state is State.PAUSED:
            self.draw_pause()
        elif self.state is State.GAME_OVER:
            self.draw_game_over()

        if self.dev.enabled:
            self.draw_dev_info()

    def draw_pause(self):
        if not self.touch_enabled:
            self.draw_message("PAUSED", "Press P to resume", "Press Q to quit (score not saved)")
            return
        self.draw_message("PAUSED", "Tap to resume")
        pygame.draw.rect(self.screen, (*CYAN, 255), self.quit_rect, width=2, border_radius=12)
        label = "QUIT  (score not saved)"
        self.draw_centered(self.font, label, self.quit_rect.centery, WHITE)

    def draw_touch_controls(self):
        for button in self.pad.buttons:
            action = button.action
            if action in self.pad.disabled:
                continue
            image = self.button_images[action][action in self.pad.held]
            self.screen.blit(image, image.get_rect(center=button.center))

    def draw_dev_info(self):
        if self.state is State.TITLE:
            line = f"DEV  start at level {self.first_level}  (Up / Down)"
            self.draw_centered(self.small_font, line, 118, HIGHLIGHT)
            self.draw_centered(self.small_font, "Scores are not saved", 136, HIGHLIGHT)
        elif self.state is State.PLAYING:
            safe = "on" if self.invincible else "off"
            line = f"DEV  N / B: change level    I: invincible {safe}"
            self.draw_centered(self.small_font, line, HEIGHT - 20, HIGHLIGHT)

    def make_shield_image(self) -> Surface:
        image = Surface((SHIELD_RADIUS * 2, SHIELD_RADIUS * 2), pygame.SRCALPHA)
        center = (SHIELD_RADIUS, SHIELD_RADIUS)
        pygame.draw.circle(image, (*CYAN, 45), center, SHIELD_RADIUS)
        pygame.draw.circle(image, (*CYAN, 210), center, SHIELD_RADIUS, width=3)
        return image

    def draw_shield(self):
        # Flicker as a warning during the last second of charge.
        if self.shield_charge < FPS and (self.time // 4) % 2:
            return
        x, y = self.my_ship.pos_center
        self.blit_wrapped(self.shield_image, (x - SHIELD_RADIUS, y - SHIELD_RADIUS))

    def draw_shield_meter(self):
        """A charge bar along the bottom left."""
        label = self.small_font.render("Shield", True, WHITE)
        middle = HEIGHT - HUD_MARGIN_Y - 8
        self.screen.blit(label, label.get_rect(midleft=(HUD_MARGIN_X, middle)))
        meter = pygame.Rect(HUD_MARGIN_X + label.get_width() + 12, middle - 4, 100, 8)
        filled = meter.copy()
        filled.width = round(meter.width * self.shield_charge / SHIELD_MAX_CHARGE)
        ready = self.shield_up or self.shield_charge >= SHIELD_MIN_CHARGE
        pygame.draw.rect(self.screen, CYAN if ready else (110, 120, 140), filled)
        pygame.draw.rect(self.screen, WHITE, meter.inflate(4, 4), width=1)

    def draw_hud(self):
        """Lives, level and score along the top, drawn over the sprites."""
        right = WIDTH - HUD_MARGIN_X
        for row, (lives, score) in enumerate((("Lives", "Score"), (self.lives, self.score))):
            y = HUD_MARGIN_Y + row * 22
            lives_color = HIGHLIGHT if row == 1 and self.extra_life_cue_steps else WHITE
            text = self.font.render(str(lives), True, lives_color)
            self.screen.blit(text, (HUD_MARGIN_X, y))
            text = self.font.render(str(score), True, WHITE)
            self.screen.blit(text, text.get_rect(topright=(right, y)))
        if self.extra_life_cue_steps and self.state in (State.PLAYING, State.PAUSED):
            label = (
                "+1 LIFE" if self.extra_lives_awarded == 1 else f"+{self.extra_lives_awarded} LIVES"
            )
            cue = self.small_font.render(label, True, HIGHLIGHT)
            fade_steps = FPS // 2
            if self.extra_life_cue_steps < fade_steps:
                cue.set_alpha(round(255 * self.extra_life_cue_steps / fade_steps))
            self.screen.blit(cue, (HUD_MARGIN_X, HUD_MARGIN_Y + 46))

        if self.state is not State.TITLE:
            text = self.font.render(f"Level {self.level.number}", True, WHITE)
            self.screen.blit(text, text.get_rect(midtop=(WIDTH // 2, HUD_MARGIN_Y)))
            if self.shield_unlocked:
                self.draw_shield_meter()
        if self.muted:
            text = self.small_font.render("Sound off (M)", True, WHITE)
            corner = (right, HEIGHT - HUD_MARGIN_Y)
            self.screen.blit(text, text.get_rect(bottomright=corner))

    def draw_banner(self):
        number = self.level.number
        self.draw_centered(self.large_font, f"LEVEL {number}", 180, TITLE_COLOR)
        if self.cleared_bonus:
            self.draw_centered(self.font, f"Level clear  +{self.cleared_bonus}", 225, CYAN)
        if number == SHIELD_FROM_LEVEL:
            how = "hold the shield button" if self.touch_enabled else "hold Down"
            self.draw_centered(self.font, f"Shield online: {how}", 255, HIGHLIGHT)

    def make_splash_panel(self) -> Surface:
        """The parts of the title screen that don't change."""
        panel = Surface(SPLASH_SIZE, pygame.SRCALPHA)
        area = panel.get_rect()
        pygame.draw.rect(panel, (8, 12, 30, 200), area, border_radius=20)
        pygame.draw.rect(panel, (*CYAN, 150), area, width=2, border_radius=20)

        size = 56
        font = pygame.font.Font(self.assets.font_path, size)
        while font.size(GAME_TITLE)[0] > area.width - 40 and size > 12:
            size -= 2
            font = pygame.font.Font(self.assets.font_path, size)
        title = font.render(GAME_TITLE, True, TITLE_COLOR)
        # A soft glow: the title in color, blurred by shrinking and enlarging it.
        glow = font.render(GAME_TITLE, True, CYAN)
        padded = Surface((glow.get_width() + 40, glow.get_height() + 40), pygame.SRCALPHA)
        padded.blit(glow, (20, 20))
        small = (padded.get_width() // 7, padded.get_height() // 7)
        glow = pygame.transform.smoothscale(
            pygame.transform.smoothscale(padded, small), padded.get_size()
        )
        center = (area.centerx, 48)
        panel.blit(glow, glow.get_rect(center=center))
        panel.blit(title, title.get_rect(center=center))

        if self.touch_enabled:
            hint = "Tap the arrows to choose a ship"
        else:
            hint = "Left/Right: ship   Space: fire   P: pause   M: mute"
        text = self.small_font.render(hint, True, (150, 175, 210))
        panel.blit(text, text.get_rect(center=(area.centerx, area.height - 22)))
        return panel

    def draw_splash(self):
        self.screen.blit(self.splash_panel, self.splash_rect)
        middle = HEIGHT // 2
        ship = self.assets.ship_skins[self.ship_name].thrust
        self.screen.blit(ship, ship.get_rect(center=(WIDTH // 2, middle)))
        self.draw_centered(self.label_font, f"<   {self.ship_name.upper()}   >", middle + 60, CYAN)
        # The prompt breathes slowly to draw the eye.
        words = START_PROMPT_TOUCH if self.touch_enabled else START_PROMPT
        prompt = self.label_font.render(words, True, TITLE_COLOR)
        prompt.set_alpha(175 + int(80 * math.sin(self.time / 20)))
        self.screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, middle + 100)))

    def draw_game_over(self):
        if self.new_entry:
            typed = self.new_entry.initials.ljust(INITIALS_LENGTH, "_")
            self.draw_message(
                "NEW HIGH SCORE",
                f"Score: {self.score}   Level: {self.level.number}",
                f"Initials: {' '.join(typed)}",
                "Tap or press Enter to save" if self.touch_enabled else "Press Enter to save",
            )
        else:
            reached = f"Score: {self.score}   Level: {self.level.number}"
            leave = "Tap or press Enter" if self.touch_enabled else "Click or press Enter"
            self.draw_message("GAME OVER", reached, leave)
        self.draw_scores(400)

    def draw_scores(self, top: int):
        """Draw the high score table, if there is one, starting at the given height."""
        if not self.scoreboard.entries:
            return
        self.draw_centered(self.font, "HIGH SCORES", top, WHITE)
        for rank, entry in enumerate(self.scoreboard.entries, start=1):
            color = HIGHLIGHT if entry is self.last_entry else WHITE
            y = top + 6 + rank * 21
            initials = entry.initials or "---"
            columns = (f"{rank}.", initials, str(entry.score), f"L{entry.level}", entry.date)
            # Fixed column positions, as distances from the middle of the screen.
            for offset, column in zip((-150, -118, -40, 30, 75), columns, strict=True):
                text = self.small_font.render(column, True, color)
                self.screen.blit(text, text.get_rect(midleft=(WIDTH // 2 + offset, y)))

    def draw_centered(self, font: pygame.font.Font, line: str, y: int, color):
        text = font.render(line, True, color)
        self.screen.blit(text, text.get_rect(center=(WIDTH // 2, y)))

    def draw_message(self, title: str, *lines: str):
        """Dim the game and draw a heading with smaller lines under it."""
        self.screen.blit(self.shade, (0, 0))
        y = 170
        self.draw_centered(self.large_font, title, y, WHITE)
        y += 10
        for line in lines:
            y += 40
            self.draw_centered(self.font, line, y, WHITE)

    def draw_sprite_group[S: Sprite](self, group: set[S]):
        for sprite in group:
            image, position = sprite.draw()
            if sprite.wraps:
                self.blit_wrapped(image, position)
            else:
                self.screen.blit(image, position)

    def blit_wrapped(self, image: Surface, pos):
        """Draw an image, repeating the part that crosses an edge on the opposite side."""
        width, height = image.get_size()
        for x in (pos[0] - WIDTH, pos[0], pos[0] + WIDTH):
            for y in (pos[1] - HEIGHT, pos[1], pos[1] + HEIGHT):
                if -width < x < WIDTH and -height < y < HEIGHT:
                    self.screen.blit(image, (x, y))

    def update_sprite_group[S: Sprite](self, group: set[S]):
        for sprite in group.copy():
            if sprite.update():
                group.discard(sprite)

    async def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    exit()
                elif event.type == pygame.WINDOWFOCUSLOST:
                    self.handle_focus_lost()
                elif event.type == pygame.KEYDOWN:
                    self.handle_keydown(event)
                elif event.type == pygame.KEYUP:
                    self.handle_keyup(event)
                elif event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
                    self.handle_finger(event)
                elif event.type == pygame.MOUSEBUTTONUP:
                    # A touch arrives as a finger and as a mouse click: only the finger is used.
                    if not getattr(event, "touch", False):
                        self.handle_mouseclick(pygame.mouse.get_pos())

            self.advance(self.clock.tick(FPS))
            self.draw()
            pygame.display.update()

            await asyncio.sleep(0)
