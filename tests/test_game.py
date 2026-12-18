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
    SHIP_NAMES,
    WIDTH,
)
from asteroids.entities.sprite import Sprite
from asteroids.game import State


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
    assert game.state is State.TITLE
    start(game)
    assert game.state is State.PLAYING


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
    assert game.state is State.GAME_OVER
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


def key(kind, code):
    return pygame.event.Event(kind, key=code)


def test_the_ship_cannot_be_flown_before_the_game_starts(game):
    before = (list(game.my_ship.pos), game.my_ship.angle)
    for code in (pygame.K_UP, pygame.K_LEFT, pygame.K_SPACE):
        game.handle_keydown(key(pygame.KEYDOWN, code))
    step(game, 30)
    assert (game.my_ship.pos, game.my_ship.angle) == before
    assert not game.missile_group


def test_restarting_resets_the_ship_and_sprites(game):
    start(game)
    ship_start = list(game.my_ship.pos)
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_UP))
    step(game, 30)
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_SPACE))
    game.handle_keyup(key(pygame.KEYUP, pygame.K_UP))
    game.end_game()
    game.handle_mouseclick((0, 0))
    assert game.state is State.TITLE
    start(game)
    assert game.my_ship.pos == ship_start
    assert game.my_ship.vel == [0, 0]
    assert not game.my_ship.thrust
    assert not game.missile_group and not game.explosion_group


def test_releasing_a_key_held_across_a_restart_does_not_leave_the_ship_spinning(game):
    start(game)
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_LEFT))
    game.end_game()
    game.state = State.TITLE
    start(game)
    game.handle_keyup(key(pygame.KEYUP, pygame.K_LEFT))
    step(game, 10)
    assert game.my_ship.angle == 0


@pytest.mark.parametrize("pause_key", [pygame.K_p, pygame.K_ESCAPE])
def test_pausing_freezes_the_game(game, pause_key):
    start(game)
    rock = add_rock(game, (100, 100))
    rock.vel = [1, 1]
    before = list(rock.pos)
    game.handle_keydown(key(pygame.KEYDOWN, pause_key))
    step(game, 30)
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_SPACE))
    assert game.state is State.PAUSED
    assert rock.pos == before and not game.missile_group

    game.handle_keydown(key(pygame.KEYDOWN, pause_key))
    step(game)
    assert rock.pos != before


def test_every_state_can_be_drawn(game):
    for state in State:
        game.state = state
        game.draw()


def test_arrows_choose_the_ship_on_the_title_screen(game):
    assert game.ship_name == SHIP_NAMES[0]
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_RIGHT))
    assert game.ship_name == SHIP_NAMES[1]
    for _ in range(2):
        game.handle_keydown(key(pygame.KEYDOWN, pygame.K_LEFT))
    assert game.ship_name == SHIP_NAMES[-1]


def test_the_chosen_ship_is_flown_and_kept(game):
    game.choose_ship(2)
    start(game)
    images = game.assets.ship_skins[SHIP_NAMES[2]]
    assert game.my_ship.original_image.get_at((45, 45)) == images.idle.get_at((45, 45))

    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_RIGHT))
    assert game.ship_name == SHIP_NAMES[2], "arrows only steer during play"
    game.end_game()
    assert game.ship_name == SHIP_NAMES[2]


@pytest.mark.parametrize("name", SHIP_NAMES)
def test_every_ship_has_two_frames(game, name):
    images = game.assets.ship_skins[name]
    for image in images:
        assert image.get_size() == (90, 90)
        assert image.get_bounding_rect().width > 20
