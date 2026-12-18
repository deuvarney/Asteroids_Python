import pygame
import pytest
from conftest import step

from asteroids.constants import (
    INITIAL_LIVES,
    LEVEL_BANNER_STEPS,
    SHIELD_HIT_COST,
    SHIELD_MAX_CHARGE,
    SHIELD_MIN_CHARGE,
    SHIELD_RADIUS,
)
from asteroids.entities.asteroid import Asteroid
from asteroids.levels import SMALL


def hold_down(game):
    game.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))


def release_down(game):
    game.handle_keyup(pygame.event.Event(pygame.KEYUP, key=pygame.K_DOWN))


def add_rock(game, center):
    rock = Asteroid(
        center,
        [0, 0],
        0,
        SMALL,
        game.assets.asteroid_images[SMALL],
        game.assets.asteroid_infos[SMALL],
    )
    game.rock_group.add(rock)
    return rock


@pytest.fixture
def playing(game):
    """A game on level 2, past the banner, with one asteroid out of the way."""
    game.start_game()
    game.start_level(2)
    step(game, LEVEL_BANNER_STEPS)
    game.rock_group.clear()
    add_rock(game, (50, 50))
    game.invulnerable_steps = 0
    return game


def test_no_shield_on_the_first_level(game):
    game.start_game()
    hold_down(game)
    step(game)
    assert not game.shield_up


def test_the_shield_breaks_rocks_without_costing_a_life(playing):
    hold_down(playing)
    rock = add_rock(playing, playing.my_ship.pos_center)
    step(playing)
    assert playing.lives == INITIAL_LIVES
    assert rock not in playing.rock_group
    assert playing.shield_charge == SHIELD_MAX_CHARGE - 1 - SHIELD_HIT_COST
    assert playing.score == 0


def test_the_shield_reaches_as_far_as_it_is_drawn(playing):
    hold_down(playing)
    x, y = playing.my_ship.pos_center
    rock = add_rock(playing, (x, y + SHIELD_RADIUS + SMALL.radius - 1))
    step(playing)
    assert rock not in playing.rock_group


def test_an_empty_shield_needs_recharging_and_a_new_press(playing):
    hold_down(playing)
    step(playing, SHIELD_MAX_CHARGE)
    assert playing.shield_charge == 0

    step(playing, SHIELD_MIN_CHARGE * 8)
    assert not playing.shield_up, "holding the key must not make it flicker back on"

    release_down(playing)
    step(playing)
    hold_down(playing)
    step(playing)
    assert playing.shield_up


def test_a_nearly_empty_shield_cannot_be_raised(playing):
    playing.shield_charge = 0
    step(playing, 40)
    hold_down(playing)
    step(playing)
    assert not playing.shield_up
    assert 0 < playing.shield_charge < SHIELD_MIN_CHARGE


def test_releasing_the_key_lowers_the_shield(playing):
    hold_down(playing)
    step(playing)
    assert playing.shield_up
    release_down(playing)
    step(playing)
    assert not playing.shield_up


def test_a_new_game_has_a_full_shield(playing):
    hold_down(playing)
    step(playing, 30)
    release_down(playing)
    playing.end_game()
    playing.start_game()
    assert playing.shield_charge == SHIELD_MAX_CHARGE
    assert not playing.shield_up


def test_the_shield_can_be_drawn(playing):
    hold_down(playing)
    step(playing)
    playing.draw()
    playing.start_level(2)
    playing.draw()


def test_the_shield_can_be_heard(playing, monkeypatch):
    heard = []
    monkeypatch.setattr(playing, "play", heard.append)
    hold_down(playing)
    add_rock(playing, playing.my_ship.pos_center)
    step(playing)
    step(playing, SHIELD_MAX_CHARGE)
    assert heard == ["shield_up", "shield_hit", "shield_empty"]
