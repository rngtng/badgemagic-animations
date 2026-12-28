# /// script
# requires-python = ">=3.10"
# dependencies = ["pillow"]
# ///
"""Renders the badge animation: a chomper that eats the letters instead of dots."""
import sys

from PIL import Image

WIDTH, HEIGHT = 44, 11
FRAME_MS = 250
STEP = 5
RADIUS = 5
# The badge stores whole bytes of columns, so the frame count has to keep WIDTH * frames divisible by 8.
FRAMES = 8

FONT = {
    "A": [".###.", "#...#", "#...#", "#####", "#...#", "#...#", "#...#"],
    "F": ["#####", "#....", "#....", "####.", "#....", "#....", "#...."],
    "D": ["####.", "#...#", "#...#", "#...#", "#...#", "#...#", "####."],
}
# One letter per open/close cycle of the mouth, so each one is swallowed in a single bite.
LETTERS = (("A", 15), ("F", 25), ("D", 35))
LETTER_TOP = 2


def letter_pixels():
    return {
        (left + x, LETTER_TOP + y)
        for char, left in LETTERS
        for y, row in enumerate(FONT[char])
        for x, cell in enumerate(row)
        if cell == "#"
    }


def chomper_pixels(left, mouth_open):
    cx, cy = left + RADIUS, RADIUS
    pixels = set()
    for y in range(HEIGHT):
        for x in range(left, left + 2 * RADIUS + 1):
            dx, dy = x - cx, y - cy
            if dx * dx + dy * dy > (RADIUS + 0.5) ** 2:
                continue
            in_mouth = dx >= 0 and abs(dy) <= dx if mouth_open else dy == 0 and dx >= 2
            is_eye = (dx, dy) == (0, -3)
            if not in_mouth and not is_eye:
                pixels.add((x, y))
    return pixels


def frames():
    food = letter_pixels()
    result = []
    for i in range(FRAMES):
        left, mouth_open = i * STEP, i % 2 == 1
        # Open jaws only swallow what is behind the throat, closed ones everything they cover.
        swallowed_up_to = left + (RADIUS - 1 if mouth_open else 2 * RADIUS)
        food = {(x, y) for x, y in food if x > swallowed_up_to}
        result.append(food | chomper_pixels(left, mouth_open))
    return result


def render(path):
    images = []
    for lit in frames():
        image = Image.new("1", (WIDTH, HEIGHT), 0)
        for x, y in lit:
            if x < WIDTH:
                image.putpixel((x, y), 1)
        images.append(image)
    images[0].save(path, save_all=True, append_images=images[1:], duration=FRAME_MS, loop=0)


if __name__ == "__main__":
    render(sys.argv[1])
