# AGENTS.md

Guidance for coding agents and contributors. `CLAUDE.md` imports this file, so edit only this one.

An Asteroids-style arcade game in Python with pygame, also built for the browser with pygbag.

## Commands

Run commands from the repository root. They need [uv](https://docs.astral.sh/uv/).

```sh
uv sync                                  # create .venv from uv.lock
uv run python src/main.py                # desktop game
uv run python src/main.py --level 4      # developer mode, starting at level 4
uv run ruff check . && uv run ruff format .
uv run pytest                            # unit and end-to-end tests, headless
uv run --group web pytest -m web         # web smoke test, needs network
uv run python tools/generate_ships.py    # redraw ships, favicon and docs/ships.png

# web build, output in src/build/web
uv run python -m pygbag --title Asteroids --template web/index.tmpl --icon web/favicon.png --build src/main.py
```

Before committing, run Ruff and the tests. Run the web test after changing the main loop, the page template, or using a pygame feature for the first time. Its first run needs `uv run --group web playwright install chromium`.

## Layout

`src/` is what pygbag bundles for the web, so it holds only what the game needs.

| Path | Contents |
|---|---|
| `src/main.py` | Entry point for desktop and web |
| `src/asteroids/game.py` | `AsteroidsGame`: states, input, update, levels, collisions, drawing, main loop |
| `src/asteroids/levels.py` | Level rules and asteroid sizes |
| `src/asteroids/dev.py` | Developer mode options |
| `src/asteroids/entities/` | `Sprite` base class, `Ship` and `Asteroid` |
| `src/asteroids/assets.py` | `load_assets()`: images, sounds and font path |
| `src/asteroids/scores.py` | High score table: a file on desktop, `localStorage` on web |
| `src/asteroids/constants.py` | Tuning values and type aliases |
| `src/asteroids/utils.py` | Vector, distance and rotation helpers |
| `src/assets/` | Images, sounds and fonts |
| `src/static/` | Copied next to the web page (a link to the font) |
| `tools/` | Scripts that generate art |
| `sounds_for_later/` | Sounds for features not built yet |
| `web/` | Page template and favicon for the web build |
| `tests/` | Unit and end-to-end tests; `tests/web/` is the browser test |
| `docs/ROADMAP.md` | Level design and order of work |

## Things to know

### Game loop
- `AsteroidsGame.state` is a `State`: title, playing, paused or game over.
- `update()` advances one fixed step (60 a second) and `draw()` only renders. `advance()` turns elapsed time into steps.
- Movement, friction, lifespans and timers are counted in steps.
- Turning and thrust come from `held_keys` on each step, so a missed key event can't leave the ship turning.
- A level starts with a banner; its asteroids spawn when the banner ends. It is cleared when `rock_group` empties.

### Developer mode
`--level N` or `--dev` on desktop, `?level=N` or `?dev` on the web (`dev.py`). On the title screen Up and Down pick the starting level. In play, N and B change level and I toggles invincibility. Scores are not saved.

### Shield
From `SHIELD_FROM_LEVEL`, holding Down raises it. A hit breaks the asteroid and costs charge instead of a life. Its numbers are in `constants.py`.

### Sprites
- `Sprite.pos` is the top-left corner. Use `pos_center` for geometry, and `wrapped_dist` since the screen wraps.
- The ship's hit circle is `SHIP_RADIUS`, the shield's is `SHIELD_RADIUS`. Missiles start at the front of the art, measured when the `Ship` is made.
- Sprites wrap at the edges unless created with `wraps=False`, as missiles are.
- Angles are in degrees: 0 points right, positive is counter-clockwise.

### Web build
- The main loop must stay `async` and `await asyncio.sleep(0)` every frame, or the page freezes.
- Parts of pygame are missing in the browser, such as `pygame.time.set_timer`.
- `src/main.py` must keep `import pygame`, which pygbag uses to decide what to load.
- The browser runs Python 3.12. Development uses 3.13 (`.python-version`), so don't use newer syntax.
- `web/index.tmpl` is pygbag 0.9.3's default template, restyled. Compare again when upgrading pygbag.

### Other
- The dependency is `pygame-ce`, imported as `pygame`.
- `load_assets()` needs the display mode set first. `AsteroidsGame` does both.
- Tests must not touch the player's high scores: use the `game` fixture, which stores them in a temporary folder.
- If scoring rules change, bump `STORAGE_KEY` in `scores.py`.

## Conventions

- Put tuning values in `constants.py`, and level and asteroid rules in `levels.py`.
- All text uses the bundled Audiowide font (`Assets.font_path`), not system fonts.
- To add a sound, put an OGG in `src/assets/sound`, list it in `SOUND_VOLUMES` and credit it in `CREDITS.md`. Only public domain (CC0) sounds are used so far.
- To add a ship, add it to `tools/generate_ships.py` and `SHIP_NAMES`.
- The game's name is `GAME_TITLE` in constants, and `--title` in the web build commands.
- Keep game rules separate from rendering where practical, which would ease a later port (issue #7).

## Workflow

- The default branch is `dev1`.
- Work is tracked in GitHub issues, labelled by type (`bug`, `enhancement`) and `area: *`.
- CI (`.github/workflows/test.yml`) runs Ruff and all tests on pull requests. Dependabot opens update PRs.
- Deployment to GitHub Pages is the manually triggered `.github/workflows/pygbag.yml`, which publishes to `gh-pages`.
- The repository is public. Only add assets whose license allows redistribution (issue #6).
