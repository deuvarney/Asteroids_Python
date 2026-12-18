"""
Draw the ship sprite: two 90x90 frames side by side (idle, thrusting), facing right.

    uv run python tools/generate_ship.py

The art is original to this project.
"""

from pathlib import Path

import pygame

SIZE = 90
# Drawn large and scaled down, for smooth edges.
SCALE = 8
ROOT = Path(__file__).resolve().parent.parent
OUTPUT = ROOT / "src" / "assets" / "images" / "ship.png"
FAVICON = ROOT / "web" / "favicon.png"

OUTLINE = (12, 16, 28)
HULL_DARK = (58, 68, 92)
HULL = (104, 118, 148)
HULL_LIGHT = (188, 202, 228)
ACCENT = (0, 224, 255)
CANOPY = (24, 120, 190)
CANOPY_SHINE = (196, 244, 255)


def points(coordinates):
    return [(x * SCALE, y * SCALE) for x, y in coordinates]


def mirrored(top):
    """Complete an outline from its top half, which runs from nose to tail."""
    return top + [(x, SIZE - y) for x, y in reversed(top)]


def polygon(surface, color, coordinates, outline=None):
    pygame.draw.polygon(surface, color, points(coordinates))
    if outline:
        pygame.draw.polygon(surface, outline, points(coordinates), width=int(1.3 * SCALE))


def line(surface, color, start, end, width):
    pygame.draw.line(surface, color, *points([start, end]), width=int(width * SCALE))


def ellipse(surface, color, x, y, width, height):
    pygame.draw.ellipse(surface, color, (x * SCALE, y * SCALE, width * SCALE, height * SCALE))


def draw_flames(surface):
    # Layered from a wide faint glow to a narrow white core.
    layers = (((0, 110, 255, 110), 20, 7), ((0, 214, 255, 220), 17, 5), ((235, 255, 255), 10, 2.8))
    for y in (37.5, 52.5):
        for color, length, half_width in layers:
            flame = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            polygon(flame, color, [(21, y - half_width), (21 - length, y), (21, y + half_width)])
            surface.blit(flame, (0, 0))


def draw_ship(surface):
    # Swept wings
    for side in (1, -1):

        def at(x, y, side=side):
            return (x, 45 + side * (y - 45))

        wing = [at(56, 40), at(30, 16), at(19, 15), at(24, 33), at(28, 40)]
        polygon(surface, HULL_DARK, wing, OUTLINE)
        line(surface, ACCENT, at(50, 35.5), at(30, 18), 1.6)
        # Wingtip cannon
        line(surface, HULL_LIGHT, at(20, 16), at(38, 16), 2.2)
        # Engine nozzle
        polygon(surface, OUTLINE, [at(20, 33.5), at(31, 34), at(31, 41), at(20, 41.5)])
        line(surface, ACCENT, at(21.5, 35), at(21.5, 40), 1.8)

    # Fuselage, with a lighter spine
    body = mirrored([(84, 45), (64, 39), (46, 34), (27, 36), (23, 41)])
    polygon(surface, HULL, body, OUTLINE)
    polygon(surface, HULL_LIGHT, mirrored([(78, 45), (60, 42.5), (40, 41), (30, 43)]))
    for y in (38, 52):
        line(surface, ACCENT, (33, y), (46, y), 1.2)

    # Canopy
    ellipse(surface, OUTLINE, 47, 40, 22, 10)
    ellipse(surface, CANOPY, 48, 41, 20, 8)
    ellipse(surface, CANOPY_SHINE, 56, 42, 9, 2.5)


def frame(thrusting):
    surface = pygame.Surface((SIZE * SCALE, SIZE * SCALE), pygame.SRCALPHA)
    if thrusting:
        draw_flames(surface)
    draw_ship(surface)
    return pygame.transform.smoothscale(surface, (SIZE, SIZE))


def main():
    sheet = pygame.Surface((SIZE * 2, SIZE), pygame.SRCALPHA)
    sheet.blit(frame(thrusting=False), (0, 0))
    sheet.blit(frame(thrusting=True), (SIZE, 0))
    pygame.image.save(sheet, OUTPUT)
    # The browser tab icon: the idle ship, pointing up.
    icon = pygame.transform.rotate(frame(thrusting=False), 90)
    pygame.image.save(pygame.transform.smoothscale(icon, (64, 64)), FAVICON)


if __name__ == "__main__":
    main()
