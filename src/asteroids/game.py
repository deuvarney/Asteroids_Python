import asyncio
import math
import random
from enum import Enum, auto

import pygame
from pygame import Surface

from asteroids import bindings_view, settings_view
from asteroids.assets import load_assets
from asteroids.constants import (
    ASTEROID_MAX_SPEED,
    ASTEROID_MAX_SPIN,
    ASTEROID_MIN_SPEED,
    ASTEROID_SPAWN_MIN_DISTANCE,
    BLINK_STEPS,
    DEBRIS_SCROLL_SPEED,
    EXTRA_LIFE_CUE_STEPS,
    EXTRA_LIFE_EVERY,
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
    SHIELD_GAIN_CUE_STEPS,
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
    STEP_JITTER_MS,
    STEP_MS,
    TOUCH_TAP_DISTANCE,
    WIDTH,
)
from asteroids.controllers import Controllers
from asteroids.dev import DevOptions, clamp_level
from asteroids.entities.asteroid import Asteroid
from asteroids.entities.ship import Ship
from asteroids.entities.sprite import Sprite
from asteroids.gamepad import (
    CONTROLS,
    MAX_SLOTS,
    Command,
    Control,
    aim_turn,
    bind,
    clear,
    default_bindings,
    turn_factor,
)
from asteroids.i18n import resolve, system_language, t
from asteroids.levels import BREAKS_INTO, LARGE, SIZES, AsteroidSize, level
from asteroids.motion import prefers_reduced_motion
from asteroids.scores import INITIALS_LENGTH, Entry, Scoreboard, default_storage
from asteroids.settings import (
    AIM,
    CONTROLLER_ROWS,
    ROWS,
    SETTINGS_KEY,
    SOUND,
    Settings,
    Storage,
    load_settings,
    save_settings,
)
from asteroids.settings_view import MIDDLE, RIGHT
from asteroids.touch import Action, TouchPad, is_touch_device
from asteroids.touch_view import make_button_images
from asteroids.utils import dist, wrapped_dist

