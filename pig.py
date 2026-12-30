"""A lucky pig for the new year: it finds a four-leaf clover, eats it, hops for joy and trots on."""
from display import HEIGHT, WIDTH

PORTRAIT = False
FRAMES = 80
BODY = (
    "..........#..#..",
    "#...##########..",
    ".#############..",
    "#.########.#####",
    "..##############",
    "..###########.#.",
    "..#############.",
)
LEGS = (
    ("..##.....##.....", "..##.....##....."),
    ("...##...##......", "....#...#......."),
)
MUNCHING = (
    "..........#..#..",
    "#...##########..",
    ".#############..",
    "#.########.#####",
    "..##############",
    "..##########....",
    "..#############.",
)
CLOVER = (
    ".##.##.",
    "###.###",
    ".##.##.",
    "...#...",
    ".##.##.",
    "###.###",
    ".##.##.",
    "...#...",
    "....#..",
)
HEART = (
    ".#.#.",
    "#####",
    "#####",
    ".###.",
    "..#..",
)
PIG_WIDTH = len(BODY[0])
PIG_TOP = HEIGHT - len(BODY) - len(LEGS[0])
CLOVER_LEFT = 35
STOP = CLOVER_LEFT - PIG_WIDTH - 1

# The clover grows a row per frame, then the pig comes in, a column per frame.
GROWN = len(CLOVER)
ENTER = 6
ARRIVE = ENTER + PIG_WIDTH + STOP
# Frames per bite, each of which takes two columns off the clover and has the pig follow.
BITE_FRAMES = 4
BITE = 2
BITES = 4
EATEN = ARRIVE + BITES * BITE_FRAMES
# The hops, as rows above the ground.
HOPS = (1, 2, 1, 0) * 3
LEAVE = EATEN + len(HOPS)
LEAVE_SPEED = 2
HEART_LEFT = 13


def sprite(rows, left, top):
    return {(left + x, top + y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == "#"}


def bites(number):
    """Bites that are gone from the clover. The last one takes what is left once the pig has chewed."""
    return min(BITES - 1, max(0, (number - ARRIVE) // BITE_FRAMES))


def pig_left(number):
    if number < ARRIVE:
        return STOP - (ARRIVE - number)
    return STOP + BITE * bites(number) + max(0, number - LEAVE + 1) * LEAVE_SPEED


def pig_pixels(number):
    walking = number < ARRIVE or number >= LEAVE
    legs = LEGS[number // 2 % 2 if walking else 0]
    munching = ARRIVE <= number < EATEN and number // 2 % 2
    hop = HOPS[number - EATEN] if EATEN <= number < LEAVE else 0
    return sprite((MUNCHING if munching else BODY) + legs, pig_left(number), PIG_TOP - hop)


def clover_pixels(number):
    """The clover, as far as it has grown and as far as it is not eaten."""
    if number >= EATEN:
        return set()
    top = HEIGHT - min(number + 1, GROWN)
    return {(x, y) for x, y in sprite(CLOVER, CLOVER_LEFT, top) if x >= CLOVER_LEFT + BITE * bites(number)}


def heart_pixels(number):
    """A heart that rises behind the pig while it hops."""
    if not EATEN <= number < LEAVE:
        return set()
    return sprite(HEART, HEART_LEFT, max(0, 5 - (number - EATEN)))


def frame(number):
    lit = pig_pixels(number) | clover_pixels(number) | heart_pixels(number)
    return {(x, y) for x, y in lit if 0 <= x < WIDTH and 0 <= y < HEIGHT}


def frames():
    return [frame(number) for number in range(FRAMES)]
