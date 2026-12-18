"""Run the game headlessly for tests."""

import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

os.environ["SDL_VIDEODRIVER"] = "dummy"
os.environ["SDL_AUDIODRIVER"] = "dummy"
# Assets are loaded with paths relative to the repository root.
os.chdir(ROOT)
sys.path.insert(0, str(ROOT))

import random

import pytest

import main


@pytest.fixture
def game():
    random.seed(1)
    game = main.AsteroidsGame()
    yield game
    main.pygame.time.set_timer(main.SPAWN_ROCK_EVENT, 0)
    main.pygame.event.clear()


def step(game, frames=1):
    """Advance the game. Sprites currently move while being drawn, so call both."""
    for _ in range(frames):
        game.update()
        game.draw()