PAUSE_KEYS = (pygame.K_p, pygame.K_ESCAPE)
ENTER_KEYS = (pygame.K_RETURN, pygame.K_KP_ENTER)
QUIT_RUN_KEY = pygame.K_q  # Only while paused.
# The control whose button a hint names, as {button}.
PAD_HINT_CONTROLS = {
    "title.settings_pad": Control.SETTINGS,
    "hud.sound_off_pad": Control.MUTE,
    "pause.pad_resume": Control.PAUSE,
    "pause.pad_settings": Control.SETTINGS,
    "pause.pad_quit": Control.QUIT,
    "over.save_pad": Control.PAUSE,
}
MUTE_KEY = pygame.K_m
SETTINGS_KEY_OPEN = pygame.K_s  # On the title and pause screens.
# The letters a controller can pick for high score initials, with the up and down buttons.
PAD_LETTERS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789"
# What each controller command does in the menus, as the key that does the same.
PAD_MENU_KEYS = {
    Command.UP: pygame.K_UP,
    Command.DOWN: pygame.K_DOWN,
    Command.LEFT: pygame.K_LEFT,
    Command.RIGHT: pygame.K_RIGHT,
    Command.CONFIRM: pygame.K_RETURN,
    Command.PAUSE: pygame.K_RETURN,  # On the title and game over screens: Start starts.
    Command.SETTINGS: pygame.K_s,
    Command.MUTE: pygame.K_m,
}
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
    def __init__(
        self,
        scoreboard: Scoreboard | None = None,
        dev: DevOptions | None = None,
        settings_storage: Storage | None = None,
    ):
        pygame.init()
        self.dev = dev or DevOptions()
        # Settings come first: the language decides the words on the title panel built below.
        self.settings_storage = settings_storage or default_storage(SETTINGS_KEY)
        self.settings: Settings = load_settings(self.settings_storage)
        self.system_language = system_language()
        self.language = resolve(self.settings.language, self.system_language)
        self.first_level = self.dev.start_level
        self.invincible = False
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
        self.controllers = Controllers()
        # Which of the keyboard and the controller was used last, so the hints follow the player.
        self.last_device = "pad"
        self.poll_count = 0
        self.pad_info: list[str] = []  # The ?padinfo readout, refreshed about once a second.
        self.pad_letter = 0  # The letter a controller is about to add to the initials.
        # Decorative pulsing and blinking hold still when the system asks for less motion.
        self.reduce_motion = prefers_reduced_motion()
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
        # The settings screen is a layer over the title or the pause screen, which stay as they are.
        self.settings_open = False
        self.settings_row = 0
        self.settings_layout = settings_view.make_layout((WIDTH, HEIGHT))
        # The Controller screen, a layer over the settings screen.
        self.bindings_open = False
        self.bindings_row = 0
        self.bindings_slot = 0
        self.listening = False  # Waiting for the button to put in the chosen slot.
        self.bindings_message: str | None = None
        self.bindings_layout = bindings_view.make_layout((WIDTH, HEIGHT))
        self.settings_rect = pygame.Rect(0, 0, 200, 40)  # On the title screen, at the top.
        self.settings_rect.center = (WIDTH // 2, 36)
        self.pause_settings_rect = self.quit_rect.copy()  # On the touch pause screen, under quit.
        self.pause_settings_rect.center = (WIDTH // 2, 290 + 64)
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
        self.apply_settings()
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
        self.next_extra_life = EXTRA_LIFE_EVERY  # The score that earns the next one.
        self.extra_life_steps = 0  # While above 0, the cue is on screen.
        self.level = level(1)
        self.sync_shield_button()
        self.banner_steps = 0
        self.cleared_bonus = 0
        self.invulnerable_steps = 0
        self.shield_charge = SHIELD_MAX_CHARGE
        self.shield_up = False
        self.shield_spent = False
        self.shield_gain_cue = 0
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
        self.shield_gain_cue = 0
        self.rock_group = set()
        self.missile_group = set()
        self.my_ship.set_thrust(False, self.assets.sounds["thrust"])
        pygame.mixer.music.fadeout(SOUNDTRACK_FADE_OUT_TIME)
        # Saved straight away, so closing the game can't lose it.
        # Developer mode can skip levels, so its scores don't count.
        if not self.dev.enabled:
            entry = self.scoreboard.add(self.score, self.level.number)
            self.new_entry = self.last_entry = entry
            self.pad_letter = 0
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

    @property
    def muted(self) -> bool:
        return self.settings.muted

    @property
    def input_kind(self) -> str:
        """Which controls the hints talk about: touch if it is on, else whichever of the controller
        and the keyboard was used last (the keyboard if there is no controller)."""
        if self.touch_enabled:
            return "touch"
        return "pad" if self.pad_connected and self.last_device == "pad" else "keys"

    def use_device(self, device: str):
        """The player used the "keys" or the "pad": show that one's hints from now on."""
        if device == self.last_device:
            return
        self.last_device = device
        self.splash_panel = self.make_splash_panel()  # Its hint is part of the picture.

    def tr(self, key: str, **values: object) -> str:
        """A piece of text in the language in use."""
        if key in PAD_HINT_CONTROLS:  # The hints name whatever buttons are bound now.
            values.setdefault("button", self.pad_label(PAD_HINT_CONTROLS[key]))
        if key == "title.hint_pad":
            values.setdefault("settings", self.pad_label(Control.SETTINGS))
            values.setdefault("mute", self.pad_label(Control.MUTE))
        return t(self.language, key, **values)

    def apply_settings(self):
        """Hand the settings to the things they change. Call after every change."""
        self.assets.set_volumes(self.settings.music_volume, self.settings.effects_volume)
        self.controllers.pad.bindings = dict(self.settings.bindings)
        self.controllers.pad.stick_aims = self.settings.stick == AIM
        language = resolve(self.settings.language, self.system_language)
        if language != self.language:
            self.language = language
            self.splash_panel = self.make_splash_panel()  # Its hint is part of the picture.

    def change_setting(self, name: str, step: int, wrap: bool = False):
        self.settings.adjust(name, step, wrap)
        self.apply_settings()
        save_settings(self.settings_storage, self.settings)

    def toggle_mute(self):
        self.change_setting(SOUND, 1, wrap=True)

    def open_settings(self):
        self.settings_open = True
        self.settings_row = 0
        self.held_keys.clear()
        self.release_touches()
        self.play("confirm")

    def close_settings(self):
        self.settings_open = False
        self.play("confirm")

    # The Controller screen

    def open_bindings(self):
        self.bindings_open = True
        self.bindings_row = 0
        self.bindings_slot = 0
        self.listening = False
        self.bindings_message = None
        self.play("confirm")

    def close_bindings(self):
        self.bindings_open = False
        self.listening = False
        self.bindings_message = None
        self.play("confirm")

    def change_bindings(self, bindings):
        self.settings.bindings = bindings
        self.apply_settings()
        save_settings(self.settings_storage, self.settings)
        self.splash_panel = self.make_splash_panel()  # Its hint names the buttons.

    def start_listening(self):
        self.listening = True
        self.bindings_message = None
        self.controllers.pad.take_pressed()  # Only a press from now on counts.

    def bind_pressed(self, button):
        """The button the player pressed while the screen was waiting for one."""
        control = self.row_control()
        if control is None:
            return
        self.listening = False
        if self.settings.bindings[control][self.bindings_slot : self.bindings_slot + 1] == (
            button,
        ):
            return  # The same button again: leave it as it was.
        bindings, refused = bind(self.settings.bindings, control, self.bindings_slot, button)
        if refused is not None:
            self.bindings_message = self.tr("bind.needs_one")
            self.play("menu_move")
            return
        self.bindings_message = None
        self.change_bindings(bindings)
        self.play("confirm")

    def row_control(self) -> Control | None:
        """The control on the chosen row of the Controller screen, if it is a control's row."""
        index = self.bindings_row - bindings_view.FIRST_CONTROL
        return CONTROLS[index] if 0 <= index < len(CONTROLS) else None

    def clear_binding(self):
        control = self.row_control()
        if control is None:
            return
        bindings, cleared = clear(self.settings.bindings, control, self.bindings_slot)
        if cleared:
            self.bindings_message = None
            self.change_bindings(bindings)
        elif self.bindings_slot < len(self.settings.bindings[control]):
            self.bindings_message = self.tr("bind.needs_one")  # It is the only one.
        self.play("menu_move")

    def handle_bindings_key(self, key: int):
        if self.listening:
            if key == pygame.K_ESCAPE:
                self.listening = False
            return
        rows = bindings_view.BACK + 1
        if key == pygame.K_ESCAPE:
            self.close_bindings()
        elif key in (pygame.K_UP, pygame.K_DOWN):
            self.bindings_row = (self.bindings_row + (1 if key == pygame.K_DOWN else -1)) % rows
            self.bindings_message = None
            self.play("menu_move")
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            step = 1 if key == pygame.K_RIGHT else -1
            if self.bindings_row < bindings_view.FIRST_CONTROL:
                self.change_setting(CONTROLLER_ROWS[self.bindings_row], step)
                self.play("menu_move")
            elif self.row_control() is not None:
                self.bindings_slot = min(max(self.bindings_slot + step, 0), MAX_SLOTS - 1)
                self.play("menu_move")
        elif key in (pygame.K_DELETE, pygame.K_BACKSPACE):
            self.clear_binding()
        elif key in (pygame.K_RETURN, pygame.K_KP_ENTER, pygame.K_SPACE):
            self.activate_bindings_row()

    def activate_bindings_row(self):
        if self.bindings_row < bindings_view.FIRST_CONTROL:
            self.change_setting(CONTROLLER_ROWS[self.bindings_row], 1, wrap=True)
        elif self.bindings_row == bindings_view.BACK:
            self.close_bindings()
        elif self.bindings_row == bindings_view.RESET:
            self.bindings_message = None
            self.change_bindings(default_bindings())
            self.play("confirm")
        else:
            self.start_listening()

    def handle_bindings_click(self, pos):
        self.listening = False  # A click answers nothing: it cancels.
        target = bindings_view.hit(self.bindings_layout, pos)
        if target is None:
            return
        self.bindings_row, part = target
        if isinstance(part, int):
            self.bindings_slot = part
        elif self.bindings_row < bindings_view.FIRST_CONTROL and part != MIDDLE:
            self.change_setting(CONTROLLER_ROWS[self.bindings_row], 1 if part == RIGHT else -1)
            return
        self.activate_bindings_row()

    def move_settings_row(self, step: int):
        self.settings_row = (self.settings_row + step) % (settings_view.BACK + 1)
        self.play("menu_move")

    def adjust_settings_row(self, step: int, wrap: bool = False):
        if self.settings_row < len(ROWS):
            self.change_setting(ROWS[self.settings_row], step, wrap)
            # Played after the change, so a volume can be judged by ear.
            self.play("menu_move")

    def handle_settings_key(self, key: int):
        if key in (pygame.K_ESCAPE, SETTINGS_KEY_OPEN):
            self.close_settings()
        elif key == pygame.K_UP:
            self.move_settings_row(-1)
        elif key == pygame.K_DOWN:
            self.move_settings_row(1)
        elif key in (pygame.K_LEFT, pygame.K_RIGHT):
            self.adjust_settings_row(1 if key == pygame.K_RIGHT else -1)
        elif key in ENTER_KEYS:
            if self.settings_row == settings_view.BACK:
                self.close_settings()
            elif self.settings_row == settings_view.CONTROLLER:
                self.open_bindings()
            else:
                self.adjust_settings_row(1, wrap=True)
        elif key == MUTE_KEY:
            self.toggle_mute()

    def handle_settings_click(self, pos):
        target = settings_view.hit(self.settings_layout, pos)
        if target is None:
            return
        row, part = target
        self.settings_row = row
        if row == settings_view.BACK:
            self.close_settings()
        elif row == settings_view.CONTROLLER:
            self.open_bindings()
        elif part == settings_view.LEFT:
            self.adjust_settings_row(-1)
        elif part == settings_view.RIGHT:
            self.adjust_settings_row(1)
        elif ROWS[row] == SOUND:
            self.adjust_settings_row(1, wrap=True)  # Anywhere on the switch flips it.

    @property
    def pad_connected(self) -> bool:
        return self.controllers.connected

    def handle_controller_event(self, event):
        commands, changed = self.controllers.handle(event)
        pressed = self.controllers.pad.take_pressed()
        if commands or pressed is not None or self.controllers.pad.aim is not None:
            self.use_device("pad")  # A real press or push, not a resting stick's noise.
        if changed:
            # The hints on the title panel change with whether a controller is there.
            self.splash_panel = self.make_splash_panel()
            self.held_keys.clear()
        if self.listening and pressed is not None:
            self.bind_pressed(pressed)  # The press is the answer, not a command.
            return
        for command in commands:
            self.handle_pad_command(command)

    def press_key(self, key: int):
        """Do what pressing a key does, without leaving it held, as a controller has no key-up."""
        self.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=key))
        self.held_keys.discard(key)

    def pad_label(self, control: Control) -> str:
        """The name of the button bound to a control, for the hints on screen."""
        return bindings_view.label(self.settings.bindings[control][0])

    def handle_pad_command(self, command: Command):
        """A controller button went down. What it does depends on the screen."""
        if self.new_entry:
            self.handle_pad_initials(command)
        elif self.bindings_open:
            keys = {
                Command.BACK: pygame.K_ESCAPE,
                Command.CLEAR: pygame.K_DELETE,
                Command.CONFIRM: pygame.K_RETURN,
                Command.UP: pygame.K_UP,
                Command.DOWN: pygame.K_DOWN,
                Command.LEFT: pygame.K_LEFT,
                Command.RIGHT: pygame.K_RIGHT,
            }
            if command in keys:
                self.press_key(keys[command])
        elif self.settings_open:
            if command in (Command.BACK, Command.PAUSE):
                self.close_settings()
            elif command in PAD_MENU_KEYS:
                self.press_key(PAD_MENU_KEYS[command])
        elif self.state is State.PLAYING:
            # Only the bound buttons act in play: B and A are for menus.
            if command is Command.FIRE:
                self.press_key(pygame.K_SPACE)
            elif command is Command.PAUSE:
                self.press_key(pygame.K_p)
            elif command is Command.MUTE:
                self.press_key(pygame.K_m)
        elif self.state is State.PAUSED:
            if command in (Command.CONFIRM, Command.PAUSE):
                self.press_key(pygame.K_p)
            elif command is Command.QUIT:
                self.press_key(pygame.K_q)
            elif command in (Command.SETTINGS, Command.MUTE):
                self.press_key(PAD_MENU_KEYS[command])
        elif command in PAD_MENU_KEYS:  # The title and game over screens.
            self.press_key(PAD_MENU_KEYS[command])

    def handle_pad_initials(self, command: Command):
        """Typing high score initials with a controller: up and down pick a letter, A adds it,
        B takes one back, and Start saves. A on a full set of initials saves too."""
        entry = self.new_entry
        if entry is None:
            return
        if command in (Command.UP, Command.DOWN):
            step = 1 if command is Command.UP else -1
            self.pad_letter = (self.pad_letter + step) % len(PAD_LETTERS)
            self.play("menu_move")
        elif command is Command.CONFIRM:
            if len(entry.initials) >= INITIALS_LENGTH:
                self.confirm_initials()
            else:
                self.type_initials(ord(PAD_LETTERS[self.pad_letter].lower()))
        elif command is Command.BACK:
            self.type_initials(pygame.K_BACKSPACE)
        elif command is Command.PAUSE:
            self.confirm_initials()

    def handle_focus_lost(self):
        """Pause when the window is left, so nothing happens while nobody is watching."""
        # The releases of any keys still held may never arrive.
        self.held_keys.clear()
        self.release_touches()
        self.controllers.pad.clear()
        self.listening = False
        if self.state is State.PLAYING:
            self.toggle_pause()

    def handle_keydown(self, event):
        if self.new_entry:
            self.type_initials(event.key)
            return
        if self.bindings_open:
            self.handle_bindings_key(event.key)
            return
        if self.settings_open:
            self.handle_settings_key(event.key)
            return
        if event.key == SETTINGS_KEY_OPEN and self.state in (State.TITLE, State.PAUSED):
            self.open_settings()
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
        held = self.pad.held | self.controllers.pad.held
        return key in self.held_keys or any(TOUCH_KEYS.get(a) == key for a in held)

    def apply_controls(self):
        turn = self.is_held(pygame.K_LEFT) - self.is_held(pygame.K_RIGHT)
        self.controllers.pad.tick()
        aim = self.controllers.pad.aim
        if aim is not None:
            # A pushed stick turns the ship, the short way round and quickly, to where it points.
            self.my_ship.angle = aim_turn(
                self.my_ship.angle, round(aim), turn_factor(self.settings.turn)
            )
            turn = 0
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
        elif self.bindings_open:
            self.handle_bindings_click(pos)
        elif self.settings_open:
            self.handle_settings_click(pos)
        elif self.state is State.GAME_OVER:
            self.state = State.TITLE
            self.play("confirm")
        elif self.state is State.TITLE:
            if self.settings_rect.collidepoint(pos):
                self.open_settings()
            elif self.previous_ship_rect.collidepoint(pos):
                self.choose_ship(-1)
            elif self.next_ship_rect.collidepoint(pos):
                self.choose_ship(1)
            elif self.splash_rect.collidepoint(pos):
                self.start_game()
        elif self.state is State.PAUSED and self.touch_enabled:
            if self.pause_settings_rect.collidepoint(pos):
                self.open_settings()
            elif self.quit_rect.collidepoint(pos):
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
        if self.extra_life_steps:
            self.extra_life_steps -= 1
        self.apply_controls()
        self.my_ship.update()

        self.update_shield()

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
        if self.shield_gain_cue:
            self.shield_gain_cue -= 1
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

    def check_missile_hits(self):
        for rock in list(self.rock_group):
            missile = self.first_collision(self.missile_group, rock)
            if missile:
                self.missile_group.discard(missile)
                self.explode(rock)
                self.break_asteroid(rock)
                self.award(rock.size.points)
                self.gain_shield_charge(rock.size.shield_charge)

    def gain_shield_charge(self, amount: float):
        """Refill the shield, up to its full charge, and light the meter briefly."""
        before = self.shield_charge
        self.shield_charge = min(SHIELD_MAX_CHARGE, self.shield_charge + amount)
        if self.shield_charge > before:
            self.shield_gain_cue = SHIELD_GAIN_CUE_STEPS

    def award(self, points: int):
        """Add to the score, and give a life for each multiple of EXTRA_LIFE_EVERY passed."""
        self.score += points
        while self.score >= self.next_extra_life:
            self.next_extra_life += EXTRA_LIFE_EVERY
            self.lives += 1
            self.extra_life_steps = EXTRA_LIFE_CUE_STEPS
            self.play("high_score")

    def update_level(self):
        # Asteroids are spawned from a step count, as pygame's timers don't work in the browser.
        if self.banner_steps:
            self.banner_steps -= 1
            if not self.banner_steps:
                self.spawn_wave()
                self.invulnerable_steps = INVULNERABLE_STEPS
        elif not self.rock_group:
            bonus = self.level.bonus
            self.award(bonus)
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
        if self.state is State.PLAYING and self.extra_life_steps:
            self.draw_extra_life()

        if self.bindings_open:
            self.draw_bindings()
        elif self.settings_open:
            self.draw_settings()
        elif self.state is State.TITLE:
            self.draw_splash()
            self.draw_scores(468)
            self.draw_settings_button()
        elif self.state is State.PAUSED:
            self.draw_pause()
        elif self.state is State.GAME_OVER:
            self.draw_game_over()

        if self.dev.enabled:
            self.draw_dev_info()
        if self.dev.padinfo:
            self.draw_pad_info()

    def draw_pad_info(self):
        """What the game sees of controllers, along the bottom, for the ?padinfo option."""
        lines = [*self.pad_info, f"hints: {self.input_kind}; last used: {self.last_device}"]
        height = 16 * len(lines) + 8
        backing = pygame.Surface((WIDTH, height), pygame.SRCALPHA)
        backing.fill((0, 0, 0, 200))
        self.screen.blit(backing, (0, HEIGHT - height))
        for number, line in enumerate(lines):
            image = self.small_font.render(line, True, HIGHLIGHT)
            self.screen.blit(image, (8, HEIGHT - height + 4 + 16 * number))

    def draw_pause(self):
        if self.input_kind == "pad":
            self.draw_message(
                self.tr("pause.title"),
                self.tr("pause.pad_resume"),
                self.tr("pause.pad_settings"),
                self.tr("pause.pad_quit"),
            )
            return
        if not self.touch_enabled:
            self.draw_message(
                self.tr("pause.title"),
                self.tr("pause.press_resume"),
                self.tr("pause.press_settings"),
                self.tr("pause.press_quit"),
            )
            return
        self.draw_message(self.tr("pause.title"), self.tr("pause.tap_resume"))
        for rect, label in (
            (self.quit_rect, self.tr("pause.quit_button")),
            (self.pause_settings_rect, self.tr("pause.settings_button")),
        ):
            pygame.draw.rect(self.screen, (*CYAN, 255), rect, width=2, border_radius=12)
            self.draw_centered(self.font, label, rect.centery, WHITE)

    def draw_settings_button(self):
        pygame.draw.rect(self.screen, (*CYAN, 255), self.settings_rect, width=2, border_radius=12)
        label = self.tr(
            {
                "touch": "title.settings_touch",
                "pad": "title.settings_pad",
                "keys": "title.settings",
            }[self.input_kind]
        )
        self.draw_centered(self.small_font, label, self.settings_rect.centery, WHITE)

    def draw_bindings(self):
        self.screen.blit(self.shade, (0, 0))
        fonts = {"label": self.label_font, "font": self.font, "small": self.small_font}
        hint = self.tr("bind.hint_pad" if self.input_kind == "pad" else "bind.hint_key")
        bindings_view.draw(
            self.screen,
            self.bindings_layout,
            self.settings,
            self.bindings_row,
            self.bindings_slot,
            self.listening,
            self.bindings_message,
            self.tr("bind.aim" if self.settings.stick == AIM else "bind.classic"),
            hint,
            fonts,
            self.language,
        )

    def draw_settings(self):
        self.screen.blit(self.shade, (0, 0))
        fonts = {"large": self.large_font, "label": self.label_font}
        settings_view.draw(
            self.screen,
            self.settings_layout,
            self.settings,
            self.settings_row,
            fonts,
            self.language,
        )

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
        label = self.small_font.render(self.tr("hud.shield"), True, WHITE)
        middle = HEIGHT - HUD_MARGIN_Y - 8
        self.screen.blit(label, label.get_rect(midleft=(HUD_MARGIN_X, middle)))
        meter = pygame.Rect(HUD_MARGIN_X + label.get_width() + 12, middle - 4, 100, 8)
        filled = meter.copy()
        filled.width = round(meter.width * self.shield_charge / SHIELD_MAX_CHARGE)
        ready = self.shield_up or self.shield_charge >= SHIELD_MIN_CHARGE
        color = CYAN if ready else (110, 120, 140)
        if self.shield_gain_cue:
            color = HIGHLIGHT
        pygame.draw.rect(self.screen, color, filled)
        pygame.draw.rect(self.screen, WHITE, meter.inflate(4, 4), width=1)

    def draw_hud(self):
        """Lives, level and score along the top, drawn over the sprites."""
        right = WIDTH - HUD_MARGIN_X
        for row, (lives, score) in enumerate(
            ((self.tr("hud.lives"), self.tr("hud.score")), (self.lives, self.score))
        ):
            y = HUD_MARGIN_Y + row * 22
            text = self.font.render(str(lives), True, WHITE)
            self.screen.blit(text, (HUD_MARGIN_X, y))
            text = self.font.render(str(score), True, WHITE)
            self.screen.blit(text, text.get_rect(topright=(right, y)))

        if self.state is not State.TITLE:
            text = self.font.render(self.tr("hud.level", level=self.level.number), True, WHITE)
            self.screen.blit(text, text.get_rect(midtop=(WIDTH // 2, HUD_MARGIN_Y)))
            if self.shield_unlocked:
                self.draw_shield_meter()
        if self.muted:
            sound_off = "hud.sound_off_pad" if self.input_kind == "pad" else "hud.sound_off"
            text = self.small_font.render(self.tr(sound_off), True, WHITE)
            corner = (right, HEIGHT - HUD_MARGIN_Y)
            self.screen.blit(text, text.get_rect(bottomright=corner))

    def draw_extra_life(self):
        """The cue for a life just earned. It blinks for the first moments, then stays steady."""
        fresh = EXTRA_LIFE_CUE_STEPS - self.extra_life_steps < 40
        if fresh and not self.reduce_motion and (self.extra_life_steps // 6) % 2:
            return
        self.draw_centered(self.label_font, self.tr("play.extra_life"), 70, HIGHLIGHT)

    def draw_banner(self):
        number = self.level.number
        self.draw_centered(self.large_font, self.tr("banner.level", level=number), 180, TITLE_COLOR)
        if self.cleared_bonus:
            clear = self.tr("banner.clear", bonus=self.cleared_bonus)
            self.draw_centered(self.font, clear, 225, CYAN)
        if number == SHIELD_FROM_LEVEL:
            how = self.tr(
                "banner.shield_how_touch" if self.touch_enabled else "banner.shield_how_key"
            )
            self.draw_centered(self.font, self.tr("banner.shield", how=how), 255, HIGHLIGHT)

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

        hint = self.tr(
            {"touch": "title.hint_touch", "pad": "title.hint_pad", "keys": "title.hint"}[
                self.input_kind
            ]
        )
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
        words = self.tr(
            {"touch": "title.start_touch", "pad": "title.start_pad", "keys": "title.start"}[
                self.input_kind
            ]
        )
        prompt = self.label_font.render(words, True, TITLE_COLOR)
        prompt.set_alpha(255 if self.reduce_motion else 175 + int(80 * math.sin(self.time / 20)))
        self.screen.blit(prompt, prompt.get_rect(center=(WIDTH // 2, middle + 100)))

    def draw_game_over(self):
        if self.new_entry:
            initials = self.new_entry.initials
            if self.input_kind == "pad" and len(initials) < INITIALS_LENGTH:
                initials += PAD_LETTERS[self.pad_letter]  # The letter that A would add.
            typed = initials.ljust(INITIALS_LENGTH, "_")
            reached = self.tr("over.reached", score=self.score, level=self.level.number)
            save = {"touch": "over.save_touch", "pad": "over.save_pad", "keys": "over.save_key"}[
                self.input_kind
            ]
            self.draw_message(
                self.tr("over.new_high"),
                reached,
                self.tr("over.initials", initials=" ".join(typed)),
                self.tr(save),
            )
        else:
            reached = self.tr("over.reached", score=self.score, level=self.level.number)
            leave = self.tr(
                {"touch": "over.leave_touch", "pad": "over.leave_pad", "keys": "over.leave_key"}[
                    self.input_kind
                ]
            )
            self.draw_message(self.tr("over.title"), reached, leave)
        self.draw_scores(400)

    def draw_scores(self, top: int):
        """Draw the high score table, if there is one, starting at the given height."""
        if not self.scoreboard.entries:
            return
        self.draw_centered(self.font, self.tr("scores.title"), top, WHITE)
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

    def poll_controllers(self):
        """About once a second, look for a joystick that appeared (see Controllers.refresh)."""
        self.poll_count += 1
        if self.poll_count % FPS == 0:
            if self.controllers.refresh():
                self.splash_panel = self.make_splash_panel()  # Its hint says which controls.
                self.held_keys.clear()
            if self.dev.padinfo:
                self.pad_info = self.controllers.describe()

    async def run(self):
        while True:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    exit()
                elif event.type == pygame.WINDOWFOCUSLOST:
                    self.handle_focus_lost()
                elif event.type == pygame.KEYDOWN:
                    self.use_device("keys")
                    self.handle_keydown(event)
                elif event.type == pygame.KEYUP:
                    self.handle_keyup(event)
                elif event.type in (pygame.FINGERDOWN, pygame.FINGERMOTION, pygame.FINGERUP):
                    self.handle_finger(event)
                elif self.controllers.handles(event):
                    self.handle_controller_event(event)
                elif event.type == pygame.MOUSEBUTTONUP:
                    # A touch arrives as a finger and as a mouse click: only the finger is used.
                    if not getattr(event, "touch", False):
                        self.use_device("keys")
                        self.handle_mouseclick(pygame.mouse.get_pos())

            self.poll_controllers()
            self.advance(self.clock.tick(FPS))
            self.draw()
            pygame.display.update()

            await asyncio.sleep(0)
