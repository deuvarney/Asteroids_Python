import pygame
import pytest
from conftest import step

from asteroids.game import State
from asteroids.scores import (
    MAX_ENTRIES,
    STORAGE_KEY,
    BrowserStorage,
    FileStorage,
    Scoreboard,
)


@pytest.fixture
def board(tmp_path):
    return Scoreboard(FileStorage(tmp_path / "scores.json"))


def press(game, code):
    game.handle_keydown(pygame.event.Event(pygame.KEYDOWN, key=code))


def finish_game(game, score):
    game.start_game()
    game.score = score
    game.end_game()


def test_keeps_the_best_scores_in_order(board):
    for score in (3, 9, 1, 7, 5, 8):
        board.add(score)
    assert [entry.score for entry in board.entries] == [9, 8, 7, 5, 3]
    assert len(board.entries) == MAX_ENTRIES
    assert not board.qualifies(3)
    assert board.qualifies(4)


def test_zero_does_not_qualify(board):
    assert board.add(0) is None


def test_scores_survive_reloading(board):
    board.add(4).initials = "ABC"
    board.save()
    reloaded = Scoreboard(board.storage)
    assert [(e.score, e.initials) for e in reloaded.entries] == [(4, "ABC")]
    assert reloaded.entries[0].date


@pytest.mark.parametrize("text", ["", "not json", "{}", "[1]", '[{"score": "x"}]', "null"])
def test_damaged_data_gives_an_empty_table(tmp_path, text):
    path = tmp_path / "scores.json"
    path.write_text(text)
    board = Scoreboard(FileStorage(path))
    assert board.entries == []
    board.add(2)
    assert Scoreboard(FileStorage(path)).entries[0].score == 2


def test_a_failed_save_does_not_stop_the_game(tmp_path):
    blocker = tmp_path / "file"
    blocker.write_text("")
    board = Scoreboard(FileStorage(blocker / "scores.json"))
    assert board.add(2).score == 2


def test_browser_storage():
    class LocalStorage(dict):
        getItem = dict.get
        setItem = dict.__setitem__

    class Window:
        localStorage = LocalStorage()

    Scoreboard(BrowserStorage(Window())).add(6)
    assert STORAGE_KEY in Window.localStorage
    assert Scoreboard(BrowserStorage(Window())).entries[0].score == 6


def test_entering_initials(game):
    finish_game(game, 12)
    for code in (pygame.K_a, pygame.K_p, pygame.K_x, pygame.K_BACKSPACE, pygame.K_7, pygame.K_z):
        press(game, code)
    press(game, pygame.K_RETURN)
    assert game.new_entry is None
    assert game.state is State.GAME_OVER, "the table is shown before returning to the title"
    assert Scoreboard(game.scoreboard.storage).entries[0].initials == "AP7"

    press(game, pygame.K_RETURN)
    assert game.state is State.TITLE


def test_the_score_is_saved_before_initials_are_entered(game):
    finish_game(game, 12)
    assert Scoreboard(game.scoreboard.storage).entries[0].score == 12


def test_a_click_confirms_initials_then_leaves(game):
    finish_game(game, 12)
    game.handle_mouseclick((0, 0))
    assert game.new_entry is None and game.state is State.GAME_OVER
    game.handle_mouseclick((0, 0))
    assert game.state is State.TITLE


def test_no_initials_are_asked_without_a_high_score(game):
    finish_game(game, 0)
    assert game.new_entry is None
    press(game, pygame.K_RETURN)
    assert game.state is State.TITLE


def test_screens_with_scores_can_be_drawn(game):
    finish_game(game, 12)
    game.draw()
    press(game, pygame.K_RETURN)
    game.draw()
    game.state = State.TITLE
    step(game)
    game.draw()
