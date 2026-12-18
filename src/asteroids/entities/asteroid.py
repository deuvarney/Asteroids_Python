from pygame import Surface

from asteroids.entities.sprite import Sprite
from asteroids.image_info import ImageInfo
from asteroids.levels import AsteroidSize


class Asteroid(Sprite):
    """A spinning rock of a given size."""

    def __init__(
        self,
        center,
        velocity,
        spin: float,
        size: AsteroidSize,
        image: Surface,
        info: ImageInfo,
    ):
        position = [center[0] - info.get_center()[0], center[1] - info.get_center()[1]]
        super().__init__(position, velocity, 0, spin, image, info)
        self.size = size
