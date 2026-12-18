"""Build the web version and play it in a headless browser.

Needs network access (pygbag loads its runtime from a CDN). Run with:
    uv run --group web pytest -m web
"""

import functools
import http.server
import json
import subprocess
import sys
import threading
import time

import pygame
import pytest
from conftest import ROOT

from asteroids.constants import HEIGHT, WIDTH
from asteroids.scores import STORAGE_KEY

sync_api = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.web


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def site():
    command = [sys.executable, "-m", "pygbag", "--title", "Asteroids"]
    command += ["--template", "web/index.tmpl", "--icon", "web/favicon.png"]
    subprocess.run(command + ["--build", "src/main.py"], cwd=ROOT, check=True, capture_output=True)
    handler = functools.partial(QuietHandler, directory=str(ROOT / "src" / "build" / "web"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


def near_white_pixels(page, path, xs, ys):
    """Count near-white pixels, sampling every other one, in part of the screen."""
    page.screenshot(path=path)
    image = pygame.image.load(str(path))
    return sum(min(image.get_at((x, y))[:3]) > 200 for x in xs[::2] for y in ys[::2])


def wait_until(page, condition, seconds, action=None):
    deadline = time.monotonic() + seconds
    while time.monotonic() < deadline:
        if condition():
            return True
        if action:
            action()
        page.wait_for_timeout(250)
    return False


def test_web_build_starts_and_keeps_running(site, tmp_path):
    shot = tmp_path / "screen.png"
    with sync_api.sync_playwright() as playwright:
        browser = playwright.chromium.launch()
        page = browser.new_page(viewport={"width": WIDTH, "height": HEIGHT})
        saved = json.dumps([{"score": 88888, "date": "2000-01-01", "initials": "WWW", "level": 9}])
        page.add_init_script(f"localStorage.setItem({STORAGE_KEY!r}, {saved!r})")
        page.goto(site)
        title = page.locator("#game-title")
        assert page.title() == "Asteroids"
        assert title.count() == 1, "the custom page template wasn't used"

        def splash_showing():
            return near_white_pixels(page, shot, range(220, 580), range(175, 225)) > 250

        def click_corner():
            page.mouse.click(10, 10, delay=200)

        def click_splash():
            page.mouse.click(WIDTH // 2, HEIGHT // 2, delay=200)

        # A click unlocks audio. It must miss the splash, or it could start the game unseen.
        # The page's own loading title must go first: it sits where the splash title does.
        assert wait_until(page, title.is_hidden, 45, click_corner), "the game never loaded"
        assert wait_until(page, splash_showing, 5), "the splash screen never appeared"
        # The saved score is listed under the splash screen.
        assert near_white_pixels(page, shot, range(250, 550), range(465, 530)) > 100
        assert wait_until(page, lambda: not splash_showing(), 15, click_splash), (
            "clicking the splash screen did not start the game"
        )

        for key in ("ArrowLeft", "ArrowUp", "Space"):
            page.keyboard.press(key, delay=200)
        # Long enough for asteroids to spawn.
        page.wait_for_timeout(2500)

        page.keyboard.press("p", delay=200)
        page.wait_for_timeout(500)
        paused = page.screenshot()
        page.wait_for_timeout(500)
        assert page.screenshot() == paused, "pausing did not freeze the game"

        page.keyboard.press("p", delay=200)
        page.wait_for_timeout(500)
        assert page.screenshot() != paused, "the game loop stopped"

        page.evaluate("window.dispatchEvent(new FocusEvent('blur'))")
        page.wait_for_timeout(500)
        left = page.screenshot()
        page.wait_for_timeout(500)
        assert page.screenshot() == left, "leaving the window did not pause the game"

        # A large window must not stretch the art past the limit set in the page template.
        page.set_viewport_size({"width": 1920, "height": 1080})
        page.wait_for_timeout(500)
        box = page.locator("#canvas").bounding_box()
        assert (box["width"], box["height"]) == (960, 720)
        browser.close()
