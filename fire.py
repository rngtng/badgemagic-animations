"""Fire for a badge worn upright: heat comes in at the bottom, rises and cools, and is dithered into dots."""
import random

from display import HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS

PORTRAIT = True
FRAMES = MAX_FRAMES
SEED = 40
# Rows the heat rises from one frame to the next, so that a flame crosses the display in about three seconds.
RISE = 2
STEPS = FRAMES * RISE
# Lowest and highest heat a source below the display feeds in. The lowest keeps the bottom rows lit.
SOURCE_HEAT = (0.45, 1.2)
# The higher, the fewer sources blaze while the others smoulder, which sets single tongues apart.
SOURCE_CONTRAST = 3
# Steps a source takes to glide from one random heat to the next. Long enough for a hot source to grow
# a tongue instead of a dot.
SOURCE_PACE = 8
# Share of its heat a pixel gives to each of the two beside the one above it. It tapers the tongues,
# but too much of it melts them into one flame.
SPREAD = 0.13
# Heat lost per row. It sets how high the flames reach.
COOLING = 0.016
# Heat a pixel needs to light up, drawn per pixel from this range. Narrow, so that a flame keeps a sharp edge.
GLOW = (0.28, 0.36)
# A few pixels light up at a trace of heat and fly on as sparks where the flame is gone already,
# a few others need so much that they stay dark holes in the embers.
SPARK_SHARE, SPARK_GLOW = 0.05, 0.04
HOLE_SHARE, HOLE_GLOW = 0.04, 0.7


def sources():
    """The heat fed into every column, step by step. It repeats after STEPS, which closes the loop."""
    if STEPS % SOURCE_PACE:
        raise ValueError("a source pace of %d does not divide the %d steps of a run" % (SOURCE_PACE, STEPS))
    rng = random.Random(SEED)
    low, high = SOURCE_HEAT
    columns = []
    for _ in range(COLUMNS):
        heats = [low + (high - low) * rng.random() ** SOURCE_CONTRAST for _ in range(STEPS // SOURCE_PACE)]
        # Without a shift of its own every column would turn at the same step, which shows as rising stripes.
        shift = rng.randrange(SOURCE_PACE)
        column = []
        for step in range(STEPS):
            index, part = divmod(step + shift, SOURCE_PACE)
            start, end = heats[index % len(heats)], heats[(index + 1) % len(heats)]
            column.append(start + (end - start) * part / SOURCE_PACE)
        columns.append(column)
    return [list(row) for row in zip(*columns)]


def glows():
    """The heat each pixel of a pattern needs to light up. The pattern is STEPS rows high and rises with the heat,
        so that a spark or a hole travels upwards instead of flickering on the spot.
    """
    rng = random.Random(SEED + 1)

    def glow():
        kind = rng.random()
        if kind < SPARK_SHARE:
            return SPARK_GLOW
        if kind < SPARK_SHARE + HOLE_SHARE:
            return HOLE_GLOW
        return rng.uniform(*GLOW)

    return [[glow() for _ in range(COLUMNS)] for _ in range(STEPS)]


def rise(heat, source):
    """The heat a step later: every row takes over the row below it, spread a bit to the sides and cooled."""
    last = COLUMNS - 1
    return [
        [
            max(0.0, (1 - 2 * SPREAD) * row[x] + SPREAD * (row[max(x - 1, 0)] + row[min(x + 1, last)]) - COOLING)
            for x in range(COLUMNS)
        ]
        for row in heat[1:] + [source]
    ]


def burn(count):
    """Yields count frames. A row holds what the sources fed in up to ROWS steps ago and nothing older, so after
        that many steps the fire burns as if it had done so forever, and a whole run later it burns the same again.
    """
    feed, pattern = sources(), glows()
    heat = [[0.0] * COLUMNS for _ in range(ROWS)]
    for step in range(-ROWS, count * RISE):
        heat = rise(heat, feed[step % STEPS])
        if step >= 0 and step % RISE == 0:
            yield {
                (x, y)
                for y in range(ROWS)
                for x in range(COLUMNS)
                if heat[y][x] > pattern[(y + step) % STEPS][x]
            }


def frames():
    return list(burn(FRAMES))
