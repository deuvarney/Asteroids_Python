import pygame
import pytest
from conftest import step

from asteroids.constants import (
    ASTEROID_SPAWN_MIN_COUNT,
    FPS,
    HEIGHT,
    INITIAL_LIVES,
    MAX_STEPS_PER_FRAME,
    ROCK_SPAWN_INTERVAL_FRAMES,
    WIDTH,
)
from asteroids.entities.sprite import Sprite


def add_rock(game, center):
    info = game.assets.asteroid_info
    pos = [center[0] - info.get_center()[0], center[1] - info.get_center()[1]]
    rock = Sprite(pos, [0, 0], 0, 0, game.assets.asteroid_image, info)
    game.rock_group.add(rock)
    return rock


def start(game):
    game.handle_mouseclick((WIDTH / 2, HEIGHT / 2))


def test_click_on_splash_starts_the_game(game):
    game.handle_mouseclick((0, 0))
    assert not game.started
    start(game)
    assert game.started


def test_missile_hit_scores_and_removes_the_rock(game):
    start(game)
    add_rock(game, (100, 100))
    missile = Sprite([95, 95], [0, 0], 0, 0, game.assets.missile_image, game.assets.missile_info)
    game.missile_group.add(missile)
    step(game)
    assert game.score == 1
    assert not game.rock_group and not game.missile_group
    assert len(game.explosion_group) == 1


def test_ship_collision_costs_a_life(game):
    start(game)
    add_rock(game, game.my_ship.pos_center)
    step(game)
    assert game.lives == INITIAL_LIVES - 1
    assert not game.rock_group


def test_losing_the_last_life_ends_the_game(game):
    start(game)
    game.lives = 1
    add_rock(game, game.my_ship.pos_center)
    add_rock(game, (50, 50))
    step(game)
    assert not game.started
    assert not game.rock_group


def test_missiles_expire(game):
    start(game)
    game.missile_group.add(
        Sprite([0, 0], [1, 0], 0, 0, game.assets.missile_image, game.assets.missile_info)
    )
    step(game, game.assets.missile_info.get_lifespan())
    assert not game.missile_group


def test_spawner_stops_at_the_maximum(game):
    for _ in range(200):
        game.asteroid_spawner()
    assert len(game.rock_group) == ASTEROID_SPAWN_MIN_COUNT + 1


def test_rocks_spawn_on_an_interval_while_playing(game, monkeypatch):
    spawns = []
    monkeypatch.setattr(game, "asteroid_spawner", lambda: spawns.append(1))

    step(game, ROCK_SPAWN_INTERVAL_FRAMES)
    assert not spawns, "nothing spawns before the game starts"

    start(game)
    step(game, ROCK_SPAWN_INTERVAL_FRAMES - 1)
    assert not spawns
    step(game)
    assert len(spawns) == 1


@pytest.mark.parametrize("fps", [20, 30, 60, 144])
def test_game_speed_does_not_depend_on_frame_rate(game, fps):
    for _ in range(fps * 2):
        game.advance(1000 / fps)
    assert game.time == pytest.approx(2 * FPS, abs=1)


def test_uneven_frame_timing_runs_one_step_per_frame(game):
    for elapsed in (16, 17, 17, 16, 18, 15) * 10:
        before = game.time
        game.advance(elapsed)
        assert game.time == before + 1


def test_a_long_stall_is_not_replayed_in_full(game):
    game.advance(10_000)
    assert game.time == MAX_STEPS_PER_FRAME


def test_drawing_does_not_move_anything(game):
    start(game)
    rock = add_rock(game, (100, 100))
    rock.vel = [1, 1]
    before = list(rock.pos)
    game.draw()
    assert rock.pos == before


def test_a_sprite_on_an_edge_is_drawn_on_both_sides(game):
    image = pygame.Surface((20, 20))
    image.fill((0, 255, 0))
    game.screen.fill((0, 0, 0))
    game.blit_wrapped(image, (WIDTH - 10, 100))
    assert game.screen.get_at((WIDTH - 5, 110))[:3] == (0, 255, 0)
    assert game.screen.get_at((5, 110))[:3] == (0, 255, 0)
