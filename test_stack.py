import pytest

import stack

FRAME_PIXELS = 2 * stack.BOX_WIDTH + 2 * (stack.BOX_HEIGHT - 2)


def top_row(pixels):
    return min(y for _, y in pixels)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(stack.frames())
    assert count % stack.FRAMES_PER_MESSAGE == 0
    assert 0 < count <= stack.MAX_FRAMES


def test_stays_on_the_upright_display():
    assert all(0 <= x < stack.COLUMNS and 0 <= y < stack.ROWS for frame in stack.frames() for x, y in frame)


def test_is_the_same_on_every_run():
    assert stack.frames() == stack.frames()


def test_starts_and_ends_with_an_empty_display():
    frames = stack.frames()
    assert frames[0] == set() and frames[-1] == set()


def test_too_many_frames_are_rejected(monkeypatch):
    monkeypatch.setattr(stack, "MAX_FRAMES", len(stack.frames()) - 1)
    with pytest.raises(ValueError):
        stack.frames()


def test_frames_are_padded_to_whole_messages(monkeypatch):
    monkeypatch.setattr(stack, "FRAMES_PER_MESSAGE", 7)
    monkeypatch.setattr(stack, "MAX_FRAMES", 7 * 20)
    frames = stack.frames()
    assert len(frames) % 7 == 0 and frames[-1] == set()


def test_pile_only_grows_until_the_overflow():
    piles = [pile for pile, _ in stack.pushes()]
    assert piles[0] == set()
    assert all(before <= after for before, after in zip(piles, piles[1:]))
    assert len({len(pile) for pile in piles}) == stack.BOXES + 1


def test_pile_reaches_the_top_edge_only_with_the_last_push():
    *earlier, (pile, falling) = stack.pushes()
    assert top_row(pile) == 0 and falling == set()
    assert pile == stack.full_pile()
    assert all(top_row(pile) > 0 for pile, _ in earlier if pile)


def test_pile_stands_on_the_bottom_edge():
    assert max(y for _, y in stack.full_pile()) == stack.ROWS - 1


def test_falling_boxes_stay_above_the_pile():
    for pile, falling in stack.pushes():
        if pile and falling:
            assert max(y for _, y in falling) < top_row(pile) - stack.BOX_GAP


def test_pushed_box_falls_at_a_steady_pace():
    first_landing = stack.landings()[0]
    bottoms = [max(y for _, y in pile | falling) for pile, falling in stack.pushes()[1:first_landing + 1]]
    assert {after - before for before, after in zip(bottoms, bottoms[1:])} == {stack.FALL}
    assert bottoms[-1] == stack.ROWS - 1


def test_pushes_speed_up():
    landings = stack.landings()
    gaps = [after - before for before, after in zip(landings, landings[1:])]
    assert len(landings) == stack.BOXES
    assert gaps == sorted(gaps, reverse=True) and gaps[0] > gaps[-1] >= 1


def test_every_box_looks_different():
    insides = stack.insides()
    assert len(set(insides)) == len(insides) == stack.BOXES
    assert all(len(inside) == stack.INSIDE_LIT for inside in insides)


def test_overflow_flashes_the_negative_of_the_full_pile():
    pile = stack.full_pile()
    flashes = stack.overflow()[:2 * stack.FLASHES]
    assert flashes == [stack.DISPLAY - pile, pile] * stack.FLASHES


def test_overflow_shakes_the_whole_pile_sideways():
    pile = stack.full_pile()
    shakes = stack.overflow()[2 * stack.FLASHES:]
    assert shakes == [{(x + shift, y) for x, y in pile} for shift in stack.SHAKE]
    assert all(shaken != pile for shaken in shakes)


def test_collapse_drops_everything_out_through_the_bottom():
    collapse = stack.collapse()
    assert collapse[0] != stack.full_pile()
    assert collapse[-1] == set() and all(collapse[:-1])
    tops = [top_row(frame) for frame in collapse[:-1]]
    assert tops == sorted(tops)
    lit = [len(frame) for frame in [stack.full_pile()] + collapse]
    assert lit == sorted(lit, reverse=True)


def test_box_is_a_frame_with_its_lit_cells_inside():
    pixels = stack.box_pixels(10, (0, stack.INSIDE_CELLS - 1))
    assert len(pixels) == FRAME_PIXELS + 2
    assert (stack.LEFT + 1, 11) in pixels and (stack.LEFT + stack.BOX_WIDTH - 2, 10 + stack.BOX_HEIGHT - 2) in pixels
    assert {x for x, _ in pixels} == set(range(stack.LEFT, stack.LEFT + stack.BOX_WIDTH))
    assert {y for _, y in pixels} == set(range(10, 10 + stack.BOX_HEIGHT))


def test_box_is_cut_off_at_the_edges_of_the_display():
    assert stack.box_pixels(-1, ()) == {(x, y - 1) for x, y in stack.box_pixels(0, ()) if y > 0}
    assert stack.box_pixels(-stack.BOX_HEIGHT, ()) == set()
    assert stack.box_pixels(stack.ROWS, ()) == set()
    assert stack.box_pixels(0, (), stack.COLUMNS) == set()


@pytest.mark.parametrize("cell", (-1, stack.INSIDE_CELLS))
def test_box_with_a_cell_outside_its_frame_is_rejected(cell):
    with pytest.raises(ValueError):
        stack.box_pixels(0, (0, cell))


def test_boxes_rest_from_the_bottom_edge_up_to_the_top_edge():
    assert stack.resting_top(0) == stack.ROWS - stack.BOX_HEIGHT
    assert stack.resting_top(stack.BOXES - 1) == 0


@pytest.mark.parametrize("number", (-1, stack.BOXES))
def test_box_that_is_not_on_the_pile_is_rejected(number):
    with pytest.raises(ValueError):
        stack.resting_top(number)
