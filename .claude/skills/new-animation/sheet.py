"""Draws an animation as it is worn: all frames on one numbered sheet, and as a GIF at the badge's pace."""
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))

import render  # noqa: E402
from display import HEIGHT, SPEED_FPS, WIDTH  # noqa: E402

DOT = 6
GAP = 14
SPEED = 7
LIT, DARK, BACK, TEXT = (255, 60, 40), (45, 45, 45), (0, 0, 0), (200, 200, 200)


def picture(frame, columns, rows):
    image = Image.new("RGB", (columns * DOT, rows * DOT), BACK)
    draw = ImageDraw.Draw(image)
    for x in range(columns):
        for y in range(rows):
            box = (x * DOT, y * DOT, x * DOT + DOT - 2, y * DOT + DOT - 2)
            draw.rectangle(box, fill=LIT if (x, y) in frame else DARK)
    return image


def main(name):
    if name not in render.ANIMATIONS:
        sys.exit("No animation %r in render.py" % name)
    animation = render.ANIMATIONS[name]
    columns, rows = (HEIGHT, WIDTH) if animation.PORTRAIT else (WIDTH, HEIGHT)
    pictures = [picture(frame, columns, rows) for frame in animation.frames()]
    across = 16 if animation.PORTRAIT else 5
    width, height = columns * DOT + GAP, rows * DOT + GAP
    sheet = Image.new("RGB", (across * width, -(-len(pictures) // across) * height), BACK)
    draw = ImageDraw.Draw(sheet)
    for number, image in enumerate(pictures):
        left, top = number % across * width, number // across * height
        draw.text((left, top), str(number), fill=TEXT)
        sheet.paste(image, (left, top + GAP))
    build = ROOT / "build"
    build.mkdir(exist_ok=True)
    sheet.save(build / (name + ".png"))
    pictures[0].save(build / (name + ".gif"), save_all=True, append_images=pictures[1:],
                     duration=round(1000 / SPEED_FPS[SPEED - 1]), loop=0)
    print("build/%s.png build/%s.gif" % (name, name))


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("Usage: sheet.py <animation>")
    main(sys.argv[1])
