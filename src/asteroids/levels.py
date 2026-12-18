"""Rules for levels and asteroids. The numbers are starting values, meant to be tuned by playing."""

from dataclasses import dataclass

# Large asteroids in a level: one more every second level, up to the maximum.
FIRST_LEVEL_ASTEROIDS = 3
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


LARGE = AsteroidSize("large", pixels=90, radius=40, speed=1.0, points=10)
MEDIUM = AsteroidSize("medium", pixels=60, radius=27, speed=1.4, points=20)
SMALL = AsteroidSize("small", pixels=38, radius=17, speed=1.8, points=40)
SIZES = (LARGE, MEDIUM, SMALL)
# What each size breaks into. Small asteroids are destroyed outright.
BREAKS_INTO = {LARGE: MEDIUM, MEDIUM: SMALL, SMALL: None}


@dataclass(frozen=True)
class Level:
    number: int
    asteroids: int
    speed: float

    @property
    def bonus(self) -> int:
        return LEVEL_BONUS * self.number


def level(number: int) -> Level:
    return Level(
        number,
        asteroids=min(MAX_LEVEL_ASTEROIDS, FIRST_LEVEL_ASTEROIDS + number // 2),
        speed=min(MAX_LEVEL_SPEED, 1 + SPEED_PER_LEVEL * (number - 1)),
    )
