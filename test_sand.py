import random

import pytest

import sand
from display import FRAMES_PER_MESSAGE, MAX_FRAMES

BOX = {(x, y) for x in range(3) for y in range(3)}
SHAFT = {(0, y) for y in range(4)}


def rng():
    return random.Random(0)


def test_frame_count_obeys_the_limits_of_the_badge():
    count = len(sand.frames())
    assert count == sand.FRAMES <= MAX_FRAMES
    assert count % FRAMES_PER_MESSAGE == 0


def test_stays_on_the_upright_display():
    assert all(0 <= x < sand.COLUMNS and 0 <= y < sand.ROWS for frame in sand.frames() for x, y in frame)


def test_is_the_same_on_every_run():
    assert sand.frames() == sand.frames()


def test_glass_is_shown_in_every_frame():
    assert all(sand.GLASS <= frame for frame in sand.frames())


def test_glass_is_the_same_upside_down_and_mirrored():
    assert {(x, sand.ROWS - 1 - y) for x, y in sand.GLASS} == sand.GLASS
    assert {(sand.COLUMNS - 1 - x, y) for x, y in sand.GLASS} == sand.GLASS


def test_glass_is_closed():
    assert not sand.INSIDE & sand.GLASS
    around = {(x + dx, y + dy) for x, y in sand.INSIDE for dx, dy in ((0, -1), (-1, 0), (1, 0), (0, 1))}
    assert around <= sand.INSIDE | sand.GLASS


def test_neck_lets_one_grain_through_at_a_time():
    assert [x for x, y in sand.INSIDE if y == sand.NECK] == [sand.MIDDLE]
    assert sand.half_width(sand.NECK - 1) == sand.half_width(sand.NECK) == 0


def test_chambers_are_as_wide_as_the_display_allows():
    assert sand.half_width(1) == sand.half_width(sand.ROWS - 2) == sand.MIDDLE - 1


def test_number_of_grains_never_changes():
    assert {len(state) for state in sand.states()} == {len(sand.full())}


def test_no_grain_passes_through_the_glass():
    assert all(state <= sand.INSIDE for state in sand.states())


def test_grains_move_at_most_one_column_per_step(monkeypatch):
    monkeypatch.setattr(sand, "STEPS_PER_FRAME", (1,))
    monkeypatch.setattr(sand, "upper", lambda cells: set())
    states = sand.states()
    for before, after in zip(states, states[1:]):
        assert all(any((x + dx, y - dy) in before for dx in (-1, 0, 1) for dy in (0, 1)) for x, y in after)


def test_starts_with_the_upper_chamber_full_and_at_rest():
    states = sand.states()
    assert states[:sand.START_FRAMES] == [sand.full()] * sand.START_FRAMES
    assert states[sand.START_FRAMES] != sand.full()
    assert sand.upper(sand.full()) == sand.full()
    assert len(sand.full()) > len(sand.upper(sand.INSIDE)) * 0.8


def test_upper_chamber_loses_sand_and_the_lower_one_gains_it():
    in_upper = [len(sand.upper(state)) for state in sand.states()]
    assert in_upper == sorted(in_upper, reverse=True)
    assert in_upper[0] == len(sand.full()) and in_upper[-1] == 0
    assert len(set(in_upper)) > sand.FRAMES // 2


def test_ends_at_rest_with_a_heap_that_slopes():
    states = sand.states()
    assert states[-FRAMES_PER_MESSAGE // 2:] == [states[-1]] * (FRAMES_PER_MESSAGE // 2)
    assert sand.step(states[-1], rng()) == states[-1]
    top = [min(y for x, y in states[-1] if x == column) for column in range(1, sand.COLUMNS - 1)]
    assert min(top) == top[len(top) // 2] < max(top[0], top[-1])
    assert all(abs(a - b) <= 1 for a, b in zip(top, top[1:]))


def test_heap_stays_clear_of_the_neck():
    assert all(y > sand.NECK + sand.STEEPNESS for _, y in sand.states()[-1])


def test_too_few_steps_leave_sand_in_the_upper_chamber(monkeypatch):
    monkeypatch.setattr(sand, "STEPS_PER_FRAME", (1,))
    with pytest.raises(ValueError):
        sand.states()


def test_step_free_fall():
    assert sand.step({(1, 0)}, rng(), BOX) == {(1, 1)}


def test_step_slide_to_the_free_side():
    assert sand.step({(1, 1), (0, 2), (1, 2)}, rng(), BOX) == {(0, 2), (1, 2), (2, 2)}


def test_step_slide_to_either_side():
    results = {frozenset(sand.step({(1, 1), (1, 2)}, random.Random(seed), BOX)) for seed in range(20)}
    assert results == {frozenset({(0, 2), (1, 2)}), frozenset({(1, 2), (2, 2)})}


def test_step_blocked_by_the_floor():
    assert sand.step({(1, 2)}, rng(), BOX) == {(1, 2)}


def test_step_blocked_by_sand_and_walls():
    full_row = {(0, 2), (1, 2), (2, 2)}
    assert sand.step(full_row | {(1, 1)}, rng(), BOX) == full_row | {(1, 1)}
    assert sand.step({(0, 2), (0, 3)}, rng(), SHAFT) == {(0, 2), (0, 3)}


def test_step_grain_waits_for_the_cell_below_to_be_left():
    assert sand.step({(0, 0), (0, 1)}, rng(), SHAFT) == {(0, 0), (0, 2)}


def test_step_straight_fall_goes_before_a_slide():
    assert sand.step({(0, 1), (0, 2), (1, 1)}, rng(), BOX) == {(0, 1), (0, 2), (1, 2)}


def test_step_only_one_grain_gets_a_cell_two_of_them_want():
    for seed in range(20):
        after = sand.step({(0, 1), (0, 2), (2, 1), (2, 2)}, random.Random(seed), BOX)
        assert {(0, 2), (1, 2), (2, 2)} < after and len(after) == 4


def test_step_without_sand():
    assert sand.step(set(), rng(), BOX) == set()


def test_step_rejects_sand_outside_the_glass():
    with pytest.raises(ValueError):
        sand.step({(5, 5)}, rng(), BOX)
    with pytest.raises(ValueError):
        sand.step({next(iter(sand.GLASS))}, rng())
