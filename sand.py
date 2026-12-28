"""An hourglass for a badge worn upright: sand runs through the neck and piles up below."""
import random

from display import HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS

PORTRAIT = True
FRAMES = MAX_FRAMES
SEED = 40
MIDDLE = COLUMNS // 2
NECK = ROWS // 2
# Rows a wall takes to come one column closer to the neck. On less than one, sand would stay on a ledge.
STEEPNESS = 2
# Rows left empty under the top cap at the start. The heap below is pointed and needs that room,
# otherwise it grows into the neck and blocks it.
AIR_ROWS = 2
# Simulation steps per frame, taken in turns. The grains of the stream follow each other two rows apart,
# so with an even number of steps it would seem to stand still.
STEPS_PER_FRAME = (3, 5)
# Frames the full glass rests before the sand runs. Together with the rest at the end,
# the jump from one run to the next reads as the glass being turned.
START_FRAMES = 4


def half_width(y):
    """Free columns on each side of the middle column."""
    from_neck = NECK - 1 - y if y < NECK else y - NECK
    return min(MIDDLE - 1, from_neck // STEEPNESS)


INSIDE = {
    (x, y)
    for y in range(1, ROWS - 1)
    for x in range(MIDDLE - half_width(y), MIDDLE + half_width(y) + 1)
}
GLASS = (
    {(x, y) for x in range(COLUMNS) for y in (0, ROWS - 1)}
    | {(MIDDLE + side * (half_width(y) + 1), y) for y in range(1, ROWS - 1) for side in (-1, 1)}
)


def upper(cells):
    return {(x, y) for x, y in cells if y < NECK}


def full():
    """The sand before the first grain falls."""
    return {(x, y) for x, y in upper(INSIDE) if y > AIR_ROWS}


def step(sand, rng, inside=INSIDE):
    """The sand one moment later. A grain falls straight down if that cell is free, else it slides down to a
        free side. All grains move at once, so a cell that is only just being left is not free yet.
    """
    if not sand <= inside:
        raise ValueError("sand outside the glass: %r" % sorted(sand - inside))
    falling = {(x, y) for x, y in sand if (x, y + 1) in inside and (x, y + 1) not in sand}
    moved = {(x, y + 1) for x, y in falling}
    # Without the shuffle the same grain would win every time two of them want the same cell,
    # and the sand would drain along one wall.
    waiting = sorted(sand - falling)
    rng.shuffle(waiting)
    for x, y in waiting:
        for dx in rng.sample((-1, 1), 2):
            target = (x + dx, y + 1)
            if target in inside and target not in sand and target not in moved:
                break
        else:
            target = (x, y)
        moved.add(target)
    return moved


def states():
    """The sand frame by frame."""
    rng = random.Random(SEED)
    sand = full()
    result = [sand] * START_FRAMES
    while len(result) < FRAMES:
        for _ in range(STEPS_PER_FRAME[len(result) % len(STEPS_PER_FRAME)]):
            sand = step(sand, rng)
        result.append(sand)
    if upper(sand):
        raise ValueError("%d grains are still in the upper chamber at the end" % len(upper(sand)))
    return result


def frames():
    return [GLASS | sand for sand in states()]
