import pygame
import pytest
from conftest import step

from asteroids.constants import (
    INITIAL_LIVES,
    LEVEL_BANNER_STEPS,
    SHIELD_GAIN_CUE_STEPS,
    SHIELD_HIT_COST,
    SHIELD_MAX_CHARGE,
    SHIELD_MIN_CHARGE,
    SHIELD_RADIUS,
    SHIELD_RECHARGE,
)
from asteroids.entities.asteroid import Asteroid
from asteroids.entities.sprite import Sprite
from asteroids.levels import SIZES, SMALL


def hold_down(game):
    game.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_DOWN))


def release_down(game):
    game.handle_keyup(pygame.event.Event(pygame.KEYUP, key=pygame.K_DOWN))


def add_rock(game, center, size=SMALL):
    rock = Asteroid(
        center,
        [0, 0],
        0,
        size,
        game.assets.asteroid_images[size],
        game.assets.asteroid_infos[size],
    )
    game.rock_group.add(rock)
    return rock


def shoot(game, center):
    info = game.assets.missile_info
    position = [center[0] - info.get_center()[0], center[1] - info.get_center()[1]]
    missile = Sprite(position, [0, 0], 0, 0, game.assets.missile_image, info, wraps=False)
    game.missile_group.add(missile)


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


def test_smaller_asteroids_refill_more_shield():
    assert 0 < SIZES[0].shield_charge < SIZES[1].shield_charge < SIZES[2].shield_charge


@pytest.mark.parametrize("size", SIZES)
def test_a_shot_refills_the_shield_by_asteroid_size(playing, size):
    start = 10
    playing.shield_charge = start
    playing.rock_group.clear()
    add_rock(playing, (700, 500))  # Stops the level from counting as cleared.
    add_rock(playing, (50, 50), size)
    shoot(playing, (50, 50))
    step(playing)
    expected = start + SHIELD_RECHARGE + size.shield_charge
    assert playing.shield_charge == pytest.approx(expected)
    assert playing.score == size.points


def test_a_shot_refill_caps_at_full_charge_and_lights_the_meter(playing):
    playing.shield_charge = SHIELD_MAX_CHARGE - 1
    playing.rock_group.clear()
    add_rock(playing, (700, 500))
    add_rock(playing, (50, 50), SMALL)
    shoot(playing, (50, 50))
    step(playing)
    assert playing.shield_charge == SHIELD_MAX_CHARGE
    assert playing.shield_gain_cue == SHIELD_GAIN_CUE_STEPS
    playing.draw()
    step(playing, SHIELD_GAIN_CUE_STEPS)
    assert playing.shield_gain_cue == 0


def test_a_shot_at_full_charge_caps_without_lighting_the_meter(playing):
    playing.shield_charge = SHIELD_MAX_CHARGE
    playing.rock_group.clear()
    add_rock(playing, (700, 500))
    add_rock(playing, (50, 50), SMALL)
    shoot(playing, (50, 50))
    step(playing)
    assert playing.shield_charge == SHIELD_MAX_CHARGE
    assert not playing.shield_gain_cue


def test_ending_the_game_clears_the_meter_cue(playing):
    playing.shield_charge = 10
    playing.rock_group.clear()
    add_rock(playing, (700, 500))
    add_rock(playing, (50, 50), SMALL)
    shoot(playing, (50, 50))
    step(playing)
    assert playing.shield_gain_cue == SHIELD_GAIN_CUE_STEPS
    playing.end_game()
    assert not playing.shield_gain_cue


def test_a_shot_refills_a_spent_shield_without_raising_it(playing):
    playing.shield_charge = 0
    playing.shield_spent = True
    hold_down(playing)
    playing.rock_group.clear()
    add_rock(playing, (700, 500))
    add_rock(playing, (50, 50), SMALL)
    shoot(playing, (50, 50))
    step(playing)
    assert playing.shield_charge == pytest.approx(SHIELD_RECHARGE + SMALL.shield_charge)
    assert not playing.shield_up
    assert playing.shield_spent


def test_a_shield_kill_does_not_refill_the_shield(playing):
    holding_charge = SHIELD_HIT_COST + SHIELD_MIN_CHARGE
    playing.shield_charge = holding_charge
    hold_down(playing)
    add_rock(playing, playing.my_ship.pos_center)
    step(playing)
    assert playing.shield_charge == holding_charge - 1 - SHIELD_HIT_COST
    assert not playing.shield_gain_cue


def test_the_shield_can_be_heard(playing, monkeypatch):
    heard = []
    monkeypatch.setattr(playing, "play", heard.append)
    hold_down(playing)
    add_rock(playing, playing.my_ship.pos_center)
    step(playing)
    step(playing, SHIELD_MAX_CHARGE)
    assert heard == ["shield_up", "shield_hit", "shield_empty"]
