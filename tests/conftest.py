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


@pytest.fixture
def game():
    random.seed(1)
    game = AsteroidsGame()
    yield game
    pygame.event.clear()


def step(game, steps=1):
    """Advance the game by a number of fixed steps."""
    for _ in range(steps):
        game.update()
