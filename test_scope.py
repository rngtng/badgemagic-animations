import math

import pytest

import scope
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH

# A phase at which all waveforms differ.
PHASE = 0.1


def first_pure_frame(index):
    return math.ceil(index * scope.FRAMES / len(scope.WAVES))


def column(frame, x):
    return sorted(y for lit_x, y in frame if lit_x == x)


def test_is_made_for_the_badge_lying_flat():
    assert scope.PORTRAIT is False


def test_fills_whole_messages_within_the_memory_of_the_badge():
    count = len(scope.frames())
    assert count == scope.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_stays_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in scope.frames() for x, y in frame)


def test_loops_without_a_jump():
    frames = scope.frames()
    assert [scope.frame(scope.FRAMES + number) for number in range(scope.FRAMES)] == frames
    assert scope.frame(-1) == frames[-1]


def test_is_the_same_on_every_run():
    assert scope.frames() == scope.frames()


def test_every_column_shows_one_unbroken_piece_of_the_trace():
    for frame in scope.frames():
        for x in range(WIDTH):
            rows = column(frame, x)
            assert rows and rows == list(range(rows[0], rows[-1] + 1))


def test_trace_is_connected_between_neighbouring_columns():
    for frame in scope.frames():
        for x in range(WIDTH - 1):
            assert min(abs(a - b) for a in column(frame, x) for b in column(frame, x + 1)) <= 1


@pytest.mark.parametrize("wave, values", [
    (scope.sine, (0, 1, 0, -1)),
    (scope.square, (1, 1, -1, -1)),
    (scope.sawtooth, (0, 0.5, -1, -0.5)),
])
def test_waveforms_at_the_quarters_of_a_cycle(wave, values):
    assert [wave(phase) for phase in (0, 0.25, 0.5, 0.75)] == pytest.approx(values, abs=1e-12)


@pytest.mark.parametrize("wave", scope.WAVES)
def test_waveforms_repeat_every_cycle_and_stay_in_range(wave):
    for step in range(-40, 40):
        phase = step / 16
        assert wave(phase + 1) == pytest.approx(wave(phase), abs=1e-12)
        assert -1 <= wave(phase) <= 1


def test_sawtooth_rises_and_falls_back_once_a_cycle():
    values = [scope.sawtooth(step / 20) for step in range(21)]
    falls = [b < a for a, b in zip(values, values[1:])]
    assert falls.count(True) == 1 and falls[9]


@pytest.mark.parametrize("index", range(len(scope.WAVES)))
def test_each_waveform_is_shown_pure_before_it_morphs(index):
    assert scope.level(PHASE, first_pure_frame(index)) == scope.WAVES[index](PHASE)


@pytest.mark.parametrize("index", range(len(scope.WAVES)))
def test_morph_moves_steadily_to_the_next_waveform(index):
    start = scope.WAVES[index](PHASE)
    end = scope.WAVES[(index + 1) % len(scope.WAVES)](PHASE)
    numbers = range(first_pure_frame(index), first_pure_frame(index + 1) + 1)
    levels = [scope.level(PHASE, number) for number in numbers]
    assert levels[0] == start and levels[-1] == end
    assert levels in (sorted(levels), sorted(levels, reverse=True))
    assert len(set(levels)) > 2


def test_row_spans_the_display_from_top_to_bottom():
    assert [scope.row(value) for value in (1, 0, -1)] == [0, HEIGHT // 2, HEIGHT - 1]


@pytest.mark.parametrize("value", (1.01, -1.01, math.inf, math.nan))
def test_level_beyond_the_display_is_rejected(value):
    with pytest.raises(ValueError):
        scope.row(value)


@pytest.mark.parametrize("index", range(len(scope.WAVES)))
def test_trace_follows_the_waveform(index):
    number = first_pure_frame(index)
    frame = scope.frame(number)
    for x in range(WIDTH):
        phase = (x + number * scope.COLUMNS_PER_FRAME + scope.SAMPLE_OFFSET) / scope.PERIOD
        assert (x, scope.row(scope.WAVES[index](phase))) in frame


def test_pure_waveform_runs_to_the_left():
    before, after = scope.frame(0), scope.frame(1)
    step = scope.COLUMNS_PER_FRAME
    assert {(x - step, y) for x, y in before if x >= step} == {(x, y) for x, y in after if x < WIDTH - step}
    assert before != after


def test_edge_of_the_square_wave_is_a_line_over_the_whole_height():
    frame = scope.frame(first_pure_frame(scope.WAVES.index(scope.square)))
    columns = [column(frame, x) for x in range(WIDTH)]
    assert {len(rows) for rows in columns} == {1, HEIGHT - 1}
    assert {rows[0] for rows in columns if len(rows) == 1} == {0, HEIGHT - 1}
