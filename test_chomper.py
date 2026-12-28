import pytest
from PIL import Image

import chomper


def on_display(pixels):
    return {(x, y) for x, y in pixels if 0 <= x < chomper.WIDTH}


def test_first_frame_shows_only_the_letters():
    assert on_display(chomper.frames()[0]) == chomper.text_pixels(chomper.MEAL)


def test_display_is_empty_when_the_chomper_has_left():
    *_, (_, body, food, puff) = chomper.walk()
    assert on_display(body | food | puff) == set()


def test_verdict_closes_the_animation():
    verdict = chomper.text_pixels(chomper.VERDICT)
    assert chomper.frames()[-chomper.VERDICT_FRAMES:] == [verdict] * chomper.VERDICT_FRAMES
    assert chomper.frames()[-chomper.VERDICT_FRAMES - 1] != verdict


def test_text_is_centered_and_fits_the_display():
    for text in (chomper.MEAL, chomper.VERDICT):
        columns = [x for x, _ in chomper.text_pixels(text)]
        assert 0 <= min(columns) and max(columns) < chomper.WIDTH
        assert abs(min(columns) - (chomper.WIDTH - 1 - max(columns))) <= 1


def test_text_with_unknown_letter_is_rejected():
    with pytest.raises(KeyError):
        chomper.text_pixels("X")


def test_chomper_moves_one_column_per_frame():
    lefts = [left for left, *_ in chomper.walk()]
    assert lefts == list(range(lefts[0], lefts[0] + len(lefts)))
    assert lefts[0] <= -chomper.DIAMETER and lefts[-1] >= chomper.WIDTH


def test_eaten_pixels_never_come_back():
    previous = chomper.text_pixels(chomper.MEAL)
    for left, _, food, _ in chomper.walk():
        assert food <= previous
        assert all(x > left + chomper.RADIUS for x, _ in food)
        previous = food
    assert not previous


def test_puffs_come_after_the_last_letter_and_stay_behind_the_chomper():
    puffs = [(left, food, puff) for left, _, food, puff in chomper.walk() if puff]
    one_puff = len(chomper.PUFF) * chomper.PUFF_FRAMES_PER_STAGE
    assert len(puffs) == (chomper.PUFF_COUNT - 1) * chomper.PUFF_INTERVAL + one_puff
    assert all(not food for _, food, _ in puffs)
    assert all(0 <= x < left for left, _, puff in puffs for x, _ in puff)


def test_puffs_rise():
    top = [min(y for _, y in chomper.puff_pixels(stage * chomper.PUFF_FRAMES_PER_STAGE, 20))
           for stage in range(len(chomper.PUFF))]
    assert top == sorted(top, reverse=True) and top[0] > top[-1]


def test_puff_is_gone_after_its_last_stage():
    last = len(chomper.PUFF) * chomper.PUFF_FRAMES_PER_STAGE
    assert chomper.puff_pixels(last - 1, 20)
    assert chomper.puff_pixels(last, 20) == set()


def test_puff_is_placed_by_its_right_edge():
    assert max(x for x, _ in chomper.puff_pixels(0, 20)) == 20


def test_wider_jaws_remove_more_of_the_body():
    shut, half, wide = (chomper.chomper_pixels(0, slope) for slope in (0, 0.4, 1.2))
    assert wide < half < shut


def test_frames_fill_whole_messages():
    assert len(chomper.frames()) % chomper.FRAMES_PER_MESSAGE == 0


def test_render_writes_one_strip_per_message(tmp_path):
    paths = chomper.render(tmp_path / "out")
    assert [path.name for path in paths] == ["part-%d.png" % n for n in range(1, len(paths) + 1)]
    lit = set()
    for number, path in enumerate(paths):
        with Image.open(path) as strip:
            assert strip.size == (chomper.FRAMES_PER_MESSAGE * chomper.FRAME_PITCH, chomper.HEIGHT)
            lit |= {(number, x, y) for x in range(strip.width) for y in range(strip.height) if strip.getpixel((x, y))}
    expected = {(i // chomper.FRAMES_PER_MESSAGE, i % chomper.FRAMES_PER_MESSAGE * chomper.FRAME_PITCH + x, y)
                for i, frame in enumerate(chomper.frames()) for x, y in on_display(frame)}
    assert lit == expected


def test_render_rejects_more_frames_than_the_badge_stores(tmp_path, monkeypatch):
    monkeypatch.setattr(chomper, "MAX_MESSAGES", 1)
    with pytest.raises(ValueError):
        chomper.render(tmp_path)
