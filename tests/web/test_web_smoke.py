"""Build the web version and play it in a headless browser.

Needs network access (pygbag loads its runtime from a CDN). Run with:
    uv run --group web pytest -m web
"""

import functools
import http.server
import subprocess
import sys
import threading
import time

import pygame
import pytest
from conftest import ROOT

from asteroids.constants import HEIGHT, WIDTH

sync_api = pytest.importorskip("playwright.sync_api")
pytestmark = pytest.mark.web


class QuietHandler(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


@pytest.fixture(scope="module")
def site():
    subprocess.run(
        [sys.executable, "-m", "pygbag", "--title", "Asteroids", "--build", "src/main.py"],
        cwd=ROOT,
        check=True,
        capture_output=True,
    )
    handler = functools.partial(QuietHandler, directory=str(ROOT / "src" / "build" / "web"))
    server = http.server.ThreadingHTTPServer(("127.0.0.1", 0), handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


def splash_pixels(page, path):
    """Count near-white pixels where the splash screen text is drawn."""
    page.screenshot(path=path)
    image = pygame.image.load(str(path))
    return sum(
        min(image.get_at((x, y))[:3]) > 200 for x in range(220, 580, 2) for y in range(245, 350, 2)
    )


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
        page.goto(site)

        def splash_showing():
            return splash_pixels(page, shot) > 500

        def click_corner():
            page.mouse.click(10, 10, delay=200)

        def click_splash():
            page.mouse.click(WIDTH // 2, HEIGHT // 2, delay=200)

        # A click unlocks audio. It must miss the splash, or it could start the game unseen.
        assert wait_until(page, splash_showing, 45, click_corner), "the game never loaded"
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
        browser.close()
