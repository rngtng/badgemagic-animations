"""Oscilloscope trace: a wave runs across the display and morphs from sine to square to sawtooth and back."""
import math

from display import HEIGHT, MAX_FRAMES, WIDTH

PORTRAIT = False
FRAMES = MAX_FRAMES
# Columns of one cycle. It has to divide the columns the wave travels in one run, or the loop jumps.
PERIOD = 20
COLUMNS_PER_FRAME = 1
# Where in a column the signal is taken, as a share of the column. On its edge the sawtooth lies exactly
# between two rows, and rounding noise would make its staircase uneven.
SAMPLE_OFFSET = 0.25
# Share of its time a waveform is shown pure, before it morphs into the next one.
HOLD = 0.6
CENTER = HEIGHT // 2
AMPLITUDE = HEIGHT // 2


def sine(phase):
    return math.sin(2 * math.pi * phase)


def square(phase):
    return 1.0 if phase % 1 < 0.5 else -1.0


def sawtooth(phase):
    # Shifted by half a cycle, so that it rises through zero where sine and square do. Without that
    # the wave would slide sideways during the morph.
    return 2 * ((phase + 0.5) % 1) - 1


WAVES = (sine, square, sawtooth)


def level(phase, number):
    """The signal of a frame at a phase counted in cycles, from -1 at the bottom to 1 at the top."""
    # Whole numbers up to here, so that a run later the very same levels come out.
    index, rest = divmod(number * len(WAVES), FRAMES)
    mix = max(0.0, (rest / FRAMES - HOLD) / (1 - HOLD))
    current, following = (WAVES[i % len(WAVES)](phase) for i in (index, index + 1))
    return current + mix * (following - current)


def row(value):
    if not -1 <= value <= 1:
        raise ValueError("level %r is beyond the display, it has to be between -1 and 1" % (value,))
    return CENTER - math.floor(AMPLITUDE * value + 0.5)


def frame(number):
    def trace(x):
        return row(level(((x + number * COLUMNS_PER_FRAME) % PERIOD + SAMPLE_OFFSET) / PERIOD, number))

    lit = set()
    for x in range(WIDTH):
        before, here = trace(x - 1), trace(x)
        # A column draws the way from its left neighbour to its own level, as the beam of a scope does.
        nearest = before + (here > before) - (here < before)
        lit |= {(x, y) for y in range(min(nearest, here), max(nearest, here) + 1)}
    return lit


def frames():
    return [frame(number) for number in range(FRAMES)]
