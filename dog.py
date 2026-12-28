"""A dog trots in, squats, leaves a pile behind and trots out. The pile steams for a while and fades."""
from display import HEIGHT, WIDTH, faded

PORTRAIT = False
FRAMES = 70

BODY = (
    "............##..",
    "#...........###.",
    ".#..........####",
    "..#.........###.",
    "..###########...",
    "..###########...",
    "..###########...",
)
# Legs spread and legs together: shown in turns, the dog walks.
STRIDE = (
    BODY + ("..#.#.....#.#...", ".#...#...#...#..", ".#...#...#...#.."),
    BODY + ("...#.#....#.#...", "...#.#....#.#...", "...#.#....#.#..."),
)
# The tail points up and quivers: shown in turns, the dog strains.
STRAIN = tuple(
    ("............##..", "............###.", tail + "...........####", "#...........###.") + (
        "#..##########...",
        ".############...",
        ".###########....",
        ".####.....#.#...",
        "..##......#.#...",
        ".#.#......#.#...",
    )
    for tail in ("#", ".")
)
PILE = (
    (".....", ".....", ".....", ".###."),
    (".....", ".....", ".###.", "#####"),
    ("..#..", ".##..", ".####", "#####"),
)

STEP = 2
# Column of the dog's left edge where it squats. The pile lands just behind it.
SPOT = 23
START = SPOT - STEP * 20
PILE_LEFT = SPOT - len(PILE[0][0])
# Frames: standing still before and after, squatting, and from one stage of the pile to the next.
PAUSE = 2
SQUAT = 20
PUSH = 5
FADE = 4
ENTERED = (SPOT - START) // STEP
SQUATTING = ENTERED + PAUSE
DONE = SQUATTING + SQUAT
LEAVING = DONE + PAUSE
# The steam rises above the pile, up to this row.
STEAM_TOP = 1
STEAM_COLUMNS = (0, 3)


def sprite_pixels(sprite, left):
    """A picture with its bottom row on the bottom row of the display."""
    top = HEIGHT - len(sprite)
    return {(left + x, top + y) for y, row in enumerate(sprite) for x, cell in enumerate(row) if cell == "#"}


def dog_pixels(number):
    if number <= ENTERED:
        return sprite_pixels(STRIDE[number % 2], START + STEP * number)
    if number < SQUATTING or DONE <= number < LEAVING:
        return sprite_pixels(STRIDE[1], SPOT)
    if number < DONE:
        return sprite_pixels(STRAIN[number // 2 % 2], SPOT)
    return sprite_pixels(STRIDE[number % 2], SPOT + STEP * (number - LEAVING + 1))


def pile_stage(number):
    """How much of the pile lies there: None before the first push, then the index into PILE."""
    pushes = (number - SQUATTING) // PUSH
    return None if pushes < 1 else min(pushes, len(PILE)) - 1


def steam_pixels(number):
    """Two wavy lines above the finished pile. The waves move up a row every other frame."""
    if pile_stage(number) != len(PILE) - 1:
        return set()
    pile_top = HEIGHT - len(PILE[-1])
    return {
        (PILE_LEFT + column + (y + number // 2) // 2 % 2, y)
        for column in STEAM_COLUMNS
        for y in range(STEAM_TOP, pile_top - 1)
    }


def frame(number):
    if not 0 <= number < FRAMES:
        raise ValueError("frame %r is not one of the %d frames" % (number, FRAMES))
    stage = pile_stage(number)
    pile = set() if stage is None else sprite_pixels(PILE[stage], PILE_LEFT)
    left_behind = faded(pile | steam_pixels(number), min(1, (FRAMES - number) / (FADE + 1)))
    return {(x, y) for x, y in dog_pixels(number) | left_behind if 0 <= x < WIDTH}


def frames():
    return [frame(number) for number in range(FRAMES)]
