from PIL import Image

import chomper


def test_first_frame_shows_all_letters():
    assert chomper.letter_pixels() <= chomper.frames()[0]


def test_letters_are_eaten_one_by_one_and_never_come_back():
    remaining = [len(frame & chomper.letter_pixels() - chomper.chomper_pixels(i * chomper.STEP, i % 2 == 1))
                 for i, frame in enumerate(chomper.frames())]
    assert remaining == sorted(remaining, reverse=True)
    assert remaining[-1] == 0


def test_mouth_removes_pixels_from_the_body():
    assert chomper.chomper_pixels(0, True) < chomper.chomper_pixels(0, False)


def test_gif_fits_the_badge(tmp_path):
    path = tmp_path / "out.gif"
    chomper.render(path)
    with Image.open(path) as gif:
        assert gif.size == (chomper.WIDTH, chomper.HEIGHT)
        assert gif.n_frames == chomper.FRAMES
        assert chomper.WIDTH * gif.n_frames % 8 == 0
