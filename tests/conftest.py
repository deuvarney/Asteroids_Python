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


def step(game, frames=1):
    """Advance the game. Sprites currently move while being drawn, so call both."""
    for _ in range(frames):
        game.update()
        game.draw()
