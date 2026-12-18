import pytest
from pygame import Surface

from asteroids.constants import HEIGHT, SHIP_VELOCITY_MULTIPLIER, WIDTH
from asteroids.entities.sprite import Sprite
from asteroids.image_info import ImageInfo
from asteroids.utils import angle_to_vector, dist


def make_sprite(pos, vel=(0, 0), radius=5, lifespan=None):
    info = ImageInfo([5, 5], [10, 10], radius, lifespan)
    return Sprite(list(pos), list(vel), 0, 0, Surface((10, 10)), info)


def test_dist():
    assert dist([0, 0], [3, 4]) == 5


@pytest.mark.parametrize("angle, expected", [(0, (1, 0)), (90, (0, -1)), (180, (-1, 0))])
def test_angle_to_vector(angle, expected):
    assert angle_to_vector(angle) == pytest.approx(list(expected), abs=1e-9)


def test_sprite_wraps_around_the_screen():
    sprite = make_sprite([WIDTH - 1, 0], vel=[2, -1])
    sprite.update()
    assert sprite.pos == [1, HEIGHT - 1]


def test_sprite_expires_after_its_lifespan():
    sprite = make_sprite([0, 0], lifespan=3)
    assert [sprite.update() for _ in range(3)] == [False, False, True]


def test_collision_depends_on_combined_radius():
    a = make_sprite([0, 0])
    assert a.collide(make_sprite([10, 0]))
    assert not a.collide(make_sprite([11, 0]))


def test_ship_friction(game):
    game.my_ship.vel = [1.0, 0.0]
    game.my_ship.update()
    assert game.my_ship.vel == [SHIP_VELOCITY_MULTIPLIER, 0.0]
