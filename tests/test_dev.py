import pygame
import pytest
from conftest import step

from asteroids.constants import INITIAL_LIVES, LEVEL_BANNER_STEPS
from asteroids.dev import MAX_START_LEVEL, DevOptions, from_args, from_query
from asteroids.game import State


def press(game, code):
    game.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=code))
    game.handle_keyup(pygame.event.Event(pygame.KEYUP, key=code))


@pytest.fixture
def dev_game(game):
    game.dev = DevOptions(enabled=True)
    return game


@pytest.mark.parametrize(
    "args, expected",
    [
        ([], DevOptions()),
        (["--dev"], DevOptions(enabled=True)),
        (["--level", "4"], DevOptions(enabled=True, start_level=4)),
        (["--level", "0"], DevOptions(enabled=True, start_level=1)),
    ],
)
def test_command_line(args, expected):
    assert from_args(args) == expected


@pytest.mark.parametrize(
    "query, expected",
    [
        ("", DevOptions()),
        ("?other=1", DevOptions()),
        ("?dev", DevOptions(enabled=True)),
        ("?level=6", DevOptions(enabled=True, start_level=6)),
        ("?level=abc", DevOptions(enabled=True, start_level=1)),
        ("?level=1000", DevOptions(enabled=True, start_level=MAX_START_LEVEL)),
    ],
)
def test_page_address(query, expected):
    assert from_query(query) == expected


def test_pick_the_starting_level(dev_game):
    for code in (pygame.K_UP, pygame.K_UP, pygame.K_UP, pygame.K_DOWN):
        press(dev_game, code)
    dev_game.start_game()
    assert dev_game.level.number == 3


def test_jump_between_levels(dev_game):
    dev_game.start_game()
    step(dev_game, LEVEL_BANNER_STEPS)
    press(dev_game, pygame.K_n)
    assert dev_game.level.number == 2
    assert not dev_game.rock_group and dev_game.score == 0
    press(dev_game, pygame.K_b)
    press(dev_game, pygame.K_b)
    assert dev_game.level.number == 1


def test_invincibility(dev_game):
    dev_game.start_game()
    step(dev_game, LEVEL_BANNER_STEPS)
    press(dev_game, pygame.K_i)
    dev_game.invulnerable_steps = 0
    next(iter(dev_game.rock_group)).pos = list(dev_game.my_ship.pos)
    step(dev_game)
    assert dev_game.lives == INITIAL_LIVES


def test_dev_scores_are_not_saved(dev_game):
    dev_game.start_game()
    dev_game.score = 500
    dev_game.end_game()
    assert dev_game.new_entry is None
    assert not dev_game.scoreboard.entries
    dev_game.draw()


def test_dev_keys_do_nothing_in_a_normal_game(game):
    press(game, pygame.K_UP)
    game.start_game()
    press(game, pygame.K_n)
    press(game, pygame.K_i)
    assert game.state is State.PLAYING
    assert game.level.number == 1 and not game.invincible
