import pytest

import champagne
from display import FRAMES_PER_MESSAGE, HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS


def test_frames_stay_on_the_display():
    assert all(0 <= x < COLUMNS and 0 <= y < ROWS for frame in champagne.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(champagne.frames())
    assert count == champagne.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert champagne.frames() == champagne.frames()


def test_bottle_is_shaken_harder_until_it_pops():
    sways = [champagne.sway(number) for number in range(champagne.FRAMES)]
    assert not any(sways[:champagne.TREMBLE]) and not any(sways[champagne.POP:])
    assert all(sways[champagne.SHAKE:champagne.POP])


def test_bottle_is_whole_wherever_it_is_shaken():
    size = sum(row.count("#") for row in champagne.BOTTLE)
    for number, frame in enumerate(champagne.frames()):
        bottle = champagne.sprite(champagne.BOTTLE, champagne.sway(number), champagne.BOTTLE_TOP)
        assert len(bottle) == size and bottle <= frame


def test_cork_flies_off_the_display_and_lands_on_the_bottle():
    tops = [champagne.cork_top(number) for number in range(champagne.FRAMES)]
    assert set(tops[:champagne.POP]) == {champagne.CORK_TOP} == set(tops[champagne.CORK_BACK:])
    assert min(tops) < -len(champagne.CORK)
    assert all(abs(a - b) <= champagne.CORK_SPEED for a, b in zip(tops, tops[1:]))


def test_foam_comes_after_the_pop_and_is_gone_at_the_end():
    shown = champagne.frames()
    assert champagne.foam_pixels(champagne.POP - 1) == set()
    assert len(shown[champagne.POP + 15]) > len(shown[0])
    assert shown[-1] == shown[0]


def test_frame_out_of_range_is_rejected():
    for number in (-1, champagne.FRAMES):
        with pytest.raises(ValueError):
            champagne.frame(number)
