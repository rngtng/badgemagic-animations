from math import comb

import pytest

import automaton
from display import FRAMES_PER_MESSAGE, MAX_FRAMES

SIERPINSKI = [
    "....#....",
    "...#.#...",
    "..#...#..",
    ".#.#.#.#.",
    "#.......#",
]


def cells(text):
    return tuple(int(char == "#") for char in text)


def test_frame_count_fits_the_badge():
    count = len(automaton.frames())
    assert count == automaton.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_stays_on_the_upright_display():
    assert all(0 <= x < automaton.COLUMNS and 0 <= y < automaton.ROWS
               for frame in automaton.frames() for x, y in frame)


def test_loops_without_a_jump():
    assert automaton.frame(automaton.FRAMES) == automaton.frame(0)
    assert automaton.frame(automaton.FRAMES + 1) == automaton.frame(1)


def test_is_the_same_on_every_run():
    assert automaton.frames() == automaton.frames()


def test_first_frame_starts_with_the_single_cell():
    assert {(x, y) for x, y in automaton.frames()[0] if y == 0} == {(0, 0)}


def test_history_scrolls_up_a_row_per_frame():
    frames = automaton.frames()
    for before, after in zip(frames, frames[1:]):
        assert {(x, y - 1) for x, y in before if y > 0} == {(x, y) for x, y in after if y < automaton.ROWS - 1}


def test_newest_generation_is_computed_from_the_row_above_it():
    frame = automaton.frame(7)
    above, newest = ([int((x, y) in frame) for x in range(automaton.COLUMNS)]
                     for y in (automaton.ROWS - 2, automaton.ROWS - 1))
    assert automaton.step(above) == tuple(newest)


def test_no_generation_is_dark_or_repeats_the_one_before():
    rows = automaton.generations(automaton.FRAMES + 1)
    assert all(any(row) for row in rows)
    assert all(a != b for a, b in zip(rows, rows[1:]))


def test_rule_60_draws_pascals_triangle_of_odd_numbers():
    for generation, row in enumerate(automaton.generations(automaton.ROWS)):
        assert row == tuple(comb(generation, x) % 2 for x in range(automaton.COLUMNS))


def test_rule_90_from_a_single_cell_gives_the_sierpinski_rows():
    rows = automaton.generations(len(SIERPINSKI), cells(SIERPINSKI[0]), 90)
    assert rows == [cells(text) for text in SIERPINSKI]


def test_rule_30_from_a_single_cell():
    rows = automaton.generations(4, cells("...#..."), 30)
    assert rows == [cells(text) for text in ("...#...", "..###..", ".##..#.", "##.####")]


@pytest.mark.parametrize("rule, result", [(0, "....."), (255, "#####"), (204, "#.##."), (51, ".#..#")])
def test_rules_with_an_obvious_result(rule, result):
    assert automaton.step(cells("#.##."), rule) == cells(result)


def test_cells_beyond_the_edges_are_dark():
    assert automaton.step(cells("##"), 90) == cells("##")
    assert automaton.step(cells("#"), 90) == cells(".")


def test_row_keeps_its_width():
    assert automaton.step(()) == ()
    assert all(len(row) == automaton.COLUMNS for row in automaton.generations(automaton.FRAMES))


def test_generations_returns_as_many_as_asked_for():
    assert automaton.generations(0) == []
    assert automaton.generations(1) == [automaton.START]
    assert len(automaton.generations(5)) == 5


@pytest.mark.parametrize("rule", [-1, 256, 1.5, "60", None])
def test_invalid_rule_is_rejected(rule):
    with pytest.raises(ValueError):
        automaton.step(automaton.START, rule)
