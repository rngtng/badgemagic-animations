import pig
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH


def test_frames_stay_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in pig.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(pig.frames())
    assert count == pig.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert pig.frames() == pig.frames()


def test_pig_never_steps_back_or_jumps_ahead():
    lefts = [pig.pig_left(number) for number in range(pig.FRAMES)]
    assert all(0 <= b - a <= pig.BITE for a, b in zip(lefts, lefts[1:]))


def test_pig_keeps_a_dark_column_to_the_clover():
    for number in range(pig.EATEN):
        clover = pig.clover_pixels(number)
        assert clover
        assert max(x for x, _ in pig.pig_pixels(number)) + 1 < min(x for x, _ in clover) or number < pig.GROWN


def test_clover_grows_and_is_eaten_bite_by_bite():
    sizes = [len(pig.clover_pixels(number)) for number in range(pig.EATEN + 1)]
    assert sizes[:pig.GROWN] == sorted(sizes[:pig.GROWN])
    assert sizes[pig.ARRIVE:] == sorted(sizes[pig.ARRIVE:], reverse=True)
    assert sizes[-1] == 0


def test_pig_hops_on_the_display_and_lands_again():
    assert max(pig.HOPS) <= pig.PIG_TOP and pig.HOPS[-1] == 0


def test_heart_shows_only_while_the_pig_hops_and_does_not_touch_it():
    for number in range(pig.FRAMES):
        heart = pig.heart_pixels(number)
        assert bool(heart) == (pig.EATEN <= number < pig.LEAVE)
        assert not {(x + 1, y) for x, y in heart} & pig.pig_pixels(number)


def test_display_is_empty_when_the_loop_starts_over():
    assert pig.frames()[-1] == set()
