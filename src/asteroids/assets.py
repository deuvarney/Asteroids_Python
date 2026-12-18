from dataclasses import dataclass
from pathlib import Path

import pygame

from asteroids.constants import HEIGHT, WIDTH
from asteroids.image_info import ImageInfo

ASSET_DIR = Path(__file__).resolve().parent.parent / "assets"


@dataclass
class Assets:
    debris_image: pygame.Surface
    nebula_image: pygame.Surface
    splash_info: ImageInfo
    splash_image: pygame.Surface
    ship_info: ImageInfo
    ship_image_inactive: pygame.Surface
    ship_image_active: pygame.Surface
    missile_info: ImageInfo
    missile_image: pygame.Surface
    asteroid_info: ImageInfo
    asteroid_image: pygame.Surface
    explosion_info: ImageInfo
    explosion_image: pygame.Surface
    soundtrack_path: str
    missile_sound: pygame.mixer.Sound
    ship_thrust_sound: pygame.mixer.Sound
    explosion_sound: pygame.mixer.Sound


def _image(name: str) -> pygame.Surface:
    return pygame.image.load(ASSET_DIR / "images" / name).convert_alpha()


def _sound(name: str) -> pygame.mixer.Sound:
    return pygame.mixer.Sound(ASSET_DIR / "sound" / name)


def load_assets() -> Assets:
    """Load images and sounds. The display mode must already be set."""
    # art assets created by Kim Lathrop, may be freely re-used in non-commercial projects, please credit Kim
    # (except ship.png, which is original to this project: tools/generate_ship.py)

    # debris images - debris1_brown.png, debris2_brown.png, debris3_brown.png, debris4_brown.png
    #                 debris1_blue.png, debris2_blue.png, debris3_blue.png, debris4_blue.png, debris_blend.png
    debris_image = _image("debris2_blue.png")
    debris_image = pygame.transform.scale(debris_image, (WIDTH, HEIGHT))

    # nebula images - nebula_brown.png, nebula_blue.f2013.png
    nebula_image = _image("nebula_blue.f2013.png")

    # splash image
    splash_info = ImageInfo([200, 150], [400, 300])
    splash_image = _image("splash.png")

    # ship image
    ship_info = ImageInfo([45, 45], [90, 90], 35)
    ship_image = _image("ship.png")
    ship_image_inactive = ship_image.subsurface((0, 0, *ship_info.get_size()))
    ship_image_active = ship_image.subsurface((ship_info.get_size()[0], 0, *ship_info.get_size()))

    # missile image - shot1.png, shot2.png, shot3.png
    missile_info = ImageInfo([5, 5], [10, 10], 3, 75)
    missile_image = _image("shot2.png")

    # asteroid images - asteroid_blue.png, asteroid_brown.png, asteroid_blend.png
    asteroid_info = ImageInfo([45, 45], [90, 90], 40)
    asteroid_image = _image("asteroid_blue.png")

    # animated explosion - explosion_orange.png, explosion_blue.png, explosion_blue2.png, explosion_alpha.png
    explosion_info = ImageInfo([64, 64], [128, 128], 17, 24, True)
    explosion_image = _image("explosion_alpha.png")

    # sound assets purchased from sounddogs.com, please do not redistribute

    soundtrack_path = str(ASSET_DIR / "sound" / "soundtrack.ogg")

    missile_sound = _sound("missile_sound.ogg")
    missile_sound.set_volume(0.5)
    ship_thrust_sound = _sound("thrust.ogg")
    explosion_sound = _sound("explosion.ogg")

    return Assets(
        debris_image=debris_image,
        nebula_image=nebula_image,
        splash_info=splash_info,
        splash_image=splash_image,
        ship_info=ship_info,
        ship_image_inactive=ship_image_inactive,
        ship_image_active=ship_image_active,
        missile_info=missile_info,
        missile_image=missile_image,
        asteroid_info=asteroid_info,
        asteroid_image=asteroid_image,
        explosion_info=explosion_info,
        explosion_image=explosion_image,
        soundtrack_path=soundtrack_path,
        missile_sound=missile_sound,
        ship_thrust_sound=ship_thrust_sound,
        explosion_sound=explosion_sound,
    )
