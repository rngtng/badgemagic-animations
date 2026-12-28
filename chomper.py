# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Renders the badge animation: a chomper that eats the letters instead of dots."""
import sys

from PIL import Image

WIDTH, HEIGHT = 44, 11
FRAME_MS = 133
RADIUS = 5
DIAMETER = 2 * RADIUS + 1
# How far the jaws are open in the frames of one bite, as the slope of the jaw line. 0 is shut.
BITE = (0, 0.4, 0.8, 1.2, 0.8, 0.4)

FONT = {
    "A": [".####.", "######", "##..##", "##..##", "######", "######", "##..##", "##..##", "##..##"],
    "F": ["######", "######", "##....", "##....", "#####.", "#####.", "##....", "##....", "##...."],
    "D": ["#####.", "######", "##..##", "##..##", "##..##", "##..##", "##..##", "######", "#####."],
}
LETTERS = (("A", 10), ("F", 19), ("D", 28))
LETTER_TOP = 1


def letter_pixels():
    return {
        (left + x, LETTER_TOP + y)
        for char, left in LETTERS
        for y, row in enumerate(FONT[char])
        for x, cell in enumerate(row)
        if cell == "#"
    }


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


def frames():
    """The chomper walks in from beyond the left edge and out at the right one, a column per frame."""
    food = letter_pixels()
    result = []
    for i, left in enumerate(range(-DIAMETER, WIDTH + 1)):
        body = chomper_pixels(left, BITE[i % len(BITE)])
        # Whatever the jaws touched is bitten off, and what passed the throat is swallowed.
        food = {(x, y) for x, y in food - body if x > left + RADIUS}
        result.append(food | body)
    return result


def render(path):
    images = []
    for lit in frames():
        image = Image.new("1", (WIDTH, HEIGHT), 0)
        for x, y in lit:
            if 0 <= x < WIDTH:
                image.putpixel((x, y), 1)
        images.append(image)
    images[0].save(path, save_all=True, append_images=images[1:], duration=FRAME_MS, loop=0)


if __name__ == "__main__":
    render(sys.argv[1])
