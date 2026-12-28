"""Code rain for a badge worn upright: in every column drops fall and leave a trail that thins out."""
import random
from dataclasses import dataclass

from display import HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS

PORTRAIT = True
FRAMES = MAX_FRAMES
SEED = 40
# Rows a drop falls, and the number of frames it takes for that.
PACES = ((1, 2), (1, 1), (1, 1), (2, 1))
TAIL = (6, 16)
# Rows from one drop of a column to the next. Much less than the display is high, and a column never gets dark.
MIN_CYCLE = 40
# Share of the tail a pixel stays lit for, at least. Below that the trail tears right behind the head.
MIN_GLOW = 0.3


@dataclass(frozen=True)
class Stream:
    """The drops of one column. They follow each other at a distance of cycle rows."""
    rows: int
    frames: int
    cycle: int
    phase: int
    tail: int

    def head(self, frame):
        return (self.phase + frame * self.rows // self.frames) % self.cycle


def streams():
    rng = random.Random(SEED)
    result = []
    for _ in range(COLUMNS):
        rows, frames = rng.choice(PACES)
        fallen = FRAMES * rows // frames
        # Only a cycle that divides the rows fallen in one run puts every drop back where it started.
        cycles = [cycle for cycle in range(MIN_CYCLE, fallen + 1) if fallen % cycle == 0]
        cycle = rng.choice(cycles)
        result.append(Stream(rows, frames, cycle, rng.randrange(cycle), rng.randint(*TAIL)))
    return result


def glow():
    """How long each pixel stays lit after a head passed, as a share of the tail. Fixed per pixel,
        so trails thin out without flickering.
    """
    rng = random.Random(SEED + 1)
    return [[rng.uniform(MIN_GLOW, 1) for _ in range(ROWS)] for _ in range(COLUMNS)]


def frame(number, columns=None, glows=None):
    columns = columns or streams()
    glows = glows or glow()
    return {
        (x, y)
        for x, stream in enumerate(columns)
        for y in range(ROWS)
        if (stream.head(number) - y) % stream.cycle <= stream.tail * glows[x][y]
    }


def frames():
    columns, glows = streams(), glow()
    return [frame(number, columns, glows) for number in range(FRAMES)]
