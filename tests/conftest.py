"""Run the game headlessly for tests."""

import os
import random
from pathlib import Path

import pygame
import pytest

ROOT = Path(__file__).resolve().parent.parent

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"

from asteroids.game import AsteroidsGame
from asteroids.scores import FileStorage, Scoreboard


@pytest.fixture
def game(tmp_path):
    random.seed(1)
    # Never touch the player's real high scores.
    game = AsteroidsGame(Scoreboard(FileStorage(tmp_path / "scores.json")))
    yield game
    pygame.event.clear()


def step(game, steps=1):
    """Advance the game by a number of fixed steps."""
    for _ in range(steps):
        game.update()
