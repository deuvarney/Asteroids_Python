WIDTH = 800
HEIGHT = 600

COORDINATE = list[int]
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
START_PROMPT = "CLICK OR PRESS ENTER"
SPLASH_SIZE = (400, 300)

# How far the lives, score and other readouts sit from the screen edges.
HUD_MARGIN_X = 20
HUD_MARGIN_Y = 8

# Ship designs in src/assets/images/ships. The first is the default.
SHIP_NAMES = ("arrow", "scout", "interceptor", "vanguard", "crescent", "classic")

# Game state constants
INITIAL_LIVES = 3
INITIAL_SCORE = 0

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
