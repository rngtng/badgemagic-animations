# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Renders an animation into the images that are sent to the badge."""
import argparse

import automaton
import chomper
import fire
import handshake
import helix
import hexcount
import life
import loading
import rain
import rocket
import sand
import scope
import stack
import terminal
from display import upright, write_strips

ANIMATIONS = {
    module.__name__: module
    for module in (automaton, chomper, fire, handshake, helix, hexcount, life, loading, rain, rocket, sand,
                   scope, stack, terminal)
}


def flat_frames(name, top):
    animation = ANIMATIONS[name]
    frames = animation.frames()
    return [upright(frame, top) for frame in frames] if animation.PORTRAIT else frames


def main(args=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("animation", choices=sorted(ANIMATIONS))
    parser.add_argument("directory")
    parser.add_argument("--top", choices=("left", "right"), default="left",
                        help="end of the display that points up, for animations made for a badge worn upright")
    options = parser.parse_args(args)
    return write_strips(flat_frames(options.animation, options.top), options.directory)


if __name__ == "__main__":
    main()
