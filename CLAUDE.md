# CLAUDE.md

An Asteroids-style arcade game in Python with pygame, also built for the browser with pygbag.

## Commands

Run everything from the repository root: asset paths are relative to the working directory.

```sh
uv sync                                      # create .venv from uv.lock
uv run python main.py                        # desktop game
uv run python -m pygbag --build main.py      # web build, output in build/web
uv run pytest                                # unit and end-to-end tests, headless
uv run --group web pytest -m web             # web smoke test, needs network
```

Run `uv run ruff check .` and `uv run ruff format .` before committing. Run the web test after changing the main loop or using a new pygame feature.

## Layout

| File | Contents |
|---|---|
| `main.py` | `AsteroidsGame`: input, update, draw, spawning, collisions, async main loop |
| `sprite.py` | `Sprite` base class: movement, wrapping, rotation, animation, collision |
| `ship.py` | `Ship(Sprite)`: thrust, turning, shooting |
| `assets.py` | Loads images and sounds, with an `ImageInfo` for each sprite |
| `image_info.py` | Center, size, radius, lifespan, animated flag |
| `constants.py` | Tuning values and type aliases |
| `utils.py` | Vector, distance and rotation helpers |

## Things to know

- `assets.py` calls `convert_alpha()` at import time, so it must be imported after `pygame.display.set_mode()`.
- The main loop must stay `async` and `await asyncio.sleep(0)` every frame, or the web build freezes.
- Parts of pygame are missing in the browser, such as `pygame.time.set_timer`.
- Sprites move while being drawn (`process_sprite_group`), so tests call both `update()` and `draw()`.
- `Sprite.pos` is the top-left corner. Use `pos_center` for geometry.
- Angles are in degrees: 0 points right, positive is counter-clockwise. `Ship.increment_angle_vel` turns clockwise and `decrement_angle_vel` turns counter-clockwise.
- Movement, friction and lifespans are counted per frame at 60 FPS.
- The dependency is `pygame-ce`, imported as `pygame`.
- Develop on Python 3.13 (`.python-version`). The browser runs 3.12, so don't use newer syntax.
- `pygbag.ini` lists what to leave out of the web build.

## Conventions

- Put tuning values in `constants.py`.
- Keep game rules separate from rendering where practical, which would ease a later port (issue #7).

## Workflow

- The default branch is `dev1`.
- Work is tracked in GitHub issues, labelled by type (`bug`, `enhancement`) and `area: *`.
- Deployment to GitHub Pages is the manually triggered `.github/workflows/pygbag.yml`, which publishes to `gh-pages`.
- The repository is public. Only add assets whose license allows redistribution (issue #6).
