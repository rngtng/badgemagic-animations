import countdown
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH


def test_frames_stay_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in countdown.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(countdown.frames())
    assert count == countdown.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert countdown.frames() == countdown.frames()


def test_counts_down_in_even_steps():
    shown = countdown.frames()
    for i, value in enumerate(range(countdown.COUNT_FROM, 0, -1)):
        start = i * countdown.FRAMES_PER_NUMBER
        number = countdown.text_pixels(str(value))
        lit = [len(frame - number) for frame in shown[start:start + countdown.FRAMES_PER_NUMBER]]
        assert all(number <= frame for frame in shown[start:start + countdown.FRAMES_PER_NUMBER])
        # The bars burn down to nothing.
        assert lit == sorted(set(lit), reverse=True) and lit[-1] == 0


def test_bars_do_not_touch_the_number():
    for value in range(1, countdown.COUNT_FROM + 1):
        number = countdown.text_pixels(str(value))
        assert not {(x + dx, y) for x, y in number for dx in (-1, 0, 1)} & countdown.bar_pixels(0)


def test_year_follows_the_flash_and_can_be_read():
    shown = countdown.frames()
    flash = countdown.COUNT_FROM * countdown.FRAMES_PER_NUMBER
    year = countdown.text_pixels(countdown.YEAR)
    assert len(shown[flash]) == WIDTH * HEIGHT
    held = shown[flash + countdown.FLASH_FRAMES + countdown.INVERTED_FRAMES:-countdown.FADE_OUT]
    assert len(held) >= 20 and all(year <= frame for frame in held)


def test_year_is_gone_before_the_count_starts_again():
    assert countdown.frames()[-1] == set()


def test_digits_have_the_same_size_and_differ():
    for rows in countdown.FONT.values():
        assert len(rows) == countdown.DIGIT_HEIGHT
        assert {len(row) for row in rows} == {countdown.DIGIT_WIDTH}
    assert sorted(countdown.FONT) == list("0123456789")
    assert len({tuple(rows) for rows in countdown.FONT.values()}) == 10
