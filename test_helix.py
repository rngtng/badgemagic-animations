from fractions import Fraction

import pytest

import helix
from display import FRAMES_PER_MESSAGE, MAX_FRAMES

SAMPLES = [(number, row) for number in range(helix.FRAMES) for row in range(helix.ROWS)]


def test_is_made_for_a_badge_worn_upright():
    assert helix.PORTRAIT is True


def test_fills_whole_messages_and_fits_the_badge():
    count = len(helix.frames())
    assert count == helix.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_stays_on_the_upright_display():
    assert all(0 <= x < helix.COLUMNS and 0 <= y < helix.ROWS for frame in helix.frames() for x, y in frame)


def test_uses_the_full_width_and_height():
    lit = set().union(*helix.frames())
    assert {x for x, _ in lit} == set(range(helix.COLUMNS))
    assert {y for _, y in lit} == set(range(helix.ROWS))


def test_loops_without_a_jump():
    assert helix.frame(helix.FRAMES) == helix.frame(0)
    assert helix.frame(helix.FRAMES + 1) == helix.frame(1)
    assert helix.frame(-1) == helix.frame(helix.FRAMES - 1)


def test_is_the_same_on_every_run():
    assert helix.frames() == helix.frames()


def test_every_frame_differs_from_all_others():
    frames = helix.frames()
    assert len({frozenset(frame) for frame in frames}) == len(frames)


def test_frame_number_has_to_be_whole():
    with pytest.raises(TypeError):
        helix.frame(0.5)


def test_strands_are_mirror_images_around_the_middle_column():
    for number, row in SAMPLES:
        front, back = helix.strands(number, row)
        offset = helix.swing(helix.turned(number, row))
        assert {back, helix.COLUMNS - 1 - back} == {helix.AXIS + offset, helix.AXIS - offset}
        assert helix.COLUMNS - 1 - back in front


def test_strands_swap_sides_after_half_a_turn_and_come_back_after_a_full_one():
    for row in range(helix.PITCH):
        turns = helix.turned(0, row)
        assert helix.swing(turns + Fraction(1, 2)) == -helix.swing(turns)
        assert helix.swing(turns + 1) == helix.swing(turns)
        assert helix.first_in_front(turns + Fraction(1, 2)) != helix.first_in_front(turns)


def test_strands_reach_both_edges_and_cross_on_the_axis():
    assert helix.swing(Fraction(0)) == 0
    assert helix.swing(Fraction(1, 4)) == helix.RADIUS
    assert helix.swing(Fraction(3, 4)) == -helix.RADIUS
    assert helix.AXIS + helix.RADIUS == helix.COLUMNS - 1


def test_both_strands_are_in_every_row():
    for number, row in SAMPLES:
        lit = helix.frame(number)
        front, back = helix.strands(number, row)
        assert all((column, row) in lit for column in front)
        hidden = min(front) - helix.HALO <= back <= max(front) + helix.HALO
        assert hidden or (back, row) in lit


def test_front_strand_is_never_thinner_than_the_back_one_and_widest_at_the_crossing():
    widths = [len(helix.strands(0, row)[0]) for row in range(helix.PITCH)]
    assert min(widths) == 1
    assert widths[0] == max(widths) > 1


def test_helix_is_right_handed():
    for crossing in (0, helix.PITCH // 2):
        above, _ = helix.strands(0, crossing - 1)
        below, _ = helix.strands(0, crossing + 1)
        assert max(below) < helix.AXIS < min(above)


def halo(front):
    return {column for edge in (min(front), max(front)) for column in range(edge - helix.HALO, edge + helix.HALO + 1)}


def test_front_strand_hides_what_is_behind_it():
    for number, row in SAMPLES:
        lit = helix.frame(number)
        front, _ = helix.strands(number, row)
        assert not any((column, row) in lit for column in halo(front) - front)


def test_rungs_join_the_strands_on_fixed_rows_only():
    for number, row in SAMPLES:
        lit = helix.frame(number)
        front, back = helix.strands(number, row)
        between = set(range(min(back, *front) + 1, max(back, *front))) - front
        shown = {column for column in between if (column, row) in lit}
        if row % helix.RUNG_GAP == helix.FIRST_RUNG:
            assert shown == between - halo(front)
        else:
            assert not shown


def test_rungs_change_their_length_while_the_helix_turns():
    row = helix.FIRST_RUNG
    lengths = {sum(1 for x, y in frame if y == row) for frame in helix.frames()}
    assert len(lengths) > 1


def test_helix_shows_whole_turns():
    assert helix.ROWS % helix.PITCH == 0
