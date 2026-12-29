"""A cat chases a laser dot to and fro, pounces, finds nothing under its paws and falls asleep."""
from display import HEIGHT, WIDTH

PORTRAIT = False

# All pictures look to the right and are equally wide, so that the cat turns on the spot when they are mirrored.
SIT = (
    ".......#...#...",
    ".......#####...",
    ".......#.#.#...",
    ".......#####...",
    ".#......###....",
    "#.....#####....",
    "#....######....",
    "#....######....",
    ".##########....",
)
# Legs stretched and legs gathered: shown in turns, the cat runs.
RUN = (
    (
        "..........#...#",
        "#.........#####",
        ".#........#.#.#",
        ".#........#####",
        "..###########..",
        "..##########...",
        "..##########...",
        ".##.......###..",
        "##..........##.",
    ),
    (
        "..........#...#",
        "..........#####",
        "##........#.#.#",
        ".##.......#####",
        "..###########..",
        "..##########...",
        "..##########...",
        "...###...###...",
        ".....##.##.....",
    ),
)
# Curled up, breathing out and in.
SLEEP = (
    (
        ".........#...#.",
        "...####..#####.",
        ".#######.#####.",
        "########.#####.",
        "#########.###..",
        ".############..",
    ),
    (
        "...####..#...#.",
        "..######.#####.",
        ".#######.#####.",
        "########.#####.",
        "#########.###..",
        ".############..",
    ),
)
BREATH = 4

DOT = ("##", "##")
DOT_TOP = HEIGHT - len(DOT)
# Columns of the dot at both ends of its way, and of the cat's left edge right in front of them.
DOT_LEFT, DOT_RIGHT = 1, WIDTH - 3
HOME, AWAY = 3, 24
STEP = 3
# Rows the cat is off the ground in the frames of its pounce.
POUNCE = (2, 2, 1, 0)

Z = ("####", "..#.", ".#..", "####")
# Where the z rises to, stage by stage: columns behind the cat's left edge and top row.
SNORE = ((15, 5), (17, 3), (19, 1), (21, 0))
SNORE_PACE = 2
# Three snores, each with a pause before it.
SLEEP_FRAMES = 3 * SNORE_PACE * (len(SNORE) + 1)


def picture(rows, left, top, mirrored=False):
    return {
        (left + x, top + y)
        for y, row in enumerate(rows)
        for x, cell in enumerate(reversed(row) if mirrored else row)
        if cell == "#"
    }


def cat_pixels(rows, left, lift=0, mirrored=False):
    return picture(rows, left, HEIGHT - len(rows) - lift, mirrored)


def hop(start, end, count):
    """The dot darts over the cat along the top edge: its place in count frames, ending on the ground."""
    return [
        (start + (end - start) * i // count, DOT_TOP if i == count else 0)
        for i in range(1, count + 1)
    ]


def story():
    """Yields the pixels of the cat, the place of the dot or None, and the pixels of the snoring, frame by frame."""
    def run(start, end, dot):
        count = abs(end - start) // STEP
        for i in range(1, count + 1):
            left = start + (end - start) * i // count
            # The dot trembles, as nobody holds a laser still.
            yield cat_pixels(RUN[i % 2], left, mirrored=end < start), (dot - i // 2 % 2, DOT_TOP), set()

    def watch(left, places, mirrored):
        for place in places:
            yield cat_pixels(SIT, left, mirrored=mirrored), place, set()

    yield from watch(HOME, [(DOT_RIGHT - i // 2 % 2, DOT_TOP) for i in range(6)], False)
    yield from run(HOME, AWAY, DOT_RIGHT)
    yield from watch(AWAY, hop(DOT_RIGHT, DOT_LEFT, 3), False)
    yield from run(AWAY, HOME, DOT_LEFT + 1)
    yield from watch(HOME, hop(DOT_LEFT, DOT_RIGHT, 3), True)
    yield from run(HOME, AWAY, DOT_RIGHT)
    yield from watch(AWAY, hop(DOT_RIGHT, DOT_LEFT, 3), False)
    pounce_from = HOME + STEP * len(POUNCE)
    yield from run(AWAY, pounce_from, DOT_LEFT + 1)
    for i, lift in enumerate(POUNCE, 1):
        landed = i == len(POUNCE)
        yield (cat_pixels(RUN[0], pounce_from - STEP * i, lift, mirrored=True),
               None if landed else (DOT_LEFT, DOT_TOP), set())
    # Where is it? The cat looks to one side, then to the other.
    yield from watch(HOME, [None] * 4, True)
    yield from watch(HOME, [None] * 3, False)
    for i in range(SLEEP_FRAMES):
        stage = i // SNORE_PACE % (len(SNORE) + 1)
        snore = set()
        if stage:
            column, top = SNORE[stage - 1]
            snore = picture(Z, HOME + column, top)
        yield cat_pixels(SLEEP[i // BREATH % 2], HOME), None, snore


def frame(cat, place, snore):
    if place is None:
        return cat | snore
    dot = picture(DOT, *place)
    # A dark rim keeps the dot apart from the cat.
    rim = {(x + dx, y + dy) for x, y in dot for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    return cat - rim | dot


def frames():
    return [frame(*scene) for scene in story()]
