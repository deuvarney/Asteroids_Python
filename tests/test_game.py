import pygame
import pytest
from conftest import step

from asteroids.constants import (
    ASTEROID_SPAWN_MIN_DISTANCE,
    EXTRA_LIFE_CUE_STEPS,
    EXTRA_LIFE_SCORE,
    FPS,
    HEIGHT,
    INITIAL_LIVES,
    INVULNERABLE_STEPS,
    LEVEL_BANNER_STEPS,
    MAX_STEPS_PER_FRAME,
    MISSILE_LIFESPAN,
    SHIP_NAMES,
    SHIP_RADIUS,
    SOUND_VOLUMES,
    WIDTH,
)
from asteroids.entities.asteroid import Asteroid
from asteroids.entities.sprite import Sprite
from asteroids.game import State
from asteroids.levels import (
    BREAKS_INTO,
    LARGE,
    MAX_LEVEL_ASTEROIDS,
    MAX_LEVEL_SPEED,
    SIZES,
    SMALL,
    level,
)
from asteroids.utils import wrapped_dist


def add_rock(game, center, size=LARGE):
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


def sizes(game):
    return sorted(rock.size.name for rock in game.rock_group)


def start(game):
    game.handle_mouseclick((WIDTH / 2, HEIGHT / 2))


def test_typing_initials_with_no_new_score_does_nothing(game):
    game.new_entry = None
    game.type_initials(pygame.K_a)
    assert game.new_entry is None


def test_window_is_titled_with_the_game_name(game):
    assert pygame.display.get_caption()[0] == "Asteroids"


def test_click_on_splash_starts_the_game(game):
    game.handle_mouseclick((0, 0))
    assert game.state is State.TITLE
    start(game)
    assert game.state is State.PLAYING


def shoot(game, center):
    info = game.assets.missile_info
    position = [center[0] - info.get_center()[0], center[1] - info.get_center()[1]]
    missile = Sprite(position, [0, 0], 0, 0, game.assets.missile_image, info, wraps=False)
    game.missile_group.add(missile)


@pytest.mark.parametrize("size", SIZES)
def test_a_shot_scores_by_size_and_breaks_the_rock(game, size):
    start(game)
    game.level = level(6)  # A level where asteroids break all the way down.
    add_rock(game, (100, 100), size)
    shoot(game, (100, 100))
    step(game)
    assert game.score == size.points
    assert not game.missile_group
    smaller = BREAKS_INTO[size]
    assert sizes(game) == ([smaller.name] * 2 if smaller else [])
    assert len(game.explosion_group) == 1


def test_ship_collision_costs_a_life_and_grants_a_moment_of_safety(game):
    start(game)
    step(game, LEVEL_BANNER_STEPS)
    game.rock_group.clear()
    game.invulnerable_steps = 0
    add_rock(game, (50, 50))  # Stops the level from counting as cleared.

    add_rock(game, game.my_ship.pos_center, SMALL)
    step(game)
    assert game.lives == INITIAL_LIVES - 1
    assert game.score == 0

    add_rock(game, game.my_ship.pos_center, SMALL)
    step(game, INVULNERABLE_STEPS)
    assert game.lives == INITIAL_LIVES - 1
    add_rock(game, game.my_ship.pos_center, SMALL)
    step(game)
    assert game.lives == INITIAL_LIVES - 2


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
        Sprite([100, 100], [1, 0], 0, 0, game.assets.missile_image, game.assets.missile_info)
    )
    step(game, MISSILE_LIFESPAN - 1)
    assert game.missile_group
    step(game)
    assert not game.missile_group


def test_missiles_disappear_off_the_screen(game):
    start(game)
    game.my_ship.pos[0] = WIDTH - 100
    game.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    step(game, 20)
    assert not game.missile_group


def test_a_ship_on_the_edge_fires_from_its_visible_nose(game):
    start(game)
    game.my_ship.pos[0] = WIDTH - 55  # center 10 pixels from the right edge
    game.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=pygame.K_SPACE))
    (missile,) = game.missile_group
    assert 0 <= missile.pos_center[0] < 100


