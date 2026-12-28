"""A hex counter: the number as hex text on the left and as a row of binary lights on the right."""
from display import MAX_FRAMES, WIDTH

PORTRAIT = False
DIGITS = 2
BITS_PER_DIGIT = 4
BITS = DIGITS * BITS_PER_DIGIT
# Half a second per number. At one frame per number the last digit is a blur that nobody can read in passing.
FRAMES_PER_NUMBER = 4
NUMBERS = MAX_FRAMES // FRAMES_PER_NUMBER

PREFIX = "0x"
# b and d are lowercase as on a seven segment display, where B looks like 8 and D like 0.
HEX = "0123456789AbCdEF"
FONT = {
    "0": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "1": [".#..", "##..", ".#..", ".#..", ".#..", ".#..", "###."],
    "2": [".##.", "#..#", "...#", "..#.", ".#..", "#...", "####"],
    "3": ["###.", "...#", "...#", ".##.", "...#", "...#", "###."],
    "4": ["#..#", "#..#", "#..#", "####", "...#", "...#", "...#"],
    "5": ["####", "#...", "#...", "###.", "...#", "...#", "###."],
    "6": [".##.", "#...", "#...", "###.", "#..#", "#..#", ".##."],
    "7": ["####", "...#", "...#", "..#.", ".#..", ".#..", ".#.."],
    "8": [".##.", "#..#", "#..#", ".##.", "#..#", "#..#", ".##."],
    "9": [".##.", "#..#", "#..#", ".###", "...#", "...#", ".##."],
    "A": [".##.", "#..#", "#..#", "####", "#..#", "#..#", "#..#"],
    "b": ["#...", "#...", "#...", "###.", "#..#", "#..#", "###."],
    "C": [".###", "#...", "#...", "#...", "#...", "#...", ".###"],
    "d": ["...#", "...#", "...#", ".###", "#..#", "#..#", ".###"],
    "E": ["####", "#...", "#...", "###.", "#...", "#...", "####"],
    "F": ["####", "#...", "#...", "###.", "#...", "#...", "#..."],
    "x": ["...", "...", "#.#", "#.#", ".#.", "#.#", "#.#"],
}
TEXT_TOP = 2
LETTER_GAP = 1

# The lights are higher than the text and end a row below it. On its bottom row the marks of the unlit ones
# would read as an underline that belongs to the text.
LIGHT_TOP = 1
LIGHT_ON = ["##"] * 9
# A light that is off still marks its place, or nobody could tell which bits the lit ones are.
LIGHT_OFF = [".."] * 8 + ["##"]
LIGHT_WIDTH = 2
LIGHT_GAP = 1
# Sets the lights of one hex digit apart from those of the next one.
DIGIT_GAP = 1
LIGHTS_WIDTH = BITS * (LIGHT_WIDTH + LIGHT_GAP) - LIGHT_GAP + (DIGITS - 1) * DIGIT_GAP
LIGHTS_LEFT = WIDTH - LIGHTS_WIDTH


def check(number):
    if not 0 <= number < 1 << BITS:
        raise ValueError("%r does not fit into %d hex digits" % (number, DIGITS))


def picture(rows, left, top):
    return {(left + x, top + y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == "#"}


def text(number):
    check(number)
    digits = ((number >> (BITS_PER_DIGIT * place)) & 0xF for place in reversed(range(DIGITS)))
    return PREFIX + "".join(HEX[digit] for digit in digits)


def text_pixels(number):
    pixels, left = set(), 0
    for char in text(number):
        pixels |= picture(FONT[char], left, TEXT_TOP)
        left += len(FONT[char][0]) + LETTER_GAP
    return pixels


def light_left(position):
    """The left edge of a light. Position 0 is the highest bit, so that the lights read like the text."""
    return LIGHTS_LEFT + position * (LIGHT_WIDTH + LIGHT_GAP) + position // BITS_PER_DIGIT * DIGIT_GAP


def light_pixels(number):
    check(number)
    pixels = set()
    for position in range(BITS):
        lit = (number >> (BITS - 1 - position)) & 1
        pixels |= picture(LIGHT_ON if lit else LIGHT_OFF, light_left(position), LIGHT_TOP)
    return pixels


def frame(number):
    return text_pixels(number) | light_pixels(number)


def frames():
    return [frame(number) for number in range(NUMBERS) for _ in range(FRAMES_PER_NUMBER)]
