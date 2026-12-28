import pytest

import loading
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH

FILL_COLUMNS = range(loading.FILL_LEFT, loading.FILL_LEFT + loading.FILL_WIDTH)


def shown(frame):
    """The percentage a frame shows, read from the pixels beside the bar."""
    text = {(x, y) for x, y in frame if x >= loading.BAR_WIDTH}
    (percent,) = [percent for percent in range(100) if loading.text_pixels(percent) == text]
    return percent


def full_columns(frame):
    return [x for x in FILL_COLUMNS if all((x, y) in frame for y in loading.FILL_ROWS)]


def test_frames_stay_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in loading.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(loading.frames())
    assert count == loading.FRAMES == len(loading.percents())
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert loading.frames() == loading.frames()


def test_every_frame_shows_its_percentage():
    assert [shown(frame) for frame in loading.frames()] == loading.percents()


def test_bar_is_as_long_as_the_percentage_shown():
    for frame in loading.frames():
        length = shown(frame) * loading.FILL_WIDTH // 100
        assert full_columns(frame) == list(FILL_COLUMNS[:length])


def test_percentage_never_reaches_100():
    assert max(loading.percents()) == loading.STUCK == 99
    assert all(len(full_columns(frame)) < loading.FILL_WIDTH for frame in loading.frames())


def test_starts_low_and_holds_it_long_enough_to_be_read():
    percents = loading.percents()
    assert percents[:loading.HOLD_FRAMES] == [loading.START] * loading.HOLD_FRAMES
    assert percents[loading.HOLD_FRAMES] > loading.START


def test_race_starts_quickly_and_slows_down():
    race = loading.percents()[loading.HOLD_FRAMES - 1:loading.HOLD_FRAMES + loading.RACE_FRAMES]
    steps = [b - a for a, b in zip(race, race[1:])]
    assert race[-1] == loading.STUCK
    assert all(step > 0 for step in steps)
    # Whole percentages make a step up to one bigger than the one before it.
    assert all(later <= earlier + 1 for earlier, later in zip(steps, steps[1:]))
    assert steps[0] >= 5 * steps[-1]


def test_hangs_at_99_for_most_of_the_run_and_much_longer_than_the_race():
    percents = loading.percents()
    hang = percents[-loading.HANG_FRAMES:]
    assert hang == [loading.STUCK] * loading.HANG_FRAMES
    assert len(hang) >= len(percents) / 2 and len(hang) >= 2 * loading.RACE_FRAMES


def test_drops_from_the_hang_straight_back_to_the_start():
    frames = loading.frames()
    assert shown(frames[-1]) == loading.STUCK and shown(frames[0]) == loading.START


def test_bar_twitches_only_while_it_hangs():
    frames = loading.frames()
    hang = loading.FRAMES - loading.HANG_FRAMES
    calm = loading.bar_pixels(loading.STUCK) | loading.text_pixels(loading.STUCK)
    twitching = [number - hang for number, frame in enumerate(frames) if number >= hang and frame != calm]
    assert twitching == list(loading.TWITCHES)
    assert all(frame == loading.bar_pixels(shown(frame)) | loading.text_pixels(shown(frame))
               for frame in frames[:hang])


def test_twitch_is_a_stub_in_the_first_empty_column():
    for percent in (0, loading.START, loading.STUCK):
        stub = loading.bar_pixels(percent, twitch=True) - loading.bar_pixels(percent)
        assert {x for x, _ in stub} == {loading.FILL_LEFT + loading.filled_columns(percent)}
        assert 0 < len(stub) < len(loading.FILL_ROWS)


def test_full_bar_has_no_room_to_twitch():
    assert loading.bar_pixels(100, twitch=True) == loading.bar_pixels(100)


def test_bar_is_empty_at_0_and_full_at_100():
    assert full_columns(loading.bar_pixels(0)) == []
    assert full_columns(loading.bar_pixels(100)) == list(FILL_COLUMNS)


def test_frame_stays_visible_around_a_full_bar():
    frame = loading.bar_pixels(0)
    fill = loading.bar_pixels(100) - frame
    assert all((x + dx, y + dy) not in frame for x, y in fill for dx in (-1, 0, 1) for dy in (-1, 0, 1))


@pytest.mark.parametrize("percent", range(100))
def test_percentage_keeps_a_dark_column_to_the_bar(percent):
    columns = [x for x, _ in loading.text_pixels(percent)]
    assert loading.BAR_WIDTH < min(columns) and max(columns) == WIDTH - 1


def test_percentage_of_two_digits_uses_all_the_room_beside_the_bar():
    assert min(x for x, _ in loading.text_pixels(88)) == loading.BAR_WIDTH + 2


def test_every_percentage_stays_on_the_display():
    for percent in range(101):
        assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for x, y in loading.text_pixels(percent))


def test_glyphs_are_big_enough_to_read_and_differ():
    for char, rows in loading.FONT.items():
        assert len(rows) == 7 and {len(row) for row in rows} == {5 if char == "%" else 4}
        assert loading.TEXT_TOP + len(rows) <= HEIGHT
    pictures = [tuple(rows) for rows in loading.FONT.values()]
    assert len(set(pictures)) == len(pictures) == 11


@pytest.mark.parametrize("helper", [loading.filled_columns, loading.bar_pixels, loading.text_pixels])
@pytest.mark.parametrize("percent", [-1, 101, 1000])
def test_percentage_outside_0_to_100_is_rejected(helper, percent):
    with pytest.raises(ValueError, match="between 0 and 100"):
        helper(percent)


@pytest.mark.parametrize("helper", [loading.filled_columns, loading.bar_pixels, loading.text_pixels])
def test_percentage_that_is_not_a_number_is_rejected(helper):
    with pytest.raises(TypeError):
        helper("99")
