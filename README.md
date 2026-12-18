# Asteroids Game
A Python implementation of the classic Asteroids game, built with pygame.

[Play it in your browser](https://deuvarney.github.io/Asteroids_Python)

## Features
* A ship that rotates, thrusts and drifts, in [six designs](docs/ships.png)
* Levels with more and faster asteroids as you go
* From level 4, asteroids that break into smaller, quicker pieces
* A brief moment of safety after you're hit
* A recharging shield from level 2
* A high score table, saved on your computer or in your browser
* Music and sound effects

Planned work is tracked in the [issues](https://github.com/deuvarney/Asteroids_Python/issues).

## Controls
| Action | Input |
|---|---|
| Choose a ship (title screen) | Left / Right arrow |
| Start game | Enter, or click the splash screen |
| Rotate | Left / Right arrow |
| Thrust | Up arrow |
| Fire | Space |
| Shield (from level 2) | Hold Down arrow |
| Pause / resume | P or Esc (also pauses when you leave the window) |
| Quit to the title screen | Q while paused (the score is not saved) |
| Sound on / off | M |
| Enter initials for a high score | Letters or numbers, then Enter |
| Leave the game over screen | Click or Enter |

## How to play
Destroy every asteroid to clear a level. From level 4 large ones break into two medium ones, and from level 6 those break into two small ones.

| Destroying | Points |
|---|---|
| Large asteroid | 10 |
| Medium asteroid | 20 |
| Small asteroid | 40 |
| Clearing a level | 100 x level number |

## Running locally
You need [uv](https://docs.astral.sh/uv/getting-started/installation/). It installs the right Python version and the dependencies into a local `.venv`.

```sh
git clone https://github.com/deuvarney/Asteroids_Python.git
cd Asteroids_Python
uv run python src/main.py
```

## Developer mode
To try a level without playing up to it:

```sh
uv run python src/main.py --level 4
```

On the web, add `?level=4` to the page address. On the title screen Up and Down change the starting level. During play, N and B go to the next or previous level and I makes the ship invincible. Scores are not saved in this mode.

## Tests
```sh
uv run ruff check . && uv run ruff format --check .
uv run pytest                        # unit and end-to-end tests
uv run --group web pytest -m web     # builds the web version and plays it in a headless browser
```

Before the first web test, install the browser with `uv run --group web playwright install chromium`.

## Web build and deployment
To build the browser version:

```sh
uv run python -m pygbag --title Asteroids --template web/index.tmpl --icon web/favicon.png --build src/main.py
```

The output is in `src/build/web`. To publish it to GitHub Pages, run the `pygbag_build` workflow from the Actions tab.

## Credits
* Ship designs other than `classic` are original to this project, drawn by [tools/generate_ships.py](tools/generate_ships.py)
* Font: Audiowide, under the [SIL Open Font License](src/assets/fonts/Audiowide-OFL.txt)
* Other art by Kim Lathrop, free to reuse in non-commercial projects with credit
* Sounds from sounddogs.com, not to be redistributed (replacement is planned in [#6](https://github.com/deuvarney/Asteroids_Python/issues/6))
