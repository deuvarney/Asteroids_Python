# Roadmap

The aim: each run gets harder and hands you new tools as it goes, so there is a reason to reach the next level.

## How levels work

- A level is a fixed set of asteroids. It ends when all of them and their pieces are destroyed.
- A "LEVEL N" banner shows for about two seconds, then the next set appears away from the ship.
- The run is endless. It ends when the lives run out, and the high score table records how you did.
- This replaces the current spawner, which keeps at most three asteroids on screen forever.

## Difficulty

All numbers are starting values, to be tuned by playing (#36).

| Level | Large asteroids | Speed | New at this level |
|---|---|---|---|
| 1 | 3 | 1.0x | Asteroids split |
| 2 | 4 | 1.1x | Shield |
| 3 | 4 | 1.2x | Spread shot power-up |
| 4 | 5 | 1.3x | Rapid fire and extra life power-ups |
| 5 | 5 | 1.4x | Enemy saucer |
| 6 and up | one more every 2 levels, at most 8 | 0.1x more each level, at most 2.0x | Saucers appear more often |

Each level introduces one thing, so the player has time to learn it.

## Ship and weapon upgrades (#37)

Separate from pickups, the ship itself improves as you get further.

| Tier | From level | Ship | Gun |
|---|---|---|---|
| I | 1 | scout | single shot |
| II | 3 | interceptor | twin shot |
| III | 5 | vanguard | three-way shot |

An upgrade is kept for the rest of the run. `arrow`, `crescent` and `classic` are spare designs. The Left/Right picker on the title screen is for trying designs; what it does once tiers exist is still open.

## Mechanics

**Splitting (#10).** A large asteroid breaks into two medium ones, and each of those into two small ones. That is seven hits per large asteroid, so level 1 takes 21. Smaller pieces move faster.

**Scoring.** Large 10, medium 20, small 40, plus 100 times the level number for clearing it. An extra life every 5,000 points (#35). Old scores counted one point per asteroid, so the saved table starts fresh when this changes.

**Shield (#13).** From level 2, hold the down arrow. About 3 seconds of charge, refilling over about 12. It costs nothing to own but can't be left on.

**Weapons (#12) and power-ups (#11).** Destroying a small asteroid sometimes drops a pickup, which drifts for 8 seconds. Weapon pickups last 10 seconds, then the ship returns to its tier's gun.

**Fairness (#34).** About 2 seconds of invulnerability after losing a life and at the start of a level.

**Missiles (#32, #30).** Shorter range and no wrapping, so positioning matters.

## Order of work

Each step leaves the game playable.

1. **Shot tuning:** #32, #30
2. **Levels:** #10, #23, #34. This is the biggest change in how the game feels.
3. **Shield:** #13
4. **Weapons, upgrades, then power-ups:** #12, #37, #11
5. **Enemies and tuning:** #26, #35, #36
6. **Look and feel:** #6, #14, #15, #27, #28
7. **Later:** #9 gamepad, #24 touch controls, #25 sound settings
8. **Experiment:** #7 moving beyond pygame

#31 (how hit detection is calculated) is worth doing during step 2, when the number of asteroids goes up.
