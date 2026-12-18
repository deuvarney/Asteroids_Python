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
START_PROMPT = "CLICK TO START"
SPLASH_SIZE = (400, 300)

# Ship designs in src/assets/images/ships. The first is the default.
SHIP_NAMES = ("arrow", "scout", "interceptor", "vanguard", "crescent", "classic")

# Game state constants
INITIAL_LIVES = 3
INITIAL_SCORE = 0

# ASTEROID constants
ASTEROID_ACC_MULTIPLIER = 0.2
ASTEROID_ACC_ADJUSTMENT = 0.1
ASTEROID_SPAWN_MIN_COUNT = 2
ASTEROID_SPAWN_MIN_DISTANCE = 100
ASTEROID_VELOCITY_MULTIPLIER = 0.6
ASTEROID_VELOCITY_ADJUSTMENT = 0.3

# Ship constants
SHIP_THRUST_FADE_IN_TIME = 500
SHIP_THRUST_FADE_OUT_TIME = 1000
SHIP_THRUST_MULTIPLIER = 0.1
SHIP_TURN_SPEED = 2
SHIP_VELOCITY_MULTIPLIER = 0.98


# Missile constants
MISSILE_SIZE = 10
MISSILE_SPEED = 6

# Sound constants
SOUNDTRACK_FADE_IN_TIME = 500
SOUNDTRACK_FADE_OUT_TIME = 1500

# Other constants
DEBRIS_SCROLL_SPEED = 0.25
ROCK_SPAWN_INTERVAL_FRAMES = 2 * FPS
