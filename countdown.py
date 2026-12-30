"""The last five seconds of the year: the numbers count down, the display flashes and the new year appears."""
import random

from display import HEIGHT, WIDTH, faded

PORTRAIT = False
FRAMES = 80
SEED = 5
YEAR = "2027"
COUNT_FROM = 5
# At speed 7 this is as close to a second as whole frames get.
FRAMES_PER_NUMBER = 8
FLASH_FRAMES = 1
INVERTED_FRAMES = 3
FADE_OUT = 6

FONT = {
    "0": [".#####.", "#######", "##...##", "##...##", "##...##", "##...##", "##...##", "#######", ".#####."],
    "1": ["...##..", "..###..", ".####..", "...##..", "...##..", "...##..", "...##..", ".######", ".######"],
    "2": [".#####.", "#######", "##...##", "....###", "...###.", "..###..", ".###...", "#######", "#######"],
    "3": ["######.", "#######", ".....##", "..####.", "..####.", ".....##", ".....##", "#######", "######."],
    "4": ["##..##.", "##..##.", "##..##.", "##..##.", "#######", "#######", "....##.", "....##.", "....##."],
    "5": ["#######", "#######", "##.....", "######.", "#######", ".....##", ".....##", "#######", "######."],
    "6": [".#####.", "######.", "##.....", "######.", "#######", "##...##", "##...##", "#######", ".#####."],
    "7": ["#######", "#######", ".....##", "....##.", "....##.", "...##..", "...##..", "..##...", "..##..."],
    "8": [".#####.", "#######", "##...##", ".#####.", ".#####.", "##...##", "##...##", "#######", ".#####."],
    "9": [".#####.", "#######", "##...##", "##...##", "#######", ".######", ".....##", ".######", ".#####."],
}
DIGIT_WIDTH, DIGIT_HEIGHT = 7, 9
DIGIT_GAP = 2
TOP = (HEIGHT - DIGIT_HEIGHT) // 2
# The bars beside a number burn down from the outside, two columns per frame.
BAR_ROWS = range(HEIGHT // 2 - 1, HEIGHT // 2 + 2)
BAR_STEP = 2
SPARKLES = 5


def text_width(text):
    return len(text) * (DIGIT_WIDTH + DIGIT_GAP) - DIGIT_GAP


def text_pixels(text):
    """The digits in the middle of the display."""
    left = (WIDTH - text_width(text)) // 2
    return {
        (left + i * (DIGIT_WIDTH + DIGIT_GAP) + x, TOP + y)
        for i, digit in enumerate(text)
        for y, row in enumerate(FONT[digit])
        for x, cell in enumerate(row)
        if cell == "#"
    }


def bar_pixels(step):
    """What is left of the bars in that frame of a number."""
    length = BAR_STEP * (FRAMES_PER_NUMBER - 1 - step)
    left = (WIDTH - DIGIT_WIDTH) // 2 - DIGIT_GAP
    right = left + DIGIT_WIDTH + 2 * DIGIT_GAP
    return {(x, y) for x in [*range(left - length, left), *range(right, right + length)] for y in BAR_ROWS}


def sparkle_pixels(number):
    """Single lights around the year. They keep a pixel of distance, so that it stays readable."""
    year = text_pixels(YEAR)
    halo = {(x + dx, y + dy) for x, y in year for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
    left = (WIDTH - text_width(YEAR)) // 2 - 1
    free = [(x, y) for x in range(WIDTH) for y in range(HEIGHT)
            if (x, y) not in halo and not left <= x < WIDTH - left]
    # Every sparkle stays for two frames, or it is gone before anybody sees it.
    return set(random.Random(SEED + number // 2).sample(free, SPARKLES))


def frames():
    story = [
        text_pixels(str(value)) | bar_pixels(step)
        for value in range(COUNT_FROM, 0, -1)
        for step in range(FRAMES_PER_NUMBER)
    ]
    everything = {(x, y) for x in range(WIDTH) for y in range(HEIGHT)}
    year = text_pixels(YEAR)
    story += [everything] * FLASH_FRAMES + [everything - year] * INVERTED_FRAMES
    story += [year | sparkle_pixels(number) for number in range(len(story), FRAMES - FADE_OUT)]
    return story + [faded(year, 1 - step / FADE_OUT) for step in range(1, FADE_OUT + 1)]
