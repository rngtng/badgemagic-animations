"""The SUSE gecko walks in, watches a fly, catches it with its tongue, chews, blinks and walks on."""
from display import HEIGHT, WIDTH

PORTRAIT = False
FRAMES = 80

# The gecko without feet and pupil, its curled tail on the left and its head on the right.
BODY = (
    ".....#####.......",
    "....#######.###..",
    "..##############.",
    ".################",
    "###...###########",
    "##.###.##########",
    "##.#.#.##########",
    ".##.##...........",
    "..###............",
)
# Feet on the last two rows: both on the ground, or one of them lifted.
STAND = {(7, 7), (7, 8), (8, 8), (11, 7), (11, 8), (12, 8)}
STRIDE = (
    {(7, 7), (8, 7), (11, 7), (11, 8), (12, 8)},
    {(7, 7), (7, 8), (8, 8), (11, 7), (12, 7)},
)
# The middle of the eye, in which the pupil is the dark pixel.
EYE = (14, 4)
CLOSED = {(13, 4), (14, 4), (15, 4)}
# The open mouth while it chews: a dark gap and the jaw below it.
GAP = {(14, 6), (15, 6), (16, 6)}
JAW = {(13, 7), (14, 7), (15, 7), (16, 7)}

GECKO_WIDTH = len(BODY[0])
TOP = HEIGHT - len(BODY)
STEP = 2
SPOT = 6
START = SPOT - STEP * 12
ENTERED = (SPOT - START) // STEP
TONGUE_LEFT = SPOT + GECKO_WIDTH
TONGUE_ROW = TOP + 6

# Where the body of the fly is, frame by frame. It ends up hovering right in front of the mouth.
FLY_COMES = 15
FLIGHT = (
    (45, 3), (43, 2), (41, 2), (39, 3), (37, 4), (35, 4), (33, 3), (31, 2), (30, 2), (31, 3),
    (33, 4), (35, 5), (37, 6), (38, 7), (38, 8), (37, 8), (37, 8), (37, 8), (37, 8),
)
WINGS = (
    {(-1, -1), (1, -1)},
    {(-1, 0), (1, 0)},
)
# Column of the tip of the tongue, frame by frame: out to the fly, and back with it.
TONGUE = (27, 32, 37, 37, 32, 27)
CAUGHT_AFTER = 2
SHOT = FLY_COMES + len(FLIGHT)
CHEWING = SHOT + len(TONGUE)
CHEWED = CHEWING + 10
BLINKS = (CHEWED + 3, CHEWED + 6)
LEAVING = 60


def gecko_left(number):
    """Column of the tip of the tail."""
    if number < ENTERED:
        return START + STEP * number
    return SPOT + STEP * max(0, number - LEAVING + 1)


def fly_position(number):
    """Where the body of the fly is, or None while there is no fly to be seen."""
    if FLY_COMES <= number < SHOT:
        return FLIGHT[number - FLY_COMES]
    if SHOT <= number < CHEWING:
        shot = number - SHOT
        return (TONGUE[max(shot, CAUGHT_AFTER)], TONGUE_ROW)
    return None


def fly_pixels(number):
    position = fly_position(number)
    if position is None:
        return set()
    x, y = position
    return {(x, y)} | {(x + dx, y + dy) for dx, dy in WINGS[number % 2]}


def tongue_pixels(number):
    if not SHOT <= number < CHEWING:
        return set()
    return {(x, TONGUE_ROW) for x in range(TONGUE_LEFT, TONGUE[number - SHOT] + 1)}


def pupil(number):
    """The dark pixels of the eye. It follows the fly."""
    if number in BLINKS:
        return CLOSED
    position = fly_position(number)
    if position is None:
        return {EYE}
    height = position[1] - TOP - EYE[1]
    return {(EYE[0] + 1, EYE[1] + (height > 1) - (height < -1))}


def gecko_pixels(number):
    pixels = {(x, y) for y, row in enumerate(BODY) for x, cell in enumerate(row) if cell == "#"}
    walking = number < ENTERED or number >= LEAVING
    pixels |= STRIDE[number % 2] if walking else STAND
    if CHEWING <= number < CHEWED and (number - CHEWING) // 2 % 2 == 0:
        pixels = pixels - GAP | JAW
    left = gecko_left(number)
    return {(left + x, TOP + y) for x, y in pixels - pupil(number)}


def frame(number):
    if not 0 <= number < FRAMES:
        raise ValueError("frame %r is not one of the %d frames" % (number, FRAMES))
    lit = gecko_pixels(number) | tongue_pixels(number) | fly_pixels(number)
    return {(x, y) for x, y in lit if 0 <= x < WIDTH}


def frames():
    return [frame(number) for number in range(FRAMES)]
