"""An elementary cellular automaton for a badge worn upright: every row is a generation, the newest one at the bottom,
and the history scrolls up. Rule 60 grows Sierpinski triangles out of a single cell.
"""
from display import HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS

PORTRAIT = True
RULE = 60
# Rule 60 only looks to the left, so a cell at the left edge grows the whole triangle. Between dark edges it is back
# to that single cell after 16 generations, and only a run of a whole number of such triangles loops without a jump.
START = (1,) + (0,) * (COLUMNS - 1)
FRAMES = MAX_FRAMES


def step(cells, rule=RULE):
    """The generation after the given one. The cells beyond both edges are dark."""
    if rule not in range(256):
        raise ValueError("rule has to be a whole number from 0 to 255, not %r" % (rule,))
    padded = (0, *cells, 0)
    return tuple(
        rule >> (left << 2 | cell << 1 | right) & 1
        for left, cell, right in zip(padded, padded[1:], padded[2:])
    )


def generations(count, start=START, rule=RULE):
    rows = [tuple(start)]
    while len(rows) < count:
        rows.append(step(rows[-1], rule))
    return rows[:count]


def frame(number):
    visible = generations(number + ROWS)[number:]
    return {(x, y) for y, cells in enumerate(visible) for x, cell in enumerate(cells) if cell}


def frames():
    return [frame(number) for number in range(FRAMES)]
