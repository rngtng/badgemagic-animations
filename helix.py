"""A DNA double helix for a badge worn upright, turning around its vertical axis."""
import math
from fractions import Fraction

from display import FRAMES_PER_MESSAGE, HEIGHT as COLUMNS, WIDTH as ROWS

PORTRAIT = True
# A half turn swaps the two strands, which shows the same picture again, so one run only has to cover that much.
FRAMES = 2 * FRAMES_PER_MESSAGE
AXIS = COLUMNS // 2
RADIUS = AXIS
# Rows a strand needs for one full turn.
PITCH = 22
RUNG_GAP = 4
FIRST_RUNG = 2
# Dark columns on both sides of the front strand. They cut the back strand and the rungs,
# which is the only way to show what lies on top with pixels that are just on or off.
HALO = 1
HALF_ROW = Fraction(1, 2)


def turned(number, row):
    """How far the helix is turned at a row, in full turns. Fractions, as the loop has to close exactly."""
    return Fraction(row, PITCH) + Fraction(number, 2 * FRAMES)


def swing(turns):
    """Columns the first strand is off the axis. The second one is as far off on the other side."""
    half_turns, rest = divmod(2 * turns, 1)
    # The sine of the second half turn is the mirrored one of the first. Taken on its own it differs
    # by a rounding error, which is enough to end up in the neighbouring column.
    return (-1 if half_turns % 2 else 1) * round(RADIUS * math.sin(math.pi * rest))


def first_in_front(turns):
    # The strand that runs to the left on its way down is the front one. That makes the helix
    # right-handed, as DNA is.
    return (turns + Fraction(1, 4)) % 1 >= Fraction(1, 2)


def strands(number, row):
    """The columns of the front strand and the column of the back strand in a row."""
    side = 1 if first_in_front(turned(number, row)) else -1
    # The front strand covers what it passes half a row up and down. That closes its steep part
    # into a solid line, which is widest where it is nearest. The back strand stays a single pixel.
    reach = [side * swing(turned(number, row + step)) for step in (-HALF_ROW, 0, HALF_ROW)]
    return set(range(AXIS + min(reach), AXIS + max(reach) + 1)), AXIS - reach[1]


def frame(number):
    lit = set()
    for row in range(ROWS):
        front, back = strands(number, row)
        behind = {back}
        if row % RUNG_GAP == FIRST_RUNG:
            behind |= set(range(min(back, *front), max(back, *front) + 1))
        halo = set(range(min(front) - HALO, max(front) + HALO + 1))
        lit |= {(column, row) for column in front | (behind - halo)}
    return lit


def frames():
    return [frame(number) for number in range(FRAMES)]
