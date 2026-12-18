"""Entry point for the desktop and web versions."""

import asyncio

# pygbag reads this file's imports to decide what to load in the browser.
import pygame  # noqa: F401

from asteroids.dev import load_options
from asteroids.game import AsteroidsGame

if __name__ == "__main__":
    asyncio.run(AsteroidsGame(dev=load_options()).run())
