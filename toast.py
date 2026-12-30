"""Two glasses of sparkling wine meet in the middle, clink with a spray of sparks and part to say PROST."""
from display import HEIGHT, WIDTH, faded

PORTRAIT = False
FRAMES = 80
GLASS = (
    "#.....#",
    "#.....#",
    "#######",
    "#.....#",
    "#.....#",
    ".#...#.",
    "..#.#..",
    "...#...",
    "...#...",
    ".#####.",
)
GLASS_WIDTH = len(GLASS[0])
GLASS_TOP = HEIGHT - len(GLASS)
# The way of a bubble through the wine and out of it, a step per frame, and the frames between two bubbles.
BUBBLE_WAY = ((3, 5), (2, 4), (3, 3), (3, 1), (4, 0))
BUBBLE_GAPS = (0, 2)
# Column of the left glass at rest and when the glasses touch. The right one mirrors it.
REST, TOUCH = 1, WIDTH // 2 - GLASS_WIDTH
START = 6
CLINK = 18
PART = 26
APART = 37
WORD = "PROST"
WORD_START = 38
FADE_IN = 3
FADE_OUT = 6
FONT = {
    "P": ["###.", "#..#", "#..#", "###.", "#...", "#...", "#..."],
    "R": ["###.", "#..#", "#..#", "###.", "#.#.", "#..#", "#..#"],
    "O": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###."],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
}
LETTER_GAP = 1
WORD_TOP = 2
# Ways of the sparks of the left half that fly from the rims, in columns and rows per frame.
SPARKS = ((0, -1), (-2, -1), (-3, 0), (-3, 1), (-2, 0))
SPARK_FRAMES = 6


def left_column(number):
    """The column of the left glass: it speeds up on its way to the clink and slows down on its way back."""
    way = TOUCH - REST
    if number < START or number >= APART:
        return REST
    if number <= CLINK:
        return REST + round(way * ((number - START) / (CLINK - START)) ** 2)
    if number < PART:
        return TOUCH
    return REST + round(way * ((APART - number) / (APART - PART)) ** 2)


def glass_pixels(left, number):
    pixels = {(left + x, GLASS_TOP + y) for y, row in enumerate(GLASS) for x, cell in enumerate(row) if cell == "#"}
    bubbles = [BUBBLE_WAY[(number + gap) % len(BUBBLE_WAY)] for gap in BUBBLE_GAPS]
    return pixels | {(left + x, GLASS_TOP + y) for x, y in bubbles}


def mirrored(pixels):
    return {(WIDTH - 1 - x, y) for x, y in pixels}


def spark_pixels(age):
    """The sparks fly from where the rims touch, over and beside the glasses."""
    if not 0 <= age < SPARK_FRAMES:
        return set()
    half = {(WIDTH // 2 - 1 + dx * age, 1 + dy * age) for dx, dy in SPARKS}
    return {(x, y) for x, y in half | mirrored(half) if 0 <= x < WIDTH and 0 <= y < HEIGHT}


def word_pixels():
    left = (WIDTH - sum(len(FONT[char][0]) + LETTER_GAP for char in WORD) + LETTER_GAP) // 2
    pixels = set()
    for char in WORD:
        pixels |= {(left + x, WORD_TOP + y) for y, row in enumerate(FONT[char]) for x, c in enumerate(row) if c == "#"}
        left += len(FONT[char][0]) + LETTER_GAP
    return pixels


def frame(number):
    glass = glass_pixels(left_column(number), number)
    glasses = glass | mirrored(glass)
    if number >= WORD_START:
        share = min((number - WORD_START + 1) / FADE_IN, (FRAMES - number) / (FADE_OUT + 1), 1)
        return glasses | faded(word_pixels(), share)
    return glasses | spark_pixels(number - CLINK)


def frames():
    return [frame(number) for number in range(FRAMES)]
