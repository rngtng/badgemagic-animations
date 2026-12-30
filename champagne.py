"""A bottle of champagne for a badge worn upright: it is shaken, pops, sprays its foam and catches its cork again."""
import random

from display import HEIGHT as COLUMNS, WIDTH as ROWS

PORTRAIT = True
FRAMES = 80
SEED = 12
BOTTLE = (
    "....###....",
    "....###....",
    "...........",
    "....###....",
    "....###....",
    "....###....",
    "...#####...",
    "..#######..",
    ".#########.",
    ".#########.",
    ".#########.",
    ".#.......#.",
    ".#...#...#.",
    ".#..###..#.",
    ".#.#####.#.",
    ".#..###..#.",
    ".#...#...#.",
    ".#.......#.",
    ".#########.",
    ".#########.",
    ".#########.",
)
# Row of the bottle in which its neck has become as wide as it gets.
BELLY = 8
BOTTLE_TOP = ROWS - len(BOTTLE)
CORK = (
    "...#####...",
    "...#####...",
    "....###....",
)
CORK_TOP = BOTTLE_TOP - len(CORK) - 1
NOZZLE = (4, 5, 6)

# The bottle trembles first and is then shaken with all its might.
TREMBLE = 10
SHAKE = 18
POP = 30
# Rows the cork flies per frame, and the frame in which it is back on the bottle.
CORK_SPEED = 4
CORK_BACK = 75
FOUNTAIN_END = 62
# Drops per frame at the pop and at the end of the fountain.
DROPS = (8, 4)
GRAVITY = 0.28


def sway(number):
    """Columns the bottle is off its place."""
    if TREMBLE <= number < SHAKE:
        return (0, 1, 0, -1)[number % 4]
    if SHAKE <= number < POP:
        return (1, -1)[number % 2]
    return 0


def sprite(rows, left, top):
    return {(left + x, top + y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == "#"}


def cork_top(number):
    """The row of the cork, which is above the display for most of the fountain."""
    if number >= POP:
        return CORK_TOP - CORK_SPEED * min(number - POP + 1, max(0, CORK_BACK - number))
    return CORK_TOP


def foam_pixels(number):
    """The fountain. Every drop flies on its own way, and the pressure drops with time."""
    pixels = set()
    for born in range(POP, min(number, FOUNTAIN_END - 1) + 1):
        rng = random.Random(SEED * FRAMES + born)
        pressure = 1 - (born - POP) / (FOUNTAIN_END - POP)
        age = number - born
        for _ in range(round(DROPS[1] + (DROPS[0] - DROPS[1]) * pressure)):
            speed = (0.9 + 2.6 * pressure) * rng.uniform(0.8, 1.1)
            x = rng.choice(NOZZLE) + rng.uniform(-0.38, 0.38) * age
            y = BOTTLE_TOP - 1 - speed * age + GRAVITY * age ** 2 / 2
            pixels.add((round(x), round(y)))
    return pixels


def frame(number):
    if not 0 <= number < FRAMES:
        raise ValueError("frame %r is not one of the %d frames" % (number, FRAMES))
    left = sway(number)
    bottle = sprite(BOTTLE, left, BOTTLE_TOP)
    cork = sprite(CORK, left, cork_top(number))
    # Foam runs down beside the neck only. On the belly it would blur the outline and the label.
    halo = {(x + dx, y) for x, y in bottle for dx in (-1, 0, 1)}
    halo |= {(x, y) for x in range(COLUMNS) for y in range(BOTTLE_TOP + BELLY, ROWS)}
    lit = bottle | cork | (foam_pixels(number) - halo)
    return {(x, y) for x, y in lit if 0 <= x < COLUMNS and 0 <= y < ROWS}


def frames():
    return [frame(number) for number in range(FRAMES)]
