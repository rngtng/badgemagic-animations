"""Fireworks for a badge worn upright: rockets climb into the night, burst into stars and rain down as sparks."""
import math
import random

from display import HEIGHT as COLUMNS, WIDTH as ROWS

PORTRAIT = True
FRAMES = 80
SEED = 2027
# Frame of the launch, column, and row of the burst, its radius and the number of sparks in its outer ring. The last three
# are the finale. Rockets still in the air at the end go on in the first frames, which closes the loop.
SHELLS = (
    (0, 5, 11, 5.5, 10),
    (13, 3, 22, 4.5, 8),
    (22, 7, 8, 4.5, 8),
    (34, 5, 17, 5.5, 10),
    (48, 2, 27, 4.5, 8),
    (52, 8, 17, 4.5, 8),
    (56, 5, 7, 5.5, 12),
)
CLIMB_FRAMES = 8
TAIL = 3
# Share of its way a spark has left after each frame, so the burst is quick at first and then hangs in the air.
DRAG = 0.55
# Radius of the inner ring as a share of the outer one.
INNER = 0.5
GRAVITY = 0.09
# Shortest and longest life of a spark, in frames.
LIFE = (9, 16)
# Frames at the end of its life in which a spark twinkles.
TWINKLE = 5


def climb_pixels(age, column, top):
    """The rocket on its way up with its tail. It slows down towards the burst."""
    left = 1 - (age + 1) / CLIMB_FRAMES
    row = top + round((ROWS - 1 - top) * left ** 1.5)
    return {(column, row + y) for y in range(TAIL)}


def burst_pixels(age, shell):
    """The burst the given number of frames after it started: a flash, then sparks that fly out, sink and die."""
    start, column, row, radius, count = shell
    if age == 0:
        return {(column + dx, row + dy) for dx in (-1, 0, 1) for dy in (-1, 0, 1) if not dx or not dy}
    rng = random.Random(SEED + start)
    pixels = set()
    # Every other spark is slower, so that a second ring fills the first.
    for spark in range(2 * count):
        life, phase = rng.randint(*LIFE), rng.randrange(2)
        if age >= life or (age >= life - TWINKLE and (age + phase) % 2):
            continue
        angle = math.pi * spark / count
        reach = radius * (INNER if spark % 2 else 1)
        # Young sparks leave a streak.
        for moment in {age, max(1, age - 1)} if age < 4 else {age}:
            way = reach * (1 - DRAG ** moment)
            pixels.add((round(column + way * math.cos(angle)),
                        round(row + way * math.sin(angle) + GRAVITY * moment ** 2 / 2)))
    return pixels


def shell_pixels(number, shell):
    age = (number - shell[0]) % FRAMES
    if age < CLIMB_FRAMES:
        return climb_pixels(age, shell[1], shell[2])
    return burst_pixels(age - CLIMB_FRAMES, shell)


def frame(number):
    lit = set().union(*(shell_pixels(number, shell) for shell in SHELLS))
    return {(x, y) for x, y in lit if 0 <= x < COLUMNS and 0 <= y < ROWS}


def frames():
    return [frame(number) for number in range(FRAMES)]
