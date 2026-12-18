"""
Draw the ship sprites: two 90x90 frames side by side (idle, thrusting), facing right.

    uv run python tools/generate_ships.py

Also writes the browser tab icon and a preview of every ship, docs/ships.png.
These designs are original to this project. classic.png is not generated here.
"""

from pathlib import Path

import pygame

SIZE = 90
# Drawn large and scaled down, for smooth edges.
SCALE = 8
ROOT = Path(__file__).resolve().parent.parent
SHIPS = ROOT / "src" / "assets" / "images" / "ships"
FAVICON = ROOT / "web" / "favicon.png"
PREVIEW = ROOT / "docs" / "ships.png"
FONT = ROOT / "src" / "assets" / "fonts" / "Audiowide-Regular.ttf"

OUTLINE = (12, 16, 28)
HULL_DARK = (58, 68, 92)
HULL = (104, 118, 148)
HULL_LIGHT = (188, 202, 228)
CANOPY = (24, 120, 190)
CANOPY_SHINE = (196, 244, 255)

CYAN = (0, 224, 255)
LIME = (130, 240, 90)
RED = (255, 76, 96)
AMBER = (255, 176, 40)
VIOLET = (190, 120, 255)


def points(coordinates):
    return [(x * SCALE, y * SCALE) for x, y in coordinates]


def mirrored(top):
    """Complete an outline from its top half, which runs from nose to tail."""
    return top + [(x, SIZE - y) for x, y in reversed(top)]


def both_sides():
    """For parts drawn on each side: returns functions that place a top-half point."""
    return (lambda x, y: (x, y)), (lambda x, y: (x, SIZE - y))


def polygon(surface, color, coordinates, outline=OUTLINE):
    pygame.draw.polygon(surface, color, points(coordinates))
    if outline:
        pygame.draw.polygon(surface, outline, points(coordinates), width=int(1.3 * SCALE))


def line(surface, color, start, end, width):
    pygame.draw.line(surface, color, *points([start, end]), width=int(width * SCALE))


def ellipse(surface, color, x, y, width, height):
    pygame.draw.ellipse(surface, color, (x * SCALE, y * SCALE, width * SCALE, height * SCALE))


def canopy(surface, x, width, height=10, color=CANOPY):
    ellipse(surface, OUTLINE, x, 45 - height / 2, width, height)
    ellipse(surface, color, x + 1, 46 - height / 2, width - 2, height - 2)
    ellipse(surface, CANOPY_SHINE, x + width * 0.4, 47 - height / 2, width * 0.4, height * 0.25)


def nozzle(surface, x, y, accent):
    polygon(surface, OUTLINE, [(x, y - 4), (x + 10, y - 3.5), (x + 10, y + 3.5), (x, y + 4)])
    line(surface, accent, (x + 1.5, y - 2.5), (x + 1.5, y + 2.5), 1.8)


def flames(surface, nozzles, color):
    """Draw a plume behind each (x, y): a wide faint glow down to a white core."""
    layers = (((*color, 100), 20, 7), ((*color, 220), 16, 5), ((245, 255, 255), 9, 2.6))
    for x, y in nozzles:
        for layer_color, length, half_width in layers:
            flame = pygame.Surface(surface.get_size(), pygame.SRCALPHA)
            shape = [(x, y - half_width), (max(x - length, 1), y), (x, y + half_width)]
            polygon(flame, layer_color, shape, outline=None)
            surface.blit(flame, (0, 0))


def draw_scout(surface):
    """Small and simple: the starting ship."""
    for at in both_sides():
        polygon(surface, HULL_DARK, [at(48, 40), at(30, 26), at(24, 27), at(29, 41)])
        line(surface, LIME, at(43, 37), at(30, 28), 1.6)
    polygon(surface, HULL, mirrored([(72, 45), (54, 37), (34, 37), (27, 41)]))
    polygon(surface, HULL_LIGHT, mirrored([(66, 45), (50, 41.5), (33, 42)]), outline=None)
    nozzle(surface, 22, 45, LIME)
    canopy(surface, 44, 17, color=(40, 150, 90))


def draw_arrow(surface):
    """Swept delta wings."""
    for at in both_sides():
        wing = [at(56, 40), at(30, 16), at(19, 15), at(24, 33), at(28, 40)]
        polygon(surface, HULL_DARK, wing)
        line(surface, CYAN, at(50, 35.5), at(30, 18), 1.6)
        line(surface, HULL_LIGHT, at(20, 16), at(38, 16), 2.2)
    for y in (37.5, 52.5):
        nozzle(surface, 20, y, CYAN)
    polygon(surface, HULL, mirrored([(84, 45), (64, 39), (46, 34), (27, 36), (23, 41)]))
    polygon(surface, HULL_LIGHT, mirrored([(78, 45), (60, 42.5), (40, 41), (30, 43)]), outline=None)
    for y in (38, 52):
        line(surface, CYAN, (33, y), (46, y), 1.2)
    canopy(surface, 47, 22)