def test_a_level_starts_with_a_banner_then_its_asteroids(game):
    start(game)
    assert game.level.number == 1
    step(game, LEVEL_BANNER_STEPS - 1)
    assert not game.rock_group
    step(game)
    assert sizes(game) == ["large"] * 4
    for rock in game.rock_group:
        distance = wrapped_dist(rock.pos_center, game.my_ship.pos_center)
        assert distance >= ASTEROID_SPAWN_MIN_DISTANCE - 0.001


def test_clearing_a_level_pays_a_bonus_and_starts_the_next(game):
    start(game)
    step(game, LEVEL_BANNER_STEPS)
    game.rock_group.clear()
    step(game)
    assert game.level.number == 2
    assert game.score == level(1).bonus
    assert game.cleared_bonus == level(1).bonus
    step(game, LEVEL_BANNER_STEPS)
    assert len(game.rock_group) == level(2).asteroids


def test_levels_get_harder_up_to_a_limit():
    assert [level(n).asteroids for n in (1, 2, 3)] == [4, 5, 6]
    assert [level(n).splits for n in range(1, 8)] == [0, 0, 0, 1, 1, 2, 2]
    assert level(1).speed < level(2).speed < level(3).speed
    assert level(100).asteroids == MAX_LEVEL_ASTEROIDS
    assert level(100).speed == MAX_LEVEL_SPEED


@pytest.mark.parametrize("number, shots_needed", [(1, 1), (3, 1), (4, 3), (6, 7)])
def test_asteroids_break_apart_only_from_later_levels(game, number, shots_needed):
    start(game)
    game.level = level(number)
    add_rock(game, (100, 100))
    shots = 0
    while game.rock_group:
        shoot(game, next(iter(game.rock_group)).pos_center)
        step(game)
        shots += 1
    assert shots == shots_needed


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


def test_no_clear_bonus_is_announced_when_nothing_was_cleared(game):
    start(game)
    game.start_level(3)
    assert game.cleared_bonus == 0
    game.draw()


@pytest.mark.parametrize("enter", [pygame.K_RETURN, pygame.K_KP_ENTER])
def test_enter_starts_the_game(game, enter):
    game.handle_keydown(key(pygame.KEYDOWN, enter))
    assert game.state is State.PLAYING


def test_leaving_the_game_over_screen_does_not_start_a_game(game):
    start(game)
    game.end_game()
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_RETURN))
    assert game.state is State.TITLE


def test_leaving_the_window_pauses_and_releases_the_keys(game):
    start(game)
    game.handle_keydown(key(pygame.KEYDOWN, pygame.K_UP))
    game.handle_focus_lost()
    assert game.state is State.PAUSED
    assert not game.held_keys

    game.handle_focus_lost()
    assert game.state is State.PAUSED, "leaving again must not resume"


def press(game, code):
    game.handle_keydown(key(pygame.KEYDOWN, code))


@pytest.mark.parametrize(("gap", "lives_lost"), [(1, 0), (-1, 1)])
def test_the_ship_is_hit_only_within_its_hit_circle(game, gap, lives_lost):
    start(game)
    x, y = game.my_ship.pos_center
    add_rock(game, (x, y + SHIP_RADIUS + SMALL.radius + gap), SMALL)
    step(game)
    assert game.lives == INITIAL_LIVES - lives_lost


@pytest.mark.parametrize("name", SHIP_NAMES)
def test_a_missile_is_first_seen_at_the_nose_of_each_ship(game, name):
    game.ship_name = name
    start(game)
    press(game, pygame.K_SPACE)
    step(game)
    (missile,) = game.missile_group
    nose = game.my_ship.nose
    assert 20 < nose <= 45
    assert missile.pos_center[0] - game.my_ship.pos_center[0] == pytest.approx(nose)


def test_q_while_paused_quits_to_the_title_without_saving(game):
    start(game)
    game.score = 500
    press(game, pygame.K_q)
    assert game.state is State.PLAYING, "Q does nothing during play"

    press(game, pygame.K_p)
    press(game, pygame.K_q)
    assert game.state is State.TITLE
    assert game.score == 0
    assert not game.scoreboard.entries
    assert not pygame.mixer.music.get_busy()

    start(game)
    assert game.state is State.PLAYING


