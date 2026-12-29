# Changelog

All notable changes to the game. The format follows [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and versions are numbered 0.x while the game is still growing.

To publish a release: change `version` in `pyproject.toml`, add a section here, merge, then run `gh release create vX.Y.Z --target dev1 --notes-file <the section>`. The web version is deployed separately, from the Actions tab.

## [Unreleased]

### Added
- Shooting an asteroid refills a little shield charge, more for smaller asteroids, and briefly lights the shield meter.
- Game controller support (Xbox, PlayStation, Switch): either stick points the ship, triggers thrust and shield, Start pauses, and menus and high score initials work from the pad. Each control can be given one or two buttons in Settings, Controls, where you can also choose Aim or Classic sticks and the turn speed; the choices are remembered. The on-screen hints follow whichever of the keyboard and the controller was used last. Controllers also work in the browser version, where a pad appears once you press a button on it, including pads that report extra buttons (the Xbox Wireless controller has 18 in Chrome). `?padinfo` shows what the game sees of pads, for working out why one is not found. A controller button also starts the game from the loading screen.
- The game in Spanish, French, German and Portuguese, chosen from the browser or system language, or in Settings. The translations are unreviewed.
- The page and the game follow the system's reduced motion, more contrast and forced colors settings (there is no light theme).
- An extra life every 5,000 points, with a sound and a cue on screen.
- A settings screen (S, or the Settings button, from the title and pause screens) with sound on/off and separate music and effects volume. Settings, and muting with M, are remembered between sessions.
- The web version can be installed as an app and, after one visit, starts with no network connection.

## [0.2.0] - 2026-12-27

The first tagged release.

### Added
- Levels, each with more and faster asteroids, and asteroids that break into smaller pieces from level 4.
- A recharging shield from level 2.
- Six ship designs, chosen on the title screen.
- A high score table, saved on your computer or in your browser.
- Touch controls for phones and tablets: on-screen buttons that work with several fingers at once, and taps for the menus.
- Pause, quit to the title screen, and mute. The game also pauses when you leave the window.
- Developer mode (`--level N`, `?level=N`) for trying a level without playing up to it.
- Public domain (CC0) sounds and music.
- A description, icons and a link preview for the web page.
- The MIT license for the source code. The assets keep their own terms.

### Changed
- Hit areas and missile starting points match the art.
- The browser tab and the desktop window are titled "Asteroids" instead of "pygame window".
- The game runs in fixed steps of 1/60 of a second, whatever the screen's refresh rate.

### Known gaps
- High score initials can't be typed on a touch screen (a tap saves blank initials).
- No mute button on the touch screen.
