"""A tiny terminal: somebody types rm -rf / at the prompt, the screen crumbles and an error is all that is left."""
import random

from display import HEIGHT, WIDTH

PORTRAIT = False
SEED = 40
PROMPT = "$ "
COMMAND = "rm -rf /"
ERROR = "SEGFAULT"

# Letters differ in width, as an m needs five columns and the whole command has to fit next to the cursor.
FONT = {
    " ": ["..", "..", "..", "..", "..", "..", ".."],
    "$": ["..#..", ".####", "#.#..", ".###.", "..#.#", "####.", "..#.."],
    "r": ["...", "...", "#.#", "##.", "#..", "#..", "#.."],
    "m": [".....", ".....", "##.#.", "#.#.#", "#.#.#", "#.#.#", "#.#.#"],
    "f": [".##", ".#.", "###", ".#.", ".#.", ".#.", ".#."],
    "-": ["...", "...", "...", "...", "###", "...", "..."],
    "/": ["..#", "..#", ".#.", ".#.", ".#.", "#..", "#.."],
    "S": [".###", "#...", "#...", ".##.", "...#", "...#", "###."],
    "E": ["####", "#...", "#...", "###.", "#...", "#...", "####"],
    "G": [".###", "#...", "#...", "#.##", "#..#", "#..#", ".###"],
    "F": ["####", "#...", "#...", "###.", "#...", "#...", "#..."],
    "A": [".##.", "#..#", "#..#", "####", "#..#", "#..#", "#..#"],
    "U": ["#..#", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "L": ["#...", "#...", "#...", "#...", "#...", "#...", "####"],
    "T": ["#####", "..#..", "..#..", "..#..", "..#..", "..#..", "..#.."],
}
FONT_HEIGHT = 7
TOP = (HEIGHT - FONT_HEIGHT) // 2
LETTER_GAP = 1
CURSOR_WIDTH = 3

# Frames the cursor is lit, and then dark, while nobody types.
BLINK_FRAMES = 4
PROMPT_FRAMES = 8
FRAMES_PER_KEY = 2
# The finished command stays long enough to be read before it is run.
HOLD_FRAMES = 12
# Frames in which the pixels come loose, one after the other. Each one then falls a row per frame.
LOOSEN_FRAMES = 16
ERROR_FRAMES = 15
# Dark frames before the loop brings the prompt back, as a reboot.
REBOOT_FRAMES = 4


def text_width(text):
    return sum(len(FONT[char][0]) + LETTER_GAP for char in text) - LETTER_GAP


def text_pixels(text, left=0):
    if left < 0 or left + text_width(text) > WIDTH:
        raise ValueError("%r does not fit the display at column %d" % (text, left))
    pixels = set()
    for char in text:
        pixels |= {
            (left + x, TOP + y)
            for y, row in enumerate(FONT[char])
            for x, cell in enumerate(row)
            if cell == "#"
        }
        left += len(FONT[char][0]) + LETTER_GAP
    return pixels


def centered(text):
    return text_pixels(text, (WIDTH - text_width(text)) // 2)


def cursor_pixels(text):
    """A block right behind the text."""
    left = text_width(text) + LETTER_GAP
    if left + CURSOR_WIDTH > WIDTH:
        raise ValueError("no room for the cursor behind %r" % (text,))
    return {(left + x, TOP + y) for x in range(CURSOR_WIDTH) for y in range(FONT_HEIGHT)}


def keystrokes():
    """Per frame the number of typed characters and whether the cursor is lit, up to the moment the command runs."""
    def blink(frame):
        return frame % (2 * BLINK_FRAMES) < BLINK_FRAMES

    waiting = [(0, blink(frame)) for frame in range(PROMPT_FRAMES)]
    typing = [(typed, True) for typed in range(1, len(COMMAND) + 1) for _ in range(FRAMES_PER_KEY)]
    reading = [(len(COMMAND), blink(frame)) for frame in range(HOLD_FRAMES)]
    return waiting + typing + reading


def screen(typed, cursor):
    text = PROMPT + COMMAND[:typed]
    return text_pixels(text) | (cursor_pixels(text) if cursor else set())


def loosening():
    """The frame of the decay in which each pixel of the line comes loose. The command goes first, the prompt last."""
    rng = random.Random(SEED)
    prompt = text_pixels(PROMPT)
    command = text_pixels(PROMPT + COMMAND) - prompt
    order = [pixel for part in (command, prompt) for pixel in rng.sample(sorted(part), len(part))]
    return {pixel: 1 + i * LOOSEN_FRAMES // len(order) for i, pixel in enumerate(order)}


def decay():
    """Yields the pixels still in place and the ones falling, frame by frame, until the display is empty."""
    loose = loosening()
    for frame in range(LOOSEN_FRAMES + HEIGHT - TOP):
        standing = {pixel for pixel, start in loose.items() if frame < start}
        falling = {(x, y + frame - start + 1) for (x, y), start in loose.items() if frame >= start}
        yield standing, {(x, y) for x, y in falling if y < HEIGHT}


def frames():
    story = [screen(typed, cursor) for typed, cursor in keystrokes()]
    story += [standing | falling for standing, falling in decay()]
    return story + [centered(ERROR)] * ERROR_FRAMES + [set()] * REBOOT_FRAMES