def test_m_mutes_everything_until_pressed_again(game):
    press(game, pygame.K_m)
    start(game)
    assert pygame.mixer.music.get_volume() == 0
    assert all(sound.get_volume() == 0 for sound in game.assets.sounds.values())
    game.draw()

    press(game, pygame.K_m)
    assert pygame.mixer.music.get_volume() == 1
    shot = game.assets.sounds["shot"]
    assert shot.get_volume() == pytest.approx(SOUND_VOLUMES["shot"], abs=0.01)


def test_m_is_an_initial_while_entering_a_high_score(game):
    start(game)
    game.score = 500
    game.end_game()
    press(game, pygame.K_m)
    assert game.new_entry.initials == "M"
    assert not game.muted


def test_leaving_the_window_elsewhere_changes_nothing(game):
    game.handle_focus_lost()
    assert game.state is State.TITLE


@pytest.fixture
def heard(game, monkeypatch):
    """The names of the sounds the game asks for."""
    names = []
    monkeypatch.setattr(game, "play", names.append)
    return names


@pytest.mark.parametrize("name", SOUND_VOLUMES)
def test_every_sound_loads(game, name):
    assert game.assets.sounds[name].get_length() > 0


def test_levels_announce_how_they_began(game, heard):
    start(game)
    step(game, LEVEL_BANNER_STEPS)
    game.rock_group.clear()
    step(game)
    assert heard == ["level_start", "level_clear"]


def test_the_end_of_a_game_sounds_different_with_a_high_score(game, heard):
    start(game)
    game.end_game()
    assert heard[-1] == "game_over"
    start(game)
    game.score = 500
    game.end_game()
    assert heard[-1] == "high_score"


def test_menus_and_pausing_make_a_sound(game, heard):
    press(game, pygame.K_RIGHT)
    press(game, pygame.K_p)
    assert heard == ["menu_move"], "P does nothing on the title screen"
    start(game)
    press(game, pygame.K_p)
    press(game, pygame.K_q)
    assert heard[1:] == ["level_start", "pause", "confirm"]


def test_crossing_score_milestone_by_shooting_awards_an_extra_life(game, heard):
    start(game)
    step(game, LEVEL_BANNER_STEPS)
    game.rock_group.clear()
    game.score = EXTRA_LIFE_SCORE - LARGE.points
    add_rock(game, (100, 100), LARGE)
    add_rock(game, (200, 200), LARGE)  # Keep the level from clearing.
    shoot(game, (100, 100))
    step(game)

    assert game.lives == INITIAL_LIVES + 1
    assert game.next_extra_life_score == EXTRA_LIFE_SCORE * 2
    assert game.extra_life_cue_steps == EXTRA_LIFE_CUE_STEPS
    assert heard[-1] == "extra_life"
    game.draw()


def test_level_clear_bonus_can_award_an_extra_life(game, heard):
    start(game)
    step(game, LEVEL_BANNER_STEPS)
    game.score = EXTRA_LIFE_SCORE - level(1).bonus
    game.rock_group.clear()
    step(game)

    assert game.lives == INITIAL_LIVES + 1
    assert "extra_life" in heard
    assert heard[-1] == "level_clear"


def test_extra_lives_keep_awarding_at_each_milestone_and_cue_fades_out(game, heard):
    start(game)
    step(game, LEVEL_BANNER_STEPS)
    game.add_score(EXTRA_LIFE_SCORE * 2 + 100)
    assert game.lives == INITIAL_LIVES + 2
    assert game.extra_lives_awarded == 2
    assert game.next_extra_life_score == EXTRA_LIFE_SCORE * 3
    assert heard.count("extra_life") == 1
    game.draw()

    # Pausing holds the cue in place.
    press(game, pygame.K_p)
    step(game, 10)
    assert game.extra_life_cue_steps == EXTRA_LIFE_CUE_STEPS
    game.draw()

    press(game, pygame.K_p)
    step(game, EXTRA_LIFE_CUE_STEPS - 1)
    assert game.extra_life_cue_steps == 1
    game.draw()
    step(game)
    assert game.extra_life_cue_steps == 0

    # Ending the run clears the cue, and a new run resets the milestone threshold.
    game.add_score(EXTRA_LIFE_SCORE)
    assert game.extra_life_cue_steps == EXTRA_LIFE_CUE_STEPS
    game.end_game()
    assert game.extra_life_cue_steps == 0
    game.start_game()
    assert game.next_extra_life_score == EXTRA_LIFE_SCORE
    assert game.lives == INITIAL_LIVES
