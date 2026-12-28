"""Stack overflow for a badge worn upright: stack frames are pushed faster and faster onto a pile,
    until it hits the top edge, flashes, shakes and drops out through the bottom.
"""
import random
from itertools import combinations

from display import FRAMES_PER_MESSAGE, HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS

PORTRAIT = True
SEED = 40
# Narrower than the display, so that the pile has room to shake.
BOX_WIDTH, BOX_HEIGHT = 9, 4
BOX_GAP = 1
PITCH = BOX_HEIGHT + BOX_GAP
BOXES = (ROWS + BOX_GAP) // PITCH
LEFT = (COLUMNS - BOX_WIDTH) // 2
INSIDE_WIDTH = BOX_WIDTH - 2
INSIDE_CELLS = INSIDE_WIDTH * (BOX_HEIGHT - 2)
# Few enough that the frame of a box stands out, enough that no two boxes look alike.
INSIDE_LIT = 4
# Rows a pushed box falls per frame.
FALL = 3
# Frames from one landing to the next. Every push comes sooner than the one before, like a runaway recursion.
FIRST_GAP = 10
SPEEDUP = 0.8
FLASHES = 2
# Columns the full pile is off its place, frame by frame.
SHAKE = (-1, 1, -1, 1)

DISPLAY = {(x, y) for x in range(COLUMNS) for y in range(ROWS)}


def box_pixels(top, inside, shift=0):
    """The part of a box that is on the display. inside names the lit cells within its frame, row by row."""
    if not all(0 <= cell < INSIDE_CELLS for cell in inside):
        raise ValueError("a box has the cells 0 to %d inside, not %r" % (INSIDE_CELLS - 1, inside))
    pixels = {
        (x, y)
        for y in range(BOX_HEIGHT)
        for x in range(BOX_WIDTH)
        if x in (0, BOX_WIDTH - 1) or y in (0, BOX_HEIGHT - 1)
    }
    pixels |= {(1 + cell % INSIDE_WIDTH, 1 + cell // INSIDE_WIDTH) for cell in inside}
    return {(LEFT + shift + x, top + y) for x, y in pixels} & DISPLAY


def insides():
    """A different picture for every box."""
    return random.Random(SEED).sample(list(combinations(range(INSIDE_CELLS), INSIDE_LIT)), BOXES)


def resting_top(number):
    """The top row of a box that lies on the pile. Box 0 is the lowest."""
    if not 0 <= number < BOXES:
        raise ValueError("the pile holds the boxes 0 to %d, not %r" % (BOXES - 1, number))
    return ROWS - BOX_HEIGHT - number * PITCH


def landings():
    """The frame in which each box lands. The first one comes in from just above the display."""
    result = [-(-ROWS // FALL)]
    for push in range(BOXES - 1):
        result.append(result[-1] + max(1, round(FIRST_GAP * SPEEDUP ** push)))
    return result


def pushes():
    """The pile and the boxes still falling onto it, frame by frame, until the last box has landed."""
    boxes = list(zip(insides(), landings()))
    result = []
    for frame in range(boxes[-1][1] + 1):
        pile, falling = set(), set()
        for number, (inside, landing) in enumerate(boxes):
            if frame >= landing:
                pile |= box_pixels(resting_top(number), inside)
            else:
                falling |= box_pixels(resting_top(number) - FALL * (landing - frame), inside)
        result.append((pile, falling))
    return result


def full_pile(shift=0):
    return set().union(*(box_pixels(resting_top(number), inside, shift) for number, inside in enumerate(insides())))


def overflow():
    """The full pile flashes by showing its negative, then it shakes."""
    pile = full_pile()
    return [DISPLAY - pile, pile] * FLASHES + [full_pile(shift) for shift in SHAKE]


def collapse():
    """The boxes fall out through the bottom, faster and faster. Each one starts a frame after the one below it,
        so that the pile tears apart from the bottom. Ends with the empty display.
    """
    boxes = list(enumerate(insides()))
    result = []
    while not result or result[-1]:
        age = len(result) + 1
        result.append(set().union(*(
            box_pixels(resting_top(number) + max(0, age - number) ** 2, inside)
            for number, inside in boxes
        )))
    return result


def frames():
    result = [pile | falling for pile, falling in pushes()] + overflow() + collapse()
    result += [set()] * (-len(result) % FRAMES_PER_MESSAGE)
    if len(result) > MAX_FRAMES:
        raise ValueError("%d frames are more than the %d the badge stores" % (len(result), MAX_FRAMES))
    return result
