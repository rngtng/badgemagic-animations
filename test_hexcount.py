from itertools import combinations

import pytest

import hexcount
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH

ALL_NUMBERS = range(1 << hexcount.BITS)
DIGIT_WIDTH = len(hexcount.FONT["0"][0])
# Glyphs that differ in fewer pixels than this are mixed up on a display this small.
MIN_GLYPH_DIFFERENCE = 3


def cell(frame, left, width):
    """What a frame shows in the given columns, moved to the left edge."""
    return frozenset((x - left, y) for x, y in frame if left <= x < left + width)


def shown_number(frame):
    """The number that the hex text of a frame reads as."""
    glyphs = {
        frozenset(hexcount.picture(hexcount.FONT[char], 0, hexcount.TEXT_TOP)): value
        for value, char in enumerate(hexcount.HEX)
    }
    left = sum(len(hexcount.FONT[char][0]) + hexcount.LETTER_GAP for char in hexcount.PREFIX)
    number = 0
    for _ in range(hexcount.DIGITS):
        number = number * len(hexcount.HEX) + glyphs[cell(frame, left, DIGIT_WIDTH)]
        left += DIGIT_WIDTH + hexcount.LETTER_GAP
    return number


def lit_number(frame):
    """The number that the binary lights of a frame add up to."""
    states = {
        frozenset(hexcount.picture(rows, 0, hexcount.LIGHT_TOP)): bit
        for bit, rows in enumerate((hexcount.LIGHT_OFF, hexcount.LIGHT_ON))
    }
    number = 0
    for position in range(hexcount.BITS):
        number = number * 2 + states[cell(frame, hexcount.light_left(position), hexcount.LIGHT_WIDTH)]
    return number


def test_is_made_for_a_badge_lying_flat():
    assert hexcount.PORTRAIT is False


def test_frames_stay_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in hexcount.frames() for x, y in frame)


def test_every_number_stays_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for number in ALL_NUMBERS for x, y in hexcount.frame(number))


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(hexcount.frames())
    assert 0 < count <= MAX_FRAMES
    assert count % FRAMES_PER_MESSAGE == 0


def test_is_the_same_on_every_run():
    assert hexcount.frames() == hexcount.frames()


def test_counts_up_from_zero_and_holds_every_number_equally_long():
    numbers = [shown_number(frame) for frame in hexcount.frames()]
    assert numbers == [number for number in range(hexcount.NUMBERS) for _ in range(hexcount.FRAMES_PER_NUMBER)]


def test_lights_of_every_frame_decode_to_the_number_its_text_shows():
    for frame in hexcount.frames():
        assert lit_number(frame) == shown_number(frame)


def test_text_and_lights_agree_for_every_number():
    for number in ALL_NUMBERS:
        frame = hexcount.frame(number)
        assert shown_number(frame) == lit_number(frame) == number


def test_text_matches_the_usual_notation():
    for number in ALL_NUMBERS:
        assert hexcount.text(number).lower() == "0x%0*x" % (hexcount.DIGITS, number)


def test_smallest_and_largest_number():
    assert hexcount.text(0) == "0x00"
    assert hexcount.text(ALL_NUMBERS[-1]) == "0xFF"
    assert lit_number(hexcount.frame(0)) == 0
    assert lit_number(hexcount.frame(ALL_NUMBERS[-1])) == ALL_NUMBERS[-1]


def test_count_fits_the_digits():
    assert 1 < hexcount.NUMBERS <= len(ALL_NUMBERS)


def test_all_hex_digits_have_a_glyph_of_the_same_size():
    assert len(set(hexcount.HEX)) == 16
    for char in hexcount.HEX:
        assert [len(row) for row in hexcount.FONT[char]] == [DIGIT_WIDTH] * len(hexcount.FONT["0"])


def test_glyphs_are_distinct():
    pixels = {char: hexcount.picture(rows, 0, 0) for char, rows in hexcount.FONT.items()}
    for a, b in combinations(hexcount.HEX, 2):
        assert len(pixels[a] ^ pixels[b]) >= MIN_GLYPH_DIFFERENCE, (a, b)


def test_text_and_lights_do_not_overlap_or_touch():
    for number in ALL_NUMBERS:
        text, lights = hexcount.text_pixels(number), hexcount.light_pixels(number)
        assert not text & lights
        assert max(x for x, _ in text) + 1 < min(x for x, _ in lights)


def test_lights_do_not_touch_each_other():
    lefts = [hexcount.light_left(position) for position in range(hexcount.BITS)]
    assert all(b - a > hexcount.LIGHT_WIDTH for a, b in zip(lefts, lefts[1:]))
    assert lefts[-1] + hexcount.LIGHT_WIDTH == WIDTH


def test_unlit_light_still_marks_its_place():
    off = hexcount.picture(hexcount.LIGHT_OFF, 0, 0)
    assert off and off < hexcount.picture(hexcount.LIGHT_ON, 0, 0)
    columns = {x for x, _ in hexcount.light_pixels(0)}
    for position in range(hexcount.BITS):
        assert hexcount.light_left(position) in columns


def test_highest_bit_is_the_leftmost_light():
    top_bit = 1 << (hexcount.BITS - 1)
    lit = hexcount.light_pixels(top_bit) - hexcount.light_pixels(0)
    assert {x for x, _ in lit} == set(range(hexcount.LIGHTS_LEFT, hexcount.LIGHTS_LEFT + hexcount.LIGHT_WIDTH))


@pytest.mark.parametrize("number", [-1, len(ALL_NUMBERS), 10 ** 6])
@pytest.mark.parametrize("draw", [hexcount.text, hexcount.text_pixels, hexcount.light_pixels, hexcount.frame])
def test_number_that_does_not_fit_is_rejected(draw, number):
    with pytest.raises(ValueError):
        draw(number)


@pytest.mark.parametrize("number", [1.5, "1", None])
@pytest.mark.parametrize("draw", [hexcount.text_pixels, hexcount.light_pixels])
def test_number_that_is_not_whole_is_rejected(draw, number):
    with pytest.raises(TypeError):
        draw(number)
