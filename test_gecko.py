import pytest

import gecko
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(gecko.frames())
    assert count == gecko.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_stays_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in gecko.frames() for x, y in frame)


def test_is_the_same_on_every_run():
    assert gecko.frames() == gecko.frames()


def test_all_rows_of_the_gecko_have_one_length():
    assert {len(row) for row in gecko.BODY} == {gecko.GECKO_WIDTH}


def test_loop_closes_on_an_empty_display():
    assert gecko.frame(0) == gecko.frame(gecko.FRAMES - 1) == set()


def test_walks_in_stops_and_walks_out_without_a_jump():
    lefts = [gecko.gecko_left(number) for number in range(gecko.FRAMES)]
    assert {after - before for before, after in zip(lefts, lefts[1:])} == {0, gecko.STEP}
    assert set(lefts[gecko.ENTERED:gecko.LEAVING]) == {gecko.SPOT}


def test_fly_never_touches_the_gecko_before_it_is_caught():
    for number in range(gecko.FLY_COMES, gecko.SHOT + gecko.CAUGHT_AFTER):
        assert not gecko.fly_pixels(number) & gecko.gecko_pixels(number)


def test_tongue_reaches_the_fly_and_brings_it_back():
    caught = gecko.SHOT + gecko.CAUGHT_AFTER
    assert gecko.fly_position(gecko.SHOT - 1) == gecko.fly_position(caught)
    for number in range(caught, gecko.CHEWING):
        assert gecko.fly_position(number) in gecko.tongue_pixels(number)
    assert not gecko.fly_pixels(gecko.CHEWING) and not gecko.tongue_pixels(gecko.CHEWING)


def test_pupil_follows_the_fly():
    looks = [gecko.pupil(number) for number in range(gecko.FLY_COMES, gecko.SHOT)]
    assert {y for look in looks for _, y in look} == {gecko.EYE[1] - 1, gecko.EYE[1], gecko.EYE[1] + 1}


def test_chews_and_blinks_before_it_leaves():
    chewing = {frozenset(gecko.frame(number)) for number in range(gecko.CHEWING, gecko.CHEWED)}
    assert len(chewing) == 2
    assert all(gecko.CHEWED <= number < gecko.LEAVING for number in gecko.BLINKS)


@pytest.mark.parametrize("number", [-1, gecko.FRAMES])
def test_frame_outside_the_animation_is_rejected(number):
    with pytest.raises(ValueError):
        gecko.frame(number)
