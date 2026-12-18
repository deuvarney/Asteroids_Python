"""Drive the real main loop with posted input events."""

import asyncio

import pygame
import pytest

from asteroids.constants import HEIGHT, INITIAL_LIVES, INITIAL_SCORE, WIDTH
from asteroids.entities.asteroid import Asteroid
from asteroids.game import State
from asteroids.levels import SMALL


class Player:
    """Sends input to a running game, the way a person would."""

    async def frames(self, count=1):
        for _ in range(count):
            await asyncio.sleep(0)

    async def click(self):
        pygame.event.post(pygame.event.Event(pygame.MOUSEBUTTONUP, button=1))
        await self.frames(2)

    async def press(self, key):
        pygame.event.post(pygame.event.Event(pygame.KEYDOWN, key=key))
        await self.frames(2)

    async def release(self, key):
        pygame.event.post(pygame.event.Event(pygame.KEYUP, key=key))
        await self.frames(2)


class NoWaitClock:
    def tick(self, fps):
        return 1000 / fps


def play(game, script):
    async def session():
        loop = asyncio.create_task(game.run())
        try:
            await asyncio.wait_for(script(Player()), timeout=20)
            assert not loop.done(), "the game loop stopped"
        finally:
            loop.cancel()

    asyncio.run(session())


@pytest.fixture
def running(game, monkeypatch):
    game.clock = NoWaitClock()
    # The dummy video driver has no pointer, so place it on the splash screen.
    monkeypatch.setattr(pygame.mouse, "get_pos", lambda: (WIDTH // 2, HEIGHT // 2))
    pygame.event.clear()
    return game


def test_start_move_and_fire(running):
    async def script(player):
        await player.click()
        assert running.state is State.PLAYING

        await player.press(pygame.K_RIGHT)
        await player.frames(10)
        await player.release(pygame.K_RIGHT)
        assert running.my_ship.angle != 0

        before = list(running.my_ship.pos)
        await player.press(pygame.K_UP)
        await player.frames(20)
        await player.release(pygame.K_UP)
        assert running.my_ship.pos != before

        await player.press(pygame.K_SPACE)
        assert len(running.missile_group) == 1

    play(running, script)


def test_game_over_and_restart(running):
    async def script(player):
        await player.click()
        running.score = 5
        running.lives = 1
        size = SMALL
        running.rock_group.add(
            Asteroid(
                running.my_ship.pos_center,
                [0, 0],
                0,
                size,
                running.assets.asteroid_images[size],
                running.assets.asteroid_infos[size],
            )
        )
        await player.frames(2)
        assert running.state is State.GAME_OVER

        # A new high score asks for initials first.
        await player.press(pygame.K_a)
        await player.press(pygame.K_RETURN)
        assert running.scoreboard.entries[0].initials == "A"

        await player.press(pygame.K_RETURN)
        assert running.state is State.TITLE

        await player.click()
        assert running.state is State.PLAYING
        assert (running.lives, running.score) == (INITIAL_LIVES, INITIAL_SCORE)

    play(running, script)


def test_choose_a_ship_then_play(running):
    async def script(player):
        first = running.ship_name
        await player.press(pygame.K_RIGHT)
        await player.release(pygame.K_RIGHT)
        assert running.ship_name != first

        await player.click()
        assert running.state is State.PLAYING
        assert running.my_ship.angle == 0

    play(running, script)


def test_start_with_the_keyboard(running):
    async def script(player):
        await player.press(pygame.K_RETURN)
        assert running.state is State.PLAYING

    play(running, script)


def test_losing_focus_pauses(running):
    async def script(player):
        await player.click()
        pygame.event.post(pygame.event.Event(pygame.WINDOWFOCUSLOST))
        await player.frames(2)
        assert running.state is State.PAUSED

    play(running, script)


def test_pause_and_resume(running):
    async def script(player):
        await player.click()
        await player.press(pygame.K_p)
        assert running.state is State.PAUSED
        paused_at = running.time
        await player.frames(10)
        assert running.time == paused_at

        await player.press(pygame.K_p)
        assert running.state is State.PLAYING
        assert running.time > paused_at

    play(running, script)
