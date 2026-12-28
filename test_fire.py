import pytest

import fire
from display import FRAMES_PER_MESSAGE, MAX_FRAMES

THIRD = fire.ROWS // 3


def density(rows):
    """Share of lit pixels in the given rows, over the whole animation."""
    lit = sum(1 for frame in fire.frames() for _, y in frame if y in rows)
    return lit / (fire.FRAMES * fire.COLUMNS * len(rows))


def field(heat=0.0):
    return [[heat] * fire.COLUMNS for _ in range(fire.ROWS)]


def test_fills_the_memory_of_the_badge():
    assert len(fire.frames()) == fire.FRAMES == MAX_FRAMES
    assert fire.FRAMES % FRAMES_PER_MESSAGE == 0


def test_stays_on_the_upright_display():
    assert all(0 <= x < fire.COLUMNS and 0 <= y < fire.ROWS for frame in fire.frames() for x, y in frame)


def test_loops_without_a_jump():
    two_runs = list(fire.burn(2 * fire.FRAMES))
    assert two_runs[fire.FRAMES:] == two_runs[:fire.FRAMES] == fire.frames()


def test_is_the_same_on_every_run():
    assert fire.frames() == fire.frames()


def test_is_hot_at_the_bottom_and_thins_out_towards_the_top():
    top, middle, bottom = (density(range(start, start + THIRD)) for start in (0, THIRD, fire.ROWS - THIRD))
    assert bottom > 0.9
    assert 0.1 < middle < 0.6
    assert 0 < top < 0.05
    assert density([fire.ROWS - 1]) > 20 * density([0])


def test_top_shows_single_sparks_and_no_flames():
    for frame in fire.frames():
        assert sum(1 for _, y in frame if y < THIRD // 2) <= fire.COLUMNS


def test_every_frame_differs_from_the_one_before():
    frames = fire.frames()
    for before, after in zip(frames, frames[1:] + frames[:1]):
        assert len(before ^ after) >= fire.COLUMNS


def test_no_frame_is_dark_or_all_lit():
    for frame in fire.frames():
        assert fire.COLUMNS < len(frame) < fire.COLUMNS * fire.ROWS


def test_burning_for_no_frames_shows_nothing():
    assert list(fire.burn(0)) == []


def test_sources_feed_every_column_within_their_range_for_one_run():
    feed = fire.sources()
    low, high = fire.SOURCE_HEAT
    assert len(feed) == fire.STEPS
    assert all(len(row) == fire.COLUMNS and all(low <= heat <= high for heat in row) for row in feed)
    assert max(max(row) for row in feed) > min(min(row) for row in feed)


def test_source_pace_that_breaks_the_loop_is_rejected(monkeypatch):
    monkeypatch.setattr(fire, "SOURCE_PACE", 7)
    with pytest.raises(ValueError):
        fire.sources()


def test_pattern_holds_sparks_and_holes_among_ordinary_pixels():
    pattern = fire.glows()
    glows = [glow for row in pattern for glow in row]
    assert len(pattern) == fire.STEPS and len(glows) == fire.STEPS * fire.COLUMNS
    ordinary = [glow for glow in glows if fire.GLOW[0] <= glow <= fire.GLOW[1]]
    assert set(glows) - set(ordinary) == {fire.SPARK_GLOW, fire.HOLE_GLOW}
    assert len(ordinary) > 0.8 * len(glows)


def test_heat_rises_a_row_and_spreads_and_cools():
    heat = field()
    heat[10][5] = 1.0
    risen = fire.rise(heat, [0.0] * fire.COLUMNS)
    assert risen[9][5] == pytest.approx(1 - 2 * fire.SPREAD - fire.COOLING)
    assert risen[9][4] == risen[9][6] == pytest.approx(fire.SPREAD - fire.COOLING)
    assert sum(map(sum, risen)) == pytest.approx(1 - 3 * fire.COOLING)


def test_heat_at_the_edge_does_not_leave_the_display():
    heat = field()
    heat[10][0] = 1.0
    risen = fire.rise(heat, [0.0] * fire.COLUMNS)
    assert risen[9][0] == pytest.approx(1 - fire.SPREAD - fire.COOLING)
    assert risen[9][1] == pytest.approx(fire.SPREAD - fire.COOLING)


def test_source_heats_the_bottom_row_and_the_top_row_is_lost():
    heat = field()
    heat[0] = [1.0] * fire.COLUMNS
    risen = fire.rise(heat, [0.5] * fire.COLUMNS)
    assert len(risen) == fire.ROWS
    assert risen[-1] == pytest.approx([0.5 - fire.COOLING] * fire.COLUMNS)
    assert sum(map(sum, risen[:-1])) == 0


def test_cold_pixels_do_not_cool_below_zero():
    assert fire.rise(field(), [0.0] * fire.COLUMNS) == field()


def test_source_narrower_than_the_display_is_rejected():
    with pytest.raises(IndexError):
        fire.rise(field(), [1.0] * (fire.COLUMNS - 1))
