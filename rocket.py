"""A rocket launch for a badge worn upright: the rocket ignites on its pad, climbs faster and faster while
stars streak past it, and leaves through the top. Then the pad is empty until the next one stands there.
"""
import random

from display import HEIGHT as COLUMNS, WIDTH as ROWS

PORTRAIT = True
FRAMES = 50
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
IGNITION = 8
LIFTOFF = 20
# Frames the empty pad is shown for at the end, before the loop puts the next rocket on it.
PAD_FRAMES = 8
# Frames after which the rocket gains another row per frame.
RAMP = 4
# Faster than this, the rocket jumps instead of flying and the stars merge into lines.
MAX_SPEED = 5
MAX_FLAME = 7
# Rows of sky per star.
STAR_SPACING = 5


def speed(time):
    """Rows the rocket climbs in the frame that is the given number of frames after liftoff."""
    return min(MAX_SPEED, max(0, -(-time // RAMP)))


def climbed(time):
    return sum(speed(passed) for passed in range(1, time + 1))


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
    longest = min(MAX_FLAME, LEGS + 2 * speed(time))
    middle = rng.randint(max(1, longest - 2), longest)
    lengths = (rng.randint(1, middle), middle, rng.randint(1, middle))
    top = PAD_TOP - climbed(time) + len(ROCKET) - LEGS
    pixels = {(x, top + y) for x, length in zip(NOZZLE, lengths) for y in range(length)}
    if time <= 0:
        pixels |= {(x, GROUND - 1) for x in range(COLUMNS) if rng.random() < 0.5}
    return pixels


def ground_pixels(time):
    return {(x, GROUND + climbed(time)) for x in range(COLUMNS)}


def stars():
    """Column and height above the ground of every star the rocket passes. Each has a band of rows
        to itself and leaves the top one free, or two of them could look like one that already streaks.
    """
    rng = random.Random(SEED)
    sky = ROWS + climbed(FRAMES - PAD_FRAMES - LIFTOFF)
    return [(rng.randrange(COLUMNS), band + rng.randrange(STAR_SPACING - 1))
            for band in range(STAR_SPACING, sky, STAR_SPACING)]


def star_pixels(time):
    """Stars sink as fast as the rocket climbs, as if the viewer followed it half way.
        A star is drawn over all the rows it passed in this frame, so it streaks.
    """
    sunk = climbed(time)
    return {(x, GROUND - height + sunk - y) for x, height in stars() for y in range(max(1, speed(time)))}


def scene(time, craft=frozenset()):
    """What the display shows of ground, stars and the craft in front of them."""
    # Stars keep a pixel of distance, or they would fill the window and stick to the outline.
    halo = {(x + dx, y + dy) for x, y in craft for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    lit = craft | ground_pixels(time) | (star_pixels(time) - halo)
    return {(x, y) for x, y in lit if 0 <= x < COLUMNS and 0 <= y < ROWS}


def frame(number):
    if not 0 <= number < FRAMES:
        raise ValueError("frame %r is not one of the %d frames" % (number, FRAMES))
    if number >= FRAMES - PAD_FRAMES:
        return scene(0)
    time = number - LIFTOFF
    return scene(time, rocket_pixels(PAD_TOP - climbed(time)) | flame_pixels(number))


def frames():
    return [frame(number) for number in range(FRAMES)]
