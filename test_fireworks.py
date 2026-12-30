import fireworks
from display import FRAMES_PER_MESSAGE, HEIGHT as COLUMNS, MAX_FRAMES, WIDTH as ROWS


def test_frames_stay_on_the_display():
    assert all(0 <= x < COLUMNS and 0 <= y < ROWS for frame in fireworks.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(fireworks.frames())
    assert count == fireworks.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert fireworks.frames() == fireworks.frames()


def test_every_rocket_climbs_to_its_burst():
    for _, column, top, *_ in fireworks.SHELLS:
        heads = [min(y for _, y in fireworks.climb_pixels(age, column, top)) for age in range(fireworks.CLIMB_FRAMES)]
        assert heads == sorted(heads, reverse=True)
        assert heads[-1] == top


def test_burst_spreads_and_goes_out():
    for shell in fireworks.SHELLS:
        widths = [max(x for x, _ in lit) - min(x for x, _ in lit)
                  for lit in (fireworks.burst_pixels(age, shell) for age in range(4))]
        assert widths == sorted(widths) and widths[-1] > widths[0]
        assert fireworks.burst_pixels(fireworks.LIFE[1], shell) == set()


def test_every_shell_is_over_before_it_starts_again():
    assert fireworks.CLIMB_FRAMES + fireworks.LIFE[1] <= fireworks.FRAMES


def test_display_is_never_dark():
    assert all(fireworks.frames())
