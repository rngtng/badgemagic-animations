# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Lists the animations, plays one in the terminal, or renders them for the upload tool or the web app."""
import argparse
import itertools
import json
import sys
import time

import automaton
import cat
import champagne
import chomper
import countdown
import dog
import fire
import fireworks
import handshake
import helix
import hexcount
import life
import loading
import pig
import rain
import rocket
import sand
import scope
import stack
import terminal
import toast
from display import (FRAME_PITCH, FRAMES_PER_MESSAGE, HEIGHT, MAX_MESSAGES, SPEED_FPS, WIDTH, upright,
                     write_strips)

ANIMATIONS = {
    module.__name__: module
    for module in (automaton, cat, champagne, chomper, countdown, dog, fire, fireworks, handshake, helix, hexcount,
                   life, loading, pig, rain, rocket, sand, scope, stack, terminal, toast)
}

# A terminal cell is about twice as high as wide, so it shows two pixels, one above the other. That way the
# upright animations fit a terminal of 24 lines. The index says whether the upper and the lower one are lit.
CELLS = ((" ", "▄"), ("▀", "█"))
EDGE = "│"
CLEAR, HOME = "\x1b[2J", "\x1b[H"


def flat_frames(name, top):
    animation = ANIMATIONS[name]
    frames = animation.frames()
    return [upright(frame, top) for frame in frames] if animation.PORTRAIT else frames


def listing():
    """One line per animation: its name, how the badge is worn for it and its number of frames."""
    return "\n".join(
        "%-10s %-8s %2d frames" % (name, "upright" if animation.PORTRAIT else "flat", len(animation.frames()))
        for name, animation in sorted(ANIMATIONS.items())
    )


def as_text(frame, portrait):
    """The frame as lines of text, the way the badge is worn, between the left and right edge of the display."""
    columns, rows = (HEIGHT, WIDTH) if portrait else (WIDTH, HEIGHT)
    return "\n".join(
        EDGE + "".join(CELLS[(x, y) in frame][y + 1 < rows and (x, y + 1) in frame] for x in range(columns)) + EDGE
        for y in range(0, rows, 2)
    )


def play(name, speed, loops=None, out=sys.stdout, sleep=time.sleep):
    """Plays the animation in the terminal at the pace of the badge, loops times or until it is interrupted."""
    animation = ANIMATIONS[name]
    frames = animation.frames()
    out.write(CLEAR)
    for _ in itertools.count() if loops is None else range(loops):
        for frame in frames:
            out.write(HOME + as_text(frame, animation.PORTRAIT) + "\n")
            out.flush()
            sleep(1 / SPEED_FPS[speed - 1])


def frame_hex(frame):
    """The frame row by row, each row as the hex number of its pixels with the leftmost one first."""
    digits = -(-WIDTH // 4)
    return "".join(
        "%0*x" % (digits, sum(1 << (4 * digits - 1 - x) for x in range(WIDTH) if (x, y) in frame))
        for y in range(HEIGHT)
    )


def web_data():
    """All the web app needs to know: the animations as the badge lying flat stores them, and its limits."""
    return {
        "display": {
            "width": WIDTH,
            "height": HEIGHT,
            "framePitch": FRAME_PITCH,
            "framesPerMessage": FRAMES_PER_MESSAGE,
            "maxMessages": MAX_MESSAGES,
            "speedFps": SPEED_FPS,
        },
        "animations": [
            {
                "name": name,
                "description": " ".join(animation.__doc__.split()),
                "upright": animation.PORTRAIT,
                "frames": [frame_hex(frame) for frame in flat_frames(name, "left")],
            }
            for name, animation in sorted(ANIMATIONS.items())
        ],
    }


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("list", help="list the animations")
    player = commands.add_parser("play", help="play an animation in the terminal")
    player.add_argument("animation", choices=sorted(ANIMATIONS))
    player.add_argument("--speed", type=int, choices=range(1, len(SPEED_FPS) + 1), default=7)
    player.add_argument("--loops", type=int, help="stop after that many runs instead of playing on")
    strips = commands.add_parser("strips", help="render an animation into the images sent to the badge")
    strips.add_argument("animation", choices=sorted(ANIMATIONS))
    strips.add_argument("directory")
    strips.add_argument("--top", choices=("left", "right"), default="left",
                        help="end of the display that points up, for animations made for a badge worn upright")
    web = commands.add_parser("web", help="write the animations as the data file of the web app")
    web.add_argument("file")
    options = parser.parse_args(args)
    if options.command == "web":
        with open(options.file, "w") as file:
            json.dump(web_data(), file, separators=(",", ":"))
    elif options.command == "list":
        print(listing())
    elif options.command == "play":
        try:
            play(options.animation, options.speed, options.loops)
        except KeyboardInterrupt:
            pass
    else:
        return write_strips(flat_frames(options.animation, options.top), options.directory)


if __name__ == "__main__":
    main()
