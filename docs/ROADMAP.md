# Roadmap

The aim: each run gets harder and hands you new tools as it goes, so there is a reason to reach the next level.

## How levels work

Built:

- A level is a fixed set of asteroids. It ends when all of them and their pieces are destroyed.
- A "LEVEL N" banner shows for about two seconds, then the next set appears away from the ship.
- The run is endless. It ends when the lives run out, and the high score table records the score and level.
- Asteroids are destroyed outright at first. From level 4 large ones break into two medium ones, and from level 6 those break into two small ones. Smaller pieces move faster.
- About 2 seconds of safety after losing a life and when a level's asteroids appear.
- Missiles have a short range and don't wrap around the screen.
- A shield from level 2, held with the down arrow: 3 seconds of charge that refills over 12. An asteroid hitting it breaks and costs 1 second of charge.

## Difficulty

All numbers are starting values, to be tuned by playing (#36). The last column is what later work adds.

| Level | Large asteroids | Speed | Breaking apart | To be added |
|---|---|---|---|---|
| 1 | 4 | 1.0x | no | |
| 2 | 5 | 1.15x | no | |
| 3 | 6 | 1.3x | no | Spread shot power-up (#11, #12) |
| 4 | 4 | 1.45x | into medium | Attack ships (#26), rapid fire and extra life power-ups |
| 5 | 5 | 1.6x | into medium | Armored rocks (#38) |
| 6 | 4 | 1.75x | into medium, then small | |
| 7 and up | one more every 2 levels, at most 8 | 0.15x more each level, at most 2.0x | into medium, then small | More attack ships and armored rocks |

Each level introduces one thing, so the player has time to learn it.

## Ship and weapon upgrades (#37)

Separate from pickups, the ship itself improves as you get further.

| Tier | From level | Ship | Gun |
|---|---|---|---|
| I | 1 | scout | single shot |
| II | 3 | interceptor | twin shot |
| III | 5 | vanguard | three-way shot |

An upgrade is kept for the rest of the run. `arrow`, `crescent` and `classic` are spare designs. The Left/Right picker on the title screen is for trying designs; what it does once tiers exist is still open.

## Planned mechanics

**Scoring.** Large 10, medium 20, small 40, plus 100 times the level number for clearing it, and an extra life every 5,000 points (built).

**Weapons (#12) and power-ups (#11).** Destroying a small asteroid sometimes drops a pickup, which drifts for 8 seconds. Weapon pickups last 10 seconds, then the ship returns to its tier's gun. Rapid fire is one of them: while it lasts, holding Space keeps firing. Homing missiles and nukes follow later (#40).

**Dodge roll (#45).** A quick sideways burst to get out of an asteroid's path, with a cooldown.

**Attack ships (#26).** From level 4, ships that move across the screen and shoot at the player.

**Armored rocks (#38).** Some rocks take several shots, and look more cracked after each one.

**Level looks (#41).** Switch background, debris, asteroid, explosion and shot art between levels, using the variants already in `src/assets/images`.

## Order of work

Each step leaves the game playable. Shot tuning (#32, #30), levels (#10, #23, #34) and the shield (#13) are done.

1. **New tools:** #37 twin and triple shots, #45 dodge roll, #12 weapons, #11 power-ups, with a limit on firing (#43) and earning shield charge (#44)
2. **Playtest and tune** (#36) once those are in, as they are expected to offset much of the current difficulty
3. **New threats:** #26 attack ships, #38 armored rocks
4. **Rewards:** #35 extra lives (built)
5. **Look and feel:** #41, #6, #14, #15
6. **Later:** #39 tutorial, #9 gamepad, #25 sound settings, #47 settings page (touch controls #24 are built; typing initials by touch is not)
7. **Experiment:** #7 moving beyond pygame

#31 (how hit detection is calculated) is worth doing before the number of asteroids and shots grows further.
