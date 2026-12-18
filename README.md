# Asteroids Game
A Python implementation of the classic Asteroids game, built with pygame.

[Play it in your browser](https://deuvarney.github.io/Asteroids_Python)

## Features
* A ship that rotates, thrusts and drifts
* Missiles
* Randomly spawned asteroids that move and spin at varying speeds
* Collision detection, lives and score
* Music and sound effects

Planned work is tracked in the [issues](https://github.com/deuvarney/Asteroids_Python/issues).

## Controls
| Action | Input |
|---|---|
| Start game | Click the splash screen |
| Rotate | Left / Right arrow |
| Thrust | Up arrow |
| Fire | Space |

## Running locally
You need Python 3.9 to 3.13 (the pinned pygame version has no prebuilt packages for newer releases).

```sh
git clone https://github.com/deuvarney/Asteroids_Python.git
cd Asteroids_Python
python -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt
python main.py
```

## Web build and deployment
To build the browser version:

```sh
python -m pygbag --build main.py
```

The output is in `build/web`. To publish it to GitHub Pages, run the `pygbag_build` workflow from the Actions tab.

## Credits
* Art by Kim Lathrop, free to reuse in non-commercial projects with credit
* Sounds from sounddogs.com, not to be redistributed (replacement is planned in [#6](https://github.com/deuvarney/Asteroids_Python/issues/6))
