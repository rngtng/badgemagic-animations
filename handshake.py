"""A TCP connection as a cartoon: the three-way handshake, a segment that is dropped on the way,
    its retransmit, and a reset, so that the loop can open a fresh connection.
"""
from dataclasses import dataclass

from display import FRAMES_PER_MESSAGE, HEIGHT, WIDTH

PORTRAIT = False
SCENE_FRAMES = FRAMES_PER_MESSAGE

FONT = {
    "S": [".##", "#..", ".#.", "..#", "##."],
    "Y": ["#.#", "#.#", ".#.", ".#.", ".#."],
    "N": ["#..#", "##.#", "#.##", "#..#", "#..#"],
    "A": [".#.", "#.#", "###", "#.#", "#.#"],
    "C": [".##", "#..", "#..", "#..", ".##"],
    "K": ["#.#", "#.#", "##.", "#.#", "#.#"],
    "D": ["##.", "#.#", "#.#", "#.#", "##."],
    "T": ["###", ".#.", ".#.", ".#.", ".#."],
    "R": ["##.", "#.#", "##.", "#.#", "#.#"],
    "O": [".#.", "#.#", "#.#", "#.#", ".#."],
    "+": ["...", ".#.", "###", ".#.", "..."],
    ".": [".", ".", ".", ".", "#"],
}
LETTER_GAP = 1
LABEL_TOP = 0

HOST_WIDTH = 6
HOST_TOP = 1
CLIENT = ["######", "#....#", "#....#", "#....#", "#....#", "######", "..##..", "..##..", "######"]
SERVER = ["######", "#....#", "#.##.#", "#....#", "######", "#....#", "#.##.#", "#....#", "######"]

# Drawn on their way to the server. On the way back they are mirrored.
PACKETS = {
    "flag": ["..#..", "...#.", "#####", "...#.", "..#.."],
    "data": ["######", "##..##", "#.##.#", "#....#", "######"],
    "reset": ["#...#", ".#.#.", "..#..", ".#.#.", "#...#"],
}
PACKET_TOP = 6
# A packet starts a column away from its sender and ends halfway inside the receiver.
PACKET_START = HOST_WIDTH + 1
SPEED = 3
# Step after which the lost packet falls instead of flying on. That is the middle of the wire.
DROP_STEP = 4


@dataclass(frozen=True)
class Scene:
    label: str
    packet: str = "flag"
    to_server: bool = True
    lost: bool = False


SCENES = (
    Scene("SYN"),
    Scene("SYN+ACK", to_server=False),
    Scene("ACK"),
    Scene("DATA", "data", lost=True),
    Scene("RTO...", None),
    Scene("DATA", "data"),
    Scene("ACK", to_server=False),
    # A polite close takes four segments. A reset takes one, and the loop has to start without a connection.
    Scene("RST", "reset"),
)


def sprite(rows, left, top):
    return {(left + x, top + y) for y, row in enumerate(rows) for x, cell in enumerate(row) if cell == "#"}


def check_step(step):
    if step not in range(SCENE_FRAMES):
        raise ValueError("step has to be in 0..%d, not %r" % (SCENE_FRAMES - 1, step))


def text_width(text):
    return sum(len(FONT[char][0]) for char in text) + LETTER_GAP * (len(text) - 1)


def text_pixels(text, left):
    pixels = set()
    for char in text:
        pixels |= sprite(FONT[char], left, LABEL_TOP)
        left += len(FONT[char][0]) + LETTER_GAP
    return pixels


def label_pixels(label, step):
    """The label in the middle of the display. Its trailing dots show up one after the other, as time passes."""
    check_step(step)
    word = label.rstrip(".")
    dots = (len(label) - len(word) + 1) * step // SCENE_FRAMES
    # Centered as if all dots were there, so that the word does not shift when one is added.
    return text_pixels(word + "." * dots, (WIDTH - text_width(label)) // 2)


def host_pixels():
    return sprite(CLIENT, 0, HOST_TOP) | sprite(SERVER, WIDTH - HOST_WIDTH, HOST_TOP)


def packet_pixels(scene, step):
    """The part of the packet that is on the wire between the hosts."""
    check_step(step)
    if scene.packet is None:
        return set()
    flown = min(step, DROP_STEP) if scene.lost else step
    fallen = step - flown
    pixels = sprite(PACKETS[scene.packet], PACKET_START + SPEED * flown + fallen, PACKET_TOP + fallen)
    if not scene.to_server:
        pixels = {(WIDTH - 1 - x, y) for x, y in pixels}
    return {(x, y) for x, y in pixels if HOST_WIDTH <= x < WIDTH - HOST_WIDTH and y < HEIGHT}


def walk():
    """Yields scene, label and packet, frame by frame."""
    for scene in SCENES:
        for step in range(SCENE_FRAMES):
            yield scene, label_pixels(scene.label, step), packet_pixels(scene, step)


def frames():
    hosts = host_pixels()
    return [hosts | label | packet for _, label, packet in walk()]
