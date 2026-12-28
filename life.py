"""Conway's Game of Life on a display whose edges wrap around: a fleet of gliders, the hacker emblem, flies across."""
from collections import Counter

from display import HEIGHT, MAX_FRAMES, WIDTH

PORTRAIT = False
FRAMES = MAX_FRAMES
GLIDER = (".#.", "..#", "###")
# Generations after which a glider has its shape again, one cell further down and to the right.
GLIDER_PERIOD = 4


def step(live):
    """The generation that follows the given live cells."""
    neighbours = Counter(
        ((x + dx) % WIDTH, (y + dy) % HEIGHT)
        for x, y in live
        for dx in (-1, 0, 1)
        for dy in (-1, 0, 1)
        if dx or dy
    )
    return {cell for cell, count in neighbours.items() if count == 3 or count == 2 and cell in live}


def fleet(generations=FRAMES):
    """Gliders that are back in the same picture after the given number of generations.
        A lone glider has to go around the display many times for that, far longer than the badge has frames.
        So a glider stands on every place that one of them reaches by repeating the way it travels in one run,
        and each of them ends where another one started. Whether they have room to fly is not checked.
    """
    if generations % GLIDER_PERIOD:
        raise ValueError("a glider has its shape again only every %d generations, not after %d"
                         % (GLIDER_PERIOD, generations))
    travel = generations // GLIDER_PERIOD
    places = set()
    place = (0, 0)
    while place not in places:
        places.add(place)
        place = ((place[0] + travel) % WIDTH, (place[1] + travel) % HEIGHT)
    return {
        ((left + x) % WIDTH, (top + y) % HEIGHT)
        for left, top in places
        for y, row in enumerate(GLIDER)
        for x, cell in enumerate(row)
        if cell == "#"
    }


def frames():
    result = [fleet()]
    while len(result) < FRAMES:
        result.append(step(result[-1]))
    return result
