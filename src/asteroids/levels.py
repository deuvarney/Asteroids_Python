"""Rules for levels and asteroids. The numbers are starting values, meant to be tuned by playing."""

from dataclasses import dataclass

# For each early level: how many large asteroids, and how many times they break apart.
# 0: destroyed outright. 1: into two medium. 2: medium ones also break into two small.
EARLY_LEVELS = ((4, 0), (5, 0), (6, 0), (4, 1), (5, 1), (4, 2))
# After the table, one more large asteroid every second level, up to the maximum.
MAX_LEVEL_ASTEROIDS = 8
# Asteroids get this much faster each level, up to the maximum.
SPEED_PER_LEVEL = 0.15
MAX_LEVEL_SPEED = 2.0
# Points for clearing a level, multiplied by the level number.
LEVEL_BONUS = 100


@dataclass(frozen=True)
class AsteroidSize:
    name: str
    pixels: int
    radius: int
    speed: float
    points: int
    shield_charge: int


LARGE = AsteroidSize("large", pixels=90, radius=40, speed=1.0, points=10, shield_charge=10)
MEDIUM = AsteroidSize("medium", pixels=60, radius=27, speed=1.4, points=20, shield_charge=20)
SMALL = AsteroidSize("small", pixels=38, radius=17, speed=1.8, points=40, shield_charge=40)
SIZES = (LARGE, MEDIUM, SMALL)
# What each size breaks into. Small asteroids are destroyed outright.
BREAKS_INTO = {LARGE: MEDIUM, MEDIUM: SMALL, SMALL: None}


@dataclass(frozen=True)
class Level:
    number: int
    asteroids: int
    speed: float
    splits: int

    @property
    def bonus(self) -> int:
        return LEVEL_BONUS * self.number


def level(number: int) -> Level:
    if number <= len(EARLY_LEVELS):
        asteroids, splits = EARLY_LEVELS[number - 1]
    else:
        last_asteroids, splits = EARLY_LEVELS[-1]
        extra = (number - len(EARLY_LEVELS)) // 2
        asteroids = min(MAX_LEVEL_ASTEROIDS, last_asteroids + extra)
    speed = min(MAX_LEVEL_SPEED, 1 + SPEED_PER_LEVEL * (number - 1))
    return Level(number, asteroids, speed, splits)
