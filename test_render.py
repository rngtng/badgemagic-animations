import pytest
from PIL import Image

import display
import render


@pytest.mark.parametrize("name", sorted(render.ANIMATIONS))
def test_every_animation_fits_the_badge(name, tmp_path):
    paths = render.main([name, str(tmp_path)])
    assert 0 < len(paths) <= display.MAX_MESSAGES
    for path in paths:
        with Image.open(path) as strip:
            assert strip.size == (display.FRAMES_PER_MESSAGE * display.FRAME_PITCH, display.HEIGHT)


def test_upright_animation_is_turned_to_the_chosen_end():
    left, right = render.flat_frames("rain", "left"), render.flat_frames("rain", "right")
    assert left != right
    assert all(0 <= x < display.WIDTH and 0 <= y < display.HEIGHT for frame in left + right for x, y in frame)


def test_flat_animation_ignores_the_chosen_end():
    assert render.flat_frames("chomper", "left") == render.flat_frames("chomper", "right")


def test_unknown_animation_is_rejected(tmp_path):
    with pytest.raises(SystemExit):
        render.main(["nope", str(tmp_path)])
