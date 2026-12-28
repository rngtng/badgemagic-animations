"""A chomper that eats letters instead of dots, lets a few puffs go and leaves a verdict behind."""
from display import FRAMES_PER_MESSAGE, HEIGHT, WIDTH

PORTRAIT = False
RADIUS = 5
DIAMETER = 2 * RADIUS + 1
# How far the jaws are open in the frames of one bite, as the slope of the jaw line. 0 is shut.
BITE = (0, 0.4, 0.8, 1.2, 0.8, 0.4)

FONT = {
    "A": [".####.", "######", "##..##", "##..##", "######", "######", "##..##", "##..##", "##..##"],
    "F": ["######", "######", "##....", "##....", "#####.", "#####.", "##....", "##....", "##...."],
    "D": ["#####.", "######", "##..##", "##..##", "##..##", "##..##", "##..##", "######", "#####."],
    "W": ["##...##", "##...##", "##...##", "##...##", "##.#.##", "##.#.##", "#######", "###.###", "##...##"],
    "E": ["######", "######", "##....", "##....", "#####.", "#####.", "##....", "######", "######"],
    "G": [".####.", "######", "##....", "##....", "##.###", "##.###", "##..##", "######", ".####."],
    "!": ["##", "##", "##", "##", "##", "##", "..", "##", "##"],
}
LETTER_TOP = 1
LETTER_GAP = 3
MEAL = "AFD"
# Shown once the chomper is gone, so that the loop does not bring the meal straight back.
VERDICT = "WEG!"
VERDICT_FRAMES = 2 * FRAMES_PER_MESSAGE

# After the last letter the chomper lets a few puffs go. Each one stays small and rises while it thins out,
# as anything that spreads out in all directions reads as an explosion. A stage is its top row and its picture.
PUFF = (
    (7, ["##", "##"]),
    (5, [".#.", "#.#", ".#."]),
    (3, ["#..", "..#"]),
)
PUFF_FRAMES_PER_STAGE = 3
PUFF_COUNT = 3
PUFF_INTERVAL = 4


def text_pixels(text):
    """The text in the middle of the display."""
    width = sum(len(FONT[char][0]) for char in text) + LETTER_GAP * (len(text) - 1)
    left = (WIDTH - width) // 2
    pixels = set()
    for char in text:
        pixels |= {
            (left + x, LETTER_TOP + y)
            for y, row in enumerate(FONT[char])
            for x, cell in enumerate(row)
            if cell == "#"
        }
        left += len(FONT[char][0]) + LETTER_GAP
    return pixels


def chomper_pixels(left, jaw_slope):
    cx, cy = left + RADIUS, RADIUS
    pixels = set()
    for y in range(HEIGHT):
        for x in range(left, left + DIAMETER):
            dx, dy = x - cx, y - cy
            if dx * dx + dy * dy > (RADIUS + 0.5) ** 2:
                continue
            in_mouth = dx >= 0 and abs(dy) <= dx * jaw_slope if jaw_slope else dy == 0 and dx >= 2
            is_eye = (dx, dy) == (0, -3)
            if not in_mouth and not is_eye:
                pixels.add((x, y))
    return pixels


def puff_pixels(age, right):
    """One puff a number of frames after it came out, with its right edge at the given column."""
    stage = age // PUFF_FRAMES_PER_STAGE
    if stage >= len(PUFF):
        return set()
    top, rows = PUFF[stage]
    return {
        (right - len(row) + 1 + x, top + y)
        for y, row in enumerate(rows)
        for x, cell in enumerate(row)
        if cell == "#"
    }


def walk():
    """Yields the left edge of the chomper and the pixels of chomper, letters and puff, frame by frame.
        The chomper walks in from beyond the left edge and out at the right one, a column per frame.
        The walk starts and ends a bit further out, so that it fills whole messages.
    """
    padding = -(WIDTH + DIAMETER + 1) % FRAMES_PER_MESSAGE
    start = -DIAMETER - padding // 2
    food = text_pixels(MEAL)
    puffs = []
    first_puff = None
    for i, left in enumerate(range(start, start + WIDTH + DIAMETER + 1 + padding)):
        body = chomper_pixels(left, BITE[i % len(BITE)])
        # Whatever the jaws touched is bitten off, and what passed the throat is swallowed.
        food = {(x, y) for x, y in food - body if x > left + RADIUS}
        if not food and first_puff is None:
            first_puff = i
        if first_puff is not None and len(puffs) < PUFF_COUNT and (i - first_puff) % PUFF_INTERVAL == 0:
            puffs.append((i, left - 1))
        puff = set().union(*(puff_pixels(i - frame, right) for frame, right in puffs))
        yield left, body, food, puff


def frames():
    return [body | food | puff for _, body, food, puff in walk()] + [text_pixels(VERDICT)] * VERDICT_FRAMES
