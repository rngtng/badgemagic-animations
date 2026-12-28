"""The progress bar everybody knows: it races to 99 %, hangs there and drops back to where it started."""
from display import FRAMES_PER_MESSAGE, HEIGHT, WIDTH

PORTRAIT = False
FRAMES = 6 * FRAMES_PER_MESSAGE
START = 12
STUCK = 99
# The start is held for a moment, as the drop is only funny if the low number can be read.
HOLD_FRAMES = 4
RACE_FRAMES = 16
HANG_FRAMES = FRAMES - HOLD_FRAMES - RACE_FRAMES
# Frames of the hang in which the bar twitches. They get closer, so hope builds up right before the drop.
TWITCHES = (9, 10, 19, 20, 27, 28, 32, 33, 36, 37, 39)

# The bar leaves just enough room for a percentage of two digits, the only ones the run shows.
BAR_WIDTH = 27
# Frame and one dark pixel, so that the frame stays visible around a full bar.
BAR_PADDING = 2
FILL_LEFT = BAR_PADDING
FILL_WIDTH = BAR_WIDTH - 2 * BAR_PADDING
FILL_ROWS = range(BAR_PADDING, HEIGHT - BAR_PADDING)
TWITCH_ROWS = range(HEIGHT // 2 - 1, HEIGHT // 2 + 2)

FONT = {
    "0": [".##.", "#..#", "#..#", "#..#", "#..#", "#..#", ".##."],
    "1": ["..#.", ".##.", "..#.", "..#.", "..#.", "..#.", ".###"],
    "2": [".##.", "#..#", "...#", "..#.", ".#..", "#...", "####"],
    "3": ["###.", "...#", "...#", ".##.", "...#", "...#", "###."],
    "4": ["#..#", "#..#", "#..#", "####", "...#", "...#", "...#"],
    "5": ["####", "#...", "###.", "...#", "...#", "#..#", ".##."],
    "6": [".##.", "#...", "#...", "###.", "#..#", "#..#", ".##."],
    "7": ["####", "...#", "..#.", "..#.", ".#..", ".#..", ".#.."],
    "8": [".##.", "#..#", "#..#", ".##.", "#..#", "#..#", ".##."],
    "9": [".##.", "#..#", "#..#", ".###", "...#", "...#", ".##."],
    "%": ["##..#", "##.#.", "...#.", "..#..", ".#...", ".#.##", "#..##"],
}
TEXT_TOP = 2
LETTER_GAP = 1


def filled_columns(percent):
    if not 0 <= percent <= 100:
        raise ValueError("percent has to be between 0 and 100, not %r" % (percent,))
    return percent * FILL_WIDTH // 100


def bar_pixels(percent, twitch=False):
    """The framed bar. A twitch is a stub in the first empty column, as if the bar tried to get on.
        It is never a whole column, so the bar stays as long as the percentage says.
    """
    filled = filled_columns(percent)
    corners = {(x, y) for x in (0, BAR_WIDTH - 1) for y in (0, HEIGHT - 1)}
    frame = {(x, y) for x in range(BAR_WIDTH) for y in (0, HEIGHT - 1)}
    frame |= {(x, y) for x in (0, BAR_WIDTH - 1) for y in range(HEIGHT)}
    fill = {(FILL_LEFT + x, y) for x in range(filled) for y in FILL_ROWS}
    stub = {(FILL_LEFT + filled, y) for y in TWITCH_ROWS} if twitch and filled < FILL_WIDTH else set()
    return frame - corners | fill | stub


def text_pixels(percent):
    """The percentage at the right edge of the display."""
    filled_columns(percent)
    text = "%d%%" % percent
    left = WIDTH - sum(len(FONT[char][0]) for char in text) - LETTER_GAP * (len(text) - 1)
    pixels = set()
    for char in text:
        pixels |= {
            (left + x, TEXT_TOP + y)
            for y, row in enumerate(FONT[char])
            for x, cell in enumerate(row)
            if cell == "#"
        }
        left += len(FONT[char][0]) + LETTER_GAP
    return pixels


def percents():
    """The percentage of every frame. The race slows down, so the last steps already hurt."""
    span = STUCK - START
    race = [
        START + span * (RACE_FRAMES ** 2 - (RACE_FRAMES - step) ** 2) // RACE_FRAMES ** 2
        for step in range(1, RACE_FRAMES + 1)
    ]
    return [START] * HOLD_FRAMES + race + [STUCK] * HANG_FRAMES


def frames():
    hang = FRAMES - HANG_FRAMES
    return [
        bar_pixels(percent, number - hang in TWITCHES) | text_pixels(percent)
        for number, percent in enumerate(percents())
    ]
