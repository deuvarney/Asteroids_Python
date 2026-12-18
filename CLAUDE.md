# CLAUDE.md

An Asteroids-style arcade game in Python with pygame, also built for the browser with pygbag.

## Commands

Run commands from the repository root.

```sh
uv sync                                      # create .venv from uv.lock
uv run python src/main.py                        # desktop game
uv run python -m pygbag --title Asteroids --template web/index.tmpl --icon web/favicon.png --build src/main.py      # web build, output in src/build/web
uv run pytest                                # unit and end-to-end tests, headless
uv run --group web pytest -m web             # web smoke test, needs network
```

Run `uv run ruff check .` and `uv run ruff format .` before committing. Run the web test after changing the main loop or using a new pygame feature.

## Layout

`src/` is what pygbag bundles for the web, so it holds only what the game needs.

| Path | Contents |
|---|---|
| `src/main.py` | Entry point for desktop and web |
| `src/asteroids/game.py` | `AsteroidsGame`: input, update, draw, spawning, collisions, async main loop |
| `src/asteroids/entities/` | `Sprite` base class and `Ship` |
| `src/asteroids/assets.py` | `load_assets()`, with an `ImageInfo` for each sprite |
| `src/asteroids/scores.py` | High score table: a file on desktop, `localStorage` on web |
| `src/asteroids/constants.py` | Tuning values and type aliases |
| `src/asteroids/utils.py` | Vector, distance and rotation helpers |
| `src/assets/` | Images and sounds |
| `tools/` | Scripts that generate art. To add a ship, add it to `generate_ships.py` and `SHIP_NAMES` |
| `web/` | Page template and favicon for the web build. The template is pygbag 0.9.3's default, restyled: compare again when upgrading pygbag |
| `tests/` | Unit and end-to-end tests; `tests/web/` is the browser test |

## Things to know

- `load_assets()` needs the display mode set first. `AsteroidsGame` does both.
- `src/main.py` must keep `import pygame`, which pygbag uses to decide what to load.
- The main loop must stay `async` and `await asyncio.sleep(0)` every frame, or the web build freezes.
- Parts of pygame are missing in the browser, such as `pygame.time.set_timer`.
- `AsteroidsGame.state` is a `State`: title, playing, paused or game over.
- Turning and thrust come from `held_keys` on each step, so a missed key event can't leave the ship turning.
- `update()` advances one fixed step and `draw()` only renders. `advance()` turns elapsed time into steps.
- `Sprite.pos` is the top-left corner. Use `pos_center` for geometry, and `wrapped_dist` since the screen wraps.
- Angles are in degrees: 0 points right, positive is counter-clockwise.
- Movement, friction and lifespans are counted per step, 60 steps a second.
- The dependency is `pygame-ce`, imported as `pygame`.
- Develop on Python 3.13 (`.python-version`). The browser runs 3.12, so don't use newer syntax.

## Conventions

- The game's name is `GAME_TITLE` in constants, and `--title` in the web build commands.
- Put tuning values in `src/asteroids/constants.py`.
- Keep game rules separate from rendering where practical, which would ease a later port (issue #7).

## Workflow

- The default branch is `dev1`.
- The level design and order of work are in `docs/ROADMAP.md`.
- Work is tracked in GitHub issues, labelled by type (`bug`, `enhancement`) and `area: *`.
- Deployment to GitHub Pages is the manually triggered `.github/workflows/pygbag.yml`, which publishes to `gh-pages`.
- The repository is public. Only add assets whose license allows redistribution (issue #6).
