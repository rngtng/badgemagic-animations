from PIL import Image

import chomper


def on_display(pixels):
    return {(x, y) for x, y in pixels if 0 <= x < chomper.WIDTH}


def test_first_frame_shows_only_the_letters():
    assert on_display(chomper.frames()[0]) == chomper.letter_pixels()


def test_last_frame_is_empty():
    assert on_display(chomper.frames()[-1]) == set()


def test_chomper_moves_one_column_per_frame():
    leftmost = [min(x for x, _ in frame) for frame in chomper.frames()]
    assert leftmost == list(range(-chomper.DIAMETER, chomper.WIDTH + 1))


def test_eaten_pixels_never_come_back():
    lefts = range(-chomper.DIAMETER, chomper.WIDTH + 1)
    left_of_chomper = [{(x, y) for x, y in frame if x < left}
                       for left, frame in zip(lefts, chomper.frames())]
    assert all(not pixels for pixels in left_of_chomper)


def test_wider_jaws_remove_more_of_the_body():
    shut, half, wide = (chomper.chomper_pixels(0, slope) for slope in (0, 0.4, 1.2))
    assert wide < half < shut


def test_gif_fits_the_badge(tmp_path):
    path = tmp_path / "out.gif"
    chomper.render(path)
    with Image.open(path) as gif:
        assert gif.size == (chomper.WIDTH, chomper.HEIGHT)
        # Pillow merges a frame into the one before, if both look the same.
        shown = [on_display(frame) for frame in chomper.frames()]
        assert gif.n_frames == 1 + sum(a != b for a, b in zip(shown, shown[1:]))
