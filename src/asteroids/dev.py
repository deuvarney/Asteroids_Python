"""
Developer mode, for trying levels without playing up to them.

Desktop:  uv run python src/main.py --level 4    (or --dev to start at level 1)
Web:      add ?level=4 (or ?dev) to the page address

Scores are not saved in developer mode.
"""

import argparse
import sys
from dataclasses import dataclass
from urllib.parse import parse_qs

MAX_START_LEVEL = 99


def clamp_level(number: int) -> int:
    return max(1, min(MAX_START_LEVEL, number))


@dataclass
class DevOptions:
    enabled: bool = False
    start_level: int = 1


def from_args(args: list[str]) -> DevOptions:
    parser = argparse.ArgumentParser(description="An Asteroids-style arcade game.")
    parser.add_argument("--dev", action="store_true", help="developer mode")
    parser.add_argument("--level", type=int, help="start at this level (implies --dev)")
    options = parser.parse_args(args)
    if options.level is None:
        return DevOptions(enabled=options.dev)
    return DevOptions(enabled=True, start_level=clamp_level(options.level))


def from_query(query: str) -> DevOptions:
    """Read options from the page address. Anything unrecognised is ignored."""
    values = parse_qs(query.removeprefix("?"), keep_blank_values=True)
    if "level" not in values:
        return DevOptions(enabled="dev" in values)
    try:
        number = int(values["level"][0])
    except ValueError:
        number = 1
    return DevOptions(enabled=True, start_level=clamp_level(number))


def load_options() -> DevOptions:
    if sys.platform == "emscripten":
        import platform

        return from_query(str(platform.window.location.search))
    return from_args(sys.argv[1:])
