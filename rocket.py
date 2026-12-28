"""A rocket launch for a badge worn upright: the rocket ignites on its pad and creeps up the display while
the stars streak past it faster and faster, so it stays in sight although it gains speed. In the end it
leaves through the top, the streaks thin out and the next rocket on its pad builds up out of the dark.
"""
import random
from functools import lru_cache

from display import HEIGHT as COLUMNS, WIDTH as ROWS

PORTRAIT = True
FRAMES = 80
SEED = 40
ROCKET = (
    ".....#.....",
    "....###....",
    "....###....",
    "...#####...",
    "...##.##...",
    "...##.##...",
    "...#####...",
    "...#####...",
    "...#####...",
    "..#######..",
    ".#########.",
    ".##.###.##.",
    ".#.......#.",
    ".#.......#.",
)
# The fins reach further down than the nozzle, so the flame has room while the rocket still stands.
LEGS = 2
NOZZLE = (4, 5, 6)
GROUND = ROWS - 1
PAD_TOP = GROUND - len(ROCKET)
IGNITION = 3
LIFTOFF = 9
# The LEDs know no grey, so a fade is a dissolve: frames in which the streaks lose more and more pixels at
# the end of the flight, and frames in which the first frame gains them after that.
FADE_OUT = 5
FADE_IN = 4
# Frames after liftoff in which the rocket only creeps up the display, a row every other frame.
CRUISE = 40
# Frames after which the rocket gains another row per frame on its way out of the display.
EXIT_RAMP = 4
# Frames after which the sky gains another row per frame.
SKY_RAMP = 10
# Faster than this, the stars merge into lines.
MAX_SKY_SPEED = 5
MAX_FLAME = 7
# Rows of sky per star.
STAR_SPACING = 5


def rise_speed(time):
    """Rows the rocket moves up the display in the frame that is the given number of frames after liftoff."""
    if time <= 0:
        return 0
    if time <= CRUISE:
        return time % 2
    return 1 + (time - CRUISE - 1) // EXIT_RAMP


def risen(time):
    return sum(rise_speed(passed) for passed in range(1, time + 1))


def sky_speed(time):
    """Rows the sky and the ground sink in that frame. Together with the rise it is the speed of the flight."""
    return min(MAX_SKY_SPEED, max(0, -(-time // SKY_RAMP)))


def sunk(time):
    return sum(sky_speed(passed) for passed in range(1, time + 1))


def rocket_pixels(top):
    return {(x, top + y) for y, row in enumerate(ROCKET) for x, cell in enumerate(row) if cell == "#"}


def flame_pixels(number):
    """The exhaust below the nozzle. It is drawn anew for every frame, which makes it flicker,
        and it gets longer with the speed of the rocket. On the pad it also licks along the ground.
    """
    if number < IGNITION:
        return set()
    time = number - LIFTOFF
    rng = random.Random(SEED + number)
    longest = min(MAX_FLAME, LEGS + 2 * sky_speed(time))
    middle = rng.randint(max(1, longest - 2), longest)
    lengths = (rng.randint(1, middle), middle, rng.randint(1, middle))
    top = PAD_TOP - risen(time) + len(ROCKET) - LEGS
    pixels = {(x, top + y) for x, length in zip(NOZZLE, lengths) for y in range(length)}
    if time <= 0:
        pixels |= {(x, GROUND - 1) for x in range(COLUMNS) if rng.random() < 0.5}
    return pixels


def ground_pixels(time):
    return {(x, GROUND + sunk(time)) for x in range(COLUMNS)}


def stars():
    """Column and height above the ground of every star the rocket passes. Each has a band of rows
        to itself and leaves the top one free, or two of them could look like one that already streaks.
    """
    rng = random.Random(SEED)
    sky = ROWS + sunk(FRAMES - FADE_IN - LIFTOFF)
    return [(rng.randrange(COLUMNS), band + rng.randrange(STAR_SPACING - 1))
            for band in range(STAR_SPACING, sky, STAR_SPACING)]


def star_pixels(time):
    """A star is drawn over all the rows it passed in this frame, so it streaks."""
    return {(x, GROUND - height + sunk(time) - y) for x, height in stars() for y in range(max(1, sky_speed(time)))}


def scene(time, craft=frozenset()):
    """What the display shows of ground, stars and the craft in front of them."""
    # Stars keep a pixel of distance, or they would fill the window and stick to the outline.
    halo = {(x + dx, y + dy) for x, y in craft for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    lit = craft | ground_pixels(time) | (star_pixels(time) - halo)
    return {(x, y) for x, y in lit if 0 <= x < COLUMNS and 0 <= y < ROWS}


@lru_cache
def dither():
    """A fixed share for every pixel. Fixed, so that a pixel that went out in a fade does not come back."""
    rng = random.Random(SEED - 1)
    return {(x, y): rng.random() for x in range(COLUMNS) for y in range(ROWS)}


def faded(pixels, brightness):
    """The share of the pixels that is left at a brightness from 0 (none) to 1 (all)."""
    return {pixel for pixel in pixels if dither()[pixel] < brightness}


def frame(number):
    if not 0 <= number < FRAMES:
        raise ValueError("frame %r is not one of the %d frames" % (number, FRAMES))
    landing = FRAMES - FADE_IN
    if number >= landing:
        return faded(frame(0), (number - landing + 1) / (FADE_IN + 1))
    time = number - LIFTOFF
    lit = scene(time, rocket_pixels(PAD_TOP - risen(time)) | flame_pixels(number))
    return faded(lit, min(1, (landing - number) / (FADE_OUT + 1)))


def frames():
    return [frame(number) for number in range(FRAMES)]
