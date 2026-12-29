WIDTH = 800
HEIGHT = 600

COORDINATE = list[float]
VELOCITY = list[float]
SIZE = COORDINATE

# Display state constants
FPS = 60
# The game advances in fixed steps, so its speed doesn't depend on the frame rate.
STEP_MS = 1000 / FPS
# Frame timing within this much of one step counts as exactly one, to avoid stutter.
STEP_JITTER_MS = 2
# Limits how far the game catches up after a stall.
MAX_STEPS_PER_FRAME = 5

# Title screen. Change these to rename the game.
GAME_TITLE = "ASTEROIDS"
SPLASH_SIZE = (400, 300)

# How far the lives, score and other readouts sit from the screen edges.
HUD_MARGIN_X = 20
HUD_MARGIN_Y = 8

# Ship designs in src/assets/images/ships. The first is the default.
SHIP_NAMES = ("arrow", "scout", "interceptor", "vanguard", "crescent", "classic")

# Game state constants
INITIAL_LIVES = 3
INITIAL_SCORE = 0
# A life for every this many points, with a cue on screen for a while.
EXTRA_LIFE_EVERY = 5000
EXTRA_LIFE_CUE_STEPS = 150

# Asteroid constants. Sizes and level rules are in levels.py.
ASTEROID_MIN_SPEED = 0.4
ASTEROID_MAX_SPEED = 1.0
ASTEROID_MAX_SPIN = 0.1
ASTEROID_SPAWN_MIN_DISTANCE = 150

# Level constants
LEVEL_BANNER_STEPS = 2 * FPS
# How long the ship can't be hit after losing a life or when a level's asteroids appear.
INVULNERABLE_STEPS = 2 * FPS
BLINK_STEPS = 8

# Ship constants
# The hit area, a circle. The art is pointed, so this is smaller than its longest reach.
SHIP_RADIUS = 25
SHIP_THRUST_FADE_IN_TIME = 500
SHIP_THRUST_FADE_OUT_TIME = 1000
SHIP_THRUST_MULTIPLIER = 0.1
SHIP_TURN_SPEED = 2
# Pointing a stick turns the ship toward it, the short way round, each step by a share of what is
# left (so a small change eases in rather than jumping), but by at least AIM_TURN_MIN degrees (so
# it still arrives) and at most AIM_TURN_STEP (so a half turn takes about a quarter of a second).
AIM_TURN_STEP = 45
AIM_TURN_MIN = 1.5
AIM_TURN_EASE = 0.25
# The turn speed setting: whole steps, the middle one is the tuning above, and each four steps up or
# down doubles or halves the speed.
TURN_SPEED_MIN = 1
TURN_SPEED_MAX = 9
TURN_SPEED_DEFAULT = 5
SHIP_VELOCITY_MULTIPLIER = 0.98


# Shield constants. Charge is measured in steps of use.
SHIELD_FROM_LEVEL = 2
SHIELD_MAX_CHARGE = 3 * FPS
SHIELD_RECHARGE = 0.25  # Per step, so an empty shield refills in 12 seconds.
SHIELD_MIN_CHARGE = FPS // 2  # Needed to raise it.
SHIELD_HIT_COST = FPS
# Gives the pieces of a broken asteroid time to fly apart.
SHIELD_HIT_GRACE = FPS // 2
SHIELD_RADIUS = 44
# How long the shield meter lights up after a shot refills some charge.
SHIELD_GAIN_CUE_STEPS = FPS // 3

# Touch controls. Buttons are circles, measured in game pixels like everything else.
TOUCH_BUTTON_RADIUS = 52
TOUCH_FIRE_RADIUS = 60
TOUCH_PAUSE_RADIUS = 22
# A finger counts as on a button within this many radii of its center, so a thumb needn't be
# exact. The pause button is stricter, because pausing by accident costs more.
TOUCH_REACH = 1.3
TOUCH_PAUSE_REACH = 1.15
TOUCH_MARGIN = 24
# A touch that ends this close to where it began is a tap, not a drag.
TOUCH_TAP_DISTANCE = 40

# Missile constants
MISSILE_SIZE = 10
MISSILE_SPEED = 6
# In steps. Together with the speed, this sets the range.
MISSILE_LIFESPAN = 50

# Sound constants
# Every effect in src/assets/sound, by file name, with its volume from 0 to 1.
SOUND_VOLUMES = {
    "shot": 0.8,
    "thrust": 0.7,
    "explosion_large": 1.0,
    "explosion_medium": 1.0,
    "explosion_small": 1.0,
    "ship_destroyed": 1.0,
    "shield_up": 0.8,
    "shield_hit": 0.9,
    "shield_empty": 0.8,
    "level_start": 0.7,
    "level_clear": 0.8,
    "game_over": 0.9,
    "high_score": 0.8,
    "menu_move": 0.7,
    "confirm": 0.7,
    "pause": 0.6,
    "type": 0.6,
}
# How many effects can play at once.
SOUND_CHANNELS = 16
SOUNDTRACK_FADE_IN_TIME = 500
SOUNDTRACK_FADE_OUT_TIME = 1500

# Other constants
DEBRIS_SCROLL_SPEED = 0.25

# The settings screen. Sizes in pixels.
SETTINGS_PANEL_WIDTH = 520
SETTINGS_ROW_WIDTH = 460
SETTINGS_ROW_HEIGHT = 52
SETTINGS_ROW_GAP = 12
SETTINGS_ARROW_WIDTH = 56  # Wide enough for a finger.
SETTINGS_VALUE_WIDTH = 160  # Between the arrows; every value must fit, a test checks.