def draw_interceptor(surface):
    """Twin gun pods either side of a slim body."""
    for at in both_sides():
        polygon(surface, HULL_DARK, [at(52, 40), at(42, 24), at(32, 24), at(34, 42)])
        line(surface, HULL_LIGHT, at(52, 24), at(78, 24), 2.4)
        line(surface, RED, at(74, 24), at(79, 24), 2.4)
        pod = [at(58, 23), at(50, 18), at(26, 18), at(22, 23), at(26, 29), at(52, 29)]
        polygon(surface, HULL, pod)
        line(surface, RED, at(30, 21), at(48, 21), 1.8)
    for y in (23.5, 66.5):
        nozzle(surface, 17, y, RED)
    polygon(surface, HULL, mirrored([(78, 45), (58, 40), (30, 39), (22, 43)]))
    polygon(surface, HULL_LIGHT, mirrored([(70, 45), (52, 42.5), (32, 43)]), outline=None)
    canopy(surface, 45, 20, 9, color=(170, 40, 70))


def draw_vanguard(surface):
    """A heavy, broad gunship."""
    for at in both_sides():
        wing = [at(58, 33), at(50, 13), at(30, 11), at(18, 20), at(24, 34)]
        polygon(surface, HULL_DARK, wing)
        polygon(surface, AMBER, [at(46, 16), at(34, 15), at(28, 21), at(44, 23)], outline=None)
        line(surface, HULL_LIGHT, at(48, 14), at(68, 14), 2.6)
        line(surface, HULL_LIGHT, at(54, 24), at(66, 24), 2.6)
    for y in (33, 45, 57):
        nozzle(surface, 17, y, AMBER)
    hull = mirrored([(80, 41), (66, 31), (36, 28), (24, 34), (24, 42)])
    polygon(surface, HULL, hull)
    polygon(surface, HULL_LIGHT, mirrored([(72, 43), (60, 37), (36, 36), (30, 42)]), outline=None)
    for at in both_sides():
        line(surface, AMBER, at(40, 32), at(62, 34), 2)
    canopy(surface, 48, 24, 13)


def draw_crescent(surface):
    """Curved, forward-reaching wings."""
    for at in both_sides():
        wing = [at(66, 16), at(44, 14), at(27, 24), at(22, 38), at(34, 42), at(36, 30), at(48, 22)]
        polygon(surface, HULL, wing)
        line(surface, VIOLET, at(60, 17), at(42, 18), 1.8)
        line(surface, VIOLET, at(40, 19), at(29, 30), 1.8)
    nozzle(surface, 20, 45, VIOLET)
    polygon(surface, HULL_DARK, mirrored([(74, 45), (60, 37), (40, 36), (29, 41)]))
    polygon(surface, HULL_LIGHT, mirrored([(68, 45), (52, 41), (36, 42)]), outline=None)
    canopy(surface, 44, 22, 12, color=(110, 60, 190))


# name: (drawing function, where the flames start, flame color)
DESIGNS = {
    "scout": (draw_scout, [(22, 45)], LIME),
    "arrow": (draw_arrow, [(20, 37.5), (20, 52.5)], CYAN),
    "interceptor": (draw_interceptor, [(17, 23.5), (17, 66.5)], RED),
    "vanguard": (draw_vanguard, [(17, 33), (17, 45), (17, 57)], AMBER),
    "crescent": (draw_crescent, [(20, 45)], VIOLET),
}


def frame(name, thrusting):
    draw, nozzles, flame_color = DESIGNS[name]
    surface = pygame.Surface((SIZE * SCALE, SIZE * SCALE), pygame.SRCALPHA)
    if thrusting:
        flames(surface, nozzles, flame_color)
    draw(surface)
    return pygame.transform.smoothscale(surface, (SIZE, SIZE))


def sheet(name):
    result = pygame.Surface((SIZE * 2, SIZE), pygame.SRCALPHA)
    result.blit(frame(name, thrusting=False), (0, 0))
    result.blit(frame(name, thrusting=True), (SIZE, 0))
    return result


def preview():
    """Every ship, idle and thrusting, enlarged, with its name."""
    pygame.font.init()
    font = pygame.font.Font(FONT, 22)
    names = ["classic", *DESIGNS]
    result = pygame.Surface((360 * len(names) // 2, 2 * 220))
    result.fill((10, 12, 30))
    for index, name in enumerate(names):
        x, y = (index % 3) * 360, (index // 3) * 220
        image = pygame.image.load(SHIPS / f"{name}.png")
        result.blit(pygame.transform.smoothscale(image, (360, 180)), (x, y))
        label = font.render(name, True, (232, 247, 255))
        result.blit(label, label.get_rect(center=(x + 180, y + 198)))
    return result


def main():
    for name in DESIGNS:
        pygame.image.save(sheet(name), SHIPS / f"{name}.png")
    # The browser tab icon: the idle ship, pointing up.
    icon = pygame.transform.rotate(frame("arrow", thrusting=False), 90)
    pygame.image.save(pygame.transform.smoothscale(icon, (64, 64)), FAVICON)
    pygame.image.save(preview(), PREVIEW)


if __name__ == "__main__":
    main()
