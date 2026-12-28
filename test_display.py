import pytest
from PIL import Image

import display


def frame_of(strip, index):
    left = index * display.FRAME_PITCH
    return {(x, y) for x in range(display.FRAME_PITCH) for y in range(display.HEIGHT) if strip.getpixel((left + x, y))}


def test_upright_with_left_end_up_puts_the_top_row_into_the_first_column():
    top_left, top_right, bottom_left = (0, 0), (display.HEIGHT - 1, 0), (0, display.WIDTH - 1)
    assert display.upright({top_left}, "left") == {(0, display.HEIGHT - 1)}
    assert display.upright({top_right}, "left") == {(0, 0)}
    assert display.upright({bottom_left}, "left") == {(display.WIDTH - 1, display.HEIGHT - 1)}


def test_upright_with_right_end_up_is_the_other_way_round():
    frame = {(0, 0), (3, 7), (display.HEIGHT - 1, display.WIDTH - 1)}
    flipped = {(display.WIDTH - 1 - x, display.HEIGHT - 1 - y) for x, y in display.upright(frame, "left")}
    assert display.upright(frame, "right") == flipped


def test_upright_rejects_an_unknown_end():
    with pytest.raises(ValueError):
        display.upright(set(), "up")


def test_write_strips_puts_ten_frames_side_by_side(tmp_path):
    frames = [{(i, i % display.HEIGHT)} for i in range(25)]
    paths = display.write_strips(frames, tmp_path / "out")
    assert [path.name for path in paths] == ["part-1.png", "part-2.png", "part-3.png"]
    shown = []
    for path in paths:
        with Image.open(path) as strip:
            assert strip.height == display.HEIGHT and strip.width % display.FRAME_PITCH == 0
            shown += [frame_of(strip, i) for i in range(strip.width // display.FRAME_PITCH)]
    assert shown == frames


def test_write_strips_leaves_out_pixels_beyond_the_display(tmp_path):
    outside = {(-1, 0), (display.WIDTH, 0), (0, -1), (0, display.HEIGHT)}
    (path,) = display.write_strips([outside | {(1, 1)}], tmp_path)
    with Image.open(path) as strip:
        assert frame_of(strip, 0) == {(1, 1)}


def test_write_strips_rejects_more_frames_than_the_badge_stores(tmp_path):
    with pytest.raises(ValueError):
        display.write_strips([set()] * (display.MAX_FRAMES + 1), tmp_path)


def test_faded_at_its_limits():
    frame = {(x, y) for x in range(display.WIDTH) for y in range(display.HEIGHT)}
    assert display.faded(frame, 0) == set()
    assert display.faded(frame, 1) == frame
    assert display.faded(set(), 0.5) == set()


def test_faded_loses_pixels_steadily_and_none_comes_back():
    frame = {(x, y) for x in range(display.WIDTH) for y in range(display.HEIGHT)}
    steps = [display.faded(frame, share / 10) for share in range(11)]
    assert all(darker <= brighter for darker, brighter in zip(steps, steps[1:]))
    assert abs(len(steps[5]) - len(frame) / 2) < len(frame) / 10


def test_faded_works_for_upright_frames_and_drops_what_is_beyond_the_display():
    upright_corner = (display.HEIGHT - 1, display.WIDTH - 1)
    assert display.faded({upright_corner}, 1) == {upright_corner}
    assert display.faded({(-1, 0), (0, display.WIDTH)}, 1) == set()
