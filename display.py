"""What the badge can show and how its original firmware wants to be fed.

A frame is the set of lit pixels as (column, row), counted from the top left of the badge lying flat.
"""
import random
from functools import lru_cache
from pathlib import Path

from PIL import Image

WIDTH, HEIGHT = 44, 11
# Limits of the original firmware: it steps 48 columns per animation frame although the display has 44,
# plays 10 frames of a message before it goes on to the next one, and stores 8 messages.
FRAME_PITCH = 48
FRAMES_PER_MESSAGE = 10
MAX_MESSAGES = 8
MAX_FRAMES = FRAMES_PER_MESSAGE * MAX_MESSAGES
# Frames per second the original firmware plays at its speeds 1 to 8, as measured by the upload tool's authors.
SPEED_FPS = (1.2, 1.3, 2.0, 2.4, 2.8, 4.5, 7.5, 15.0)


@lru_cache
def _dither():
    """A fixed share for every pixel, flat or upright. Fixed, so that a pixel that went out in a fade
        does not come back.
    """
    rng = random.Random(WIDTH * HEIGHT)
    side = max(WIDTH, HEIGHT)
    return {(x, y): rng.random() for x in range(side) for y in range(side)}


def faded(frame, brightness):
    """The LEDs know no grey, so a fade is a dissolve: the share of the frame that is left at a brightness
        from 0 (none) to 1 (all). Pixels beyond the display are dropped.
    """
    dither = _dither()
    return {pixel for pixel in frame if pixel in dither and dither[pixel] < brightness}


def upright(frame, top):
    """Turns a frame drawn for a badge worn upright, HEIGHT columns wide and WIDTH rows high, into one for the
        badge lying flat. top names the end of the flat display that points up when it is worn: left or right.
    """
    if top == "left":
        return {(y, HEIGHT - 1 - x) for x, y in frame}
    if top == "right":
        return {(WIDTH - 1 - y, x) for x, y in frame}
    raise ValueError("top has to be left or right, not %r" % (top,))


def write_strips(frames, directory):
    """Writes one image per message, with its frames side by side, and returns the files in playing order."""
    messages = [frames[i:i + FRAMES_PER_MESSAGE] for i in range(0, len(frames), FRAMES_PER_MESSAGE)]
    if len(messages) > MAX_MESSAGES:
        raise ValueError("%d frames do not fit into %d messages" % (len(frames), MAX_MESSAGES))
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    paths = []
    for number, message in enumerate(messages, 1):
        strip = Image.new("1", (len(message) * FRAME_PITCH, HEIGHT), 0)
        for i, lit in enumerate(message):
            for x, y in lit:
                if 0 <= x < WIDTH and 0 <= y < HEIGHT:
                    strip.putpixel((i * FRAME_PITCH + x, y), 1)
        paths.append(directory / ("part-%d.png" % number))
        strip.save(paths[-1])
    return paths
