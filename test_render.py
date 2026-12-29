import json

import pytest
from PIL import Image

import display
import render


@pytest.mark.parametrize("name", sorted(render.ANIMATIONS))
def test_every_animation_fits_the_badge(name, tmp_path):
    paths = render.main(["strips", name, str(tmp_path)])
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
        render.main(["strips", "nope", str(tmp_path)])


def test_list_names_every_animation_with_how_it_is_worn(capsys):
    render.main(["list"])
    lines = capsys.readouterr().out.splitlines()
    assert [line.split()[0] for line in lines] == sorted(render.ANIMATIONS)
    assert "upright" in next(line for line in lines if line.startswith("rain"))
    assert "flat" in next(line for line in lines if line.startswith("chomper"))


def test_as_text_draws_the_frame_the_way_the_badge_is_worn():
    flat = render.as_text({(0, 0), (display.WIDTH - 1, display.HEIGHT - 1)}, portrait=False).splitlines()
    assert len(flat) == (display.HEIGHT + 1) // 2
    assert flat[0] == "│▀" + " " * (display.WIDTH - 1) + "│"
    assert flat[-1] == "│" + " " * (display.WIDTH - 1) + "▀│"
    upright = render.as_text({(0, 1)}, portrait=True).splitlines()
    assert len(upright) == display.WIDTH // 2
    assert upright[0] == "│▄" + " " * (display.HEIGHT - 1) + "│"


def test_as_text_shows_two_rows_in_a_line():
    text = render.as_text({(0, 0), (1, 1), (2, 0), (2, 1)}, portrait=False)
    assert text.splitlines()[0].startswith("│▀▄█ ")


def test_as_text_leaves_out_what_is_below_the_display():
    assert render.as_text({(0, display.HEIGHT)}, portrait=False) == render.as_text(set(), portrait=False)


@pytest.mark.parametrize("portrait", (False, True))
def test_as_text_fits_a_common_terminal(portrait):
    lines = render.as_text(set(), portrait).splitlines()
    assert len(lines) < 24 and all(len(line) <= 80 for line in lines)


class Screen:
    def __init__(self):
        self.written = []

    def write(self, text):
        self.written.append(text)

    def flush(self):
        pass


def test_play_shows_every_frame_at_the_pace_of_the_badge():
    screen, pauses = Screen(), []
    render.play("helix", speed=7, loops=2, out=screen, sleep=pauses.append)
    frames = len(render.ANIMATIONS["helix"].frames())
    assert len(pauses) == 2 * frames
    assert set(pauses) == {1 / 7.5}
    assert sum(text.startswith(render.HOME) for text in screen.written) == 2 * frames


def test_play_rejects_an_unknown_speed():
    with pytest.raises(SystemExit):
        render.main(["play", "helix", "--speed", "9"])


def test_frame_hex_puts_the_first_pixel_into_the_highest_bit_of_the_first_row():
    row = -(-display.WIDTH // 4)
    assert render.frame_hex(set()) == "0" * row * display.HEIGHT
    assert render.frame_hex({(0, 0)}) == "8" + "0" * (row * display.HEIGHT - 1)
    assert render.frame_hex({(display.WIDTH - 1, display.HEIGHT - 1)}).endswith("1")
    assert render.frame_hex({(4, 1)})[row:row + 2] == "08"


def test_frame_hex_leaves_out_pixels_beyond_the_display():
    assert render.frame_hex({(-1, 0), (display.WIDTH, 0), (0, display.HEIGHT)}) == render.frame_hex(set())


def test_web_file_holds_every_animation_as_the_flat_badge_stores_it(tmp_path):
    path = tmp_path / "animations.json"
    render.main(["web", str(path)])
    data = json.loads(path.read_text())
    assert data["display"]["width"] == display.WIDTH and data["display"]["framePitch"] == display.FRAME_PITCH
    assert [animation["name"] for animation in data["animations"]] == sorted(render.ANIMATIONS)
    for animation in data["animations"]:
        assert animation["description"] and "\n" not in animation["description"]
        assert animation["upright"] == render.ANIMATIONS[animation["name"]].PORTRAIT
        assert animation["frames"] == [render.frame_hex(frame) for frame in render.flat_frames(animation["name"], "left")]
