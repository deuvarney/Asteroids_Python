from dataclasses import dataclass
from pathlib import Path
from typing import NamedTuple

import pygame

from asteroids.constants import (
    HEIGHT,
    MISSILE_LIFESPAN,
    MISSILE_VOLUME,
    SHIP_NAMES,
    SHIP_RADIUS,
    WIDTH,
)
from asteroids.image_info import ImageInfo
from asteroids.levels import SIZES, AsteroidSize

ASSET_DIR = Path(__file__).resolve().parent.parent / "assets"


class ShipImages(NamedTuple):
    idle: pygame.Surface
    thrust: pygame.Surface


@dataclass
class Assets:
    debris_image: pygame.Surface
    nebula_image: pygame.Surface
    ship_info: ImageInfo
    ship_skins: dict[str, ShipImages]
    font_path: str
    missile_info: ImageInfo
    missile_image: pygame.Surface
    asteroid_infos: dict[AsteroidSize, ImageInfo]
    asteroid_images: dict[AsteroidSize, pygame.Surface]
    explosion_info: ImageInfo
    explosion_image: pygame.Surface
    soundtrack_path: str
    missile_sound: pygame.mixer.Sound
    ship_thrust_sound: pygame.mixer.Sound
    explosion_sound: pygame.mixer.Sound

    def set_muted(self, muted: bool) -> None:
        """Silence the music and every sound, or restore their volumes."""
        volumes = (
            (self.missile_sound, MISSILE_VOLUME),
            (self.ship_thrust_sound, 1.0),
            (self.explosion_sound, 1.0),
        )
        for sound, volume in volumes:
            sound.set_volume(0 if muted else volume)
        pygame.mixer.music.set_volume(0 if muted else 1.0)


def _image(name: str) -> pygame.Surface:
    return pygame.image.load(ASSET_DIR / "images" / name).convert_alpha()


def _sound(name: str) -> pygame.mixer.Sound:
    return pygame.mixer.Sound(ASSET_DIR / "sound" / name)


def _ship(name: str, info: ImageInfo) -> ShipImages:
    sheet = _image(f"ships/{name}.png")
    width, height = info.get_size()
    return ShipImages(*(sheet.subsurface((x, 0, width, height)) for x in (0, width)))


def load_assets() -> Assets:
    """Load images and sounds. The display mode must already be set."""
    # art assets created by Kim Lathrop, may be freely re-used in non-commercial projects, please
    # credit Kim. That includes ships/classic.png. The other ships are original to this project,
    # drawn by tools/generate_ships.py.

    # debris images - debris1_brown.png, debris2_brown.png, debris3_brown.png, debris4_brown.png
    #                 debris1_blue.png, debris2_blue.png, debris3_blue.png, debris4_blue.png, debris_blend.png
    debris_image = _image("debris2_blue.png")
    debris_image = pygame.transform.scale(debris_image, (WIDTH, HEIGHT))

    # nebula images - nebula_brown.png, nebula_blue.f2013.png
    nebula_image = _image("nebula_blue.f2013.png")

    # ship images: idle and thrusting frames side by side
    ship_info = ImageInfo([45, 45], [90, 90], SHIP_RADIUS)
    ship_skins = {name: _ship(name, ship_info) for name in SHIP_NAMES}

    # missile image - shot1.png, shot2.png, shot3.png
    missile_info = ImageInfo([5, 5], [10, 10], 3, MISSILE_LIFESPAN)
    missile_image = _image("shot2.png")

    # asteroid images - asteroid_blue.png, asteroid_brown.png, asteroid_blend.png
    asteroid_image = _image("asteroid_blue.png")
    asteroid_images = {
        size: pygame.transform.smoothscale(asteroid_image, (size.pixels, size.pixels))
        for size in SIZES
    }
    asteroid_infos = {
        size: ImageInfo([size.pixels // 2] * 2, [size.pixels] * 2, size.radius) for size in SIZES
    }

    # animated explosion - explosion_orange.png, explosion_blue.png, explosion_blue2.png, explosion_alpha.png
    explosion_info = ImageInfo([64, 64], [128, 128], 17, 24, True)
    explosion_image = _image("explosion_alpha.png")

    # sound assets purchased from sounddogs.com, please do not redistribute

    soundtrack_path = str(ASSET_DIR / "sound" / "soundtrack.ogg")

    missile_sound = _sound("missile_sound.ogg")
    missile_sound.set_volume(MISSILE_VOLUME)
    ship_thrust_sound = _sound("thrust.ogg")
    explosion_sound = _sound("explosion.ogg")

    return Assets(
        debris_image=debris_image,
        nebula_image=nebula_image,
        ship_info=ship_info,
        ship_skins=ship_skins,
        font_path=str(ASSET_DIR / "fonts" / "Audiowide-Regular.ttf"),
        missile_info=missile_info,
        missile_image=missile_image,
        asteroid_infos=asteroid_infos,
        asteroid_images=asteroid_images,
        explosion_info=explosion_info,
        explosion_image=explosion_image,
        soundtrack_path=soundtrack_path,
        missile_sound=missile_sound,
        ship_thrust_sound=ship_thrust_sound,
        explosion_sound=explosion_sound,
    )
