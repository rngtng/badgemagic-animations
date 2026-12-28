import pytest

import life
from display import FRAMES_PER_MESSAGE, MAX_FRAMES

BLOCK = {(5, 5), (6, 5), (5, 6), (6, 6)}
EMBLEM = {(1, 0), (2, 1), (0, 2), (1, 2), (2, 2)}


def after(live, generations):
    for _ in range(generations):
        live = life.step(live)
    return live


def moved(cells, dx, dy):
    return {((x + dx) % life.WIDTH, (y + dy) % life.HEIGHT) for x, y in cells}


def test_frame_count_fits_the_badge():
    count = len(life.frames())
    assert 0 < count <= MAX_FRAMES and count % FRAMES_PER_MESSAGE == 0


def test_stays_on_the_display():
    assert all(0 <= x < life.WIDTH and 0 <= y < life.HEIGHT for frame in life.frames() for x, y in frame)


def test_loops_without_a_jump():
    frames = life.frames()
    assert life.step(frames[-1]) == frames[0]


def test_every_frame_is_the_next_generation_of_the_one_before():
    frames = life.frames()
    assert all(life.step(before) == frame for before, frame in zip(frames, frames[1:]))


def test_is_the_same_on_every_run():
    assert life.frames() == life.frames()


def test_first_frame_shows_the_hacker_emblem():
    first = life.frames()[0]
    assert EMBLEM <= first
    assert not {(x, y) for x, y in first if x <= 3 and y <= 3} - EMBLEM


def test_gliders_never_touch():
    frames = life.frames()
    assert {len(frame) for frame in frames} == {len(frames[0])}
    assert len(frames[0]) % len(EMBLEM) == 0


@pytest.mark.parametrize("generations", [frames for frames in range(FRAMES_PER_MESSAGE, MAX_FRAMES, FRAMES_PER_MESSAGE)
                                         if frames % life.GLIDER_PERIOD == 0])
def test_shorter_runs_do_not_loop(generations):
    start = life.fleet(generations)
    assert after(start, generations) != start


def test_fleet_rejects_a_run_that_ends_with_gliders_out_of_shape():
    with pytest.raises(ValueError):
        life.fleet(FRAMES_PER_MESSAGE)


def test_fleet_of_a_full_trip_around_the_display_is_a_lone_glider():
    assert life.fleet(life.WIDTH * life.GLIDER_PERIOD) == EMBLEM


def test_glider_travels_one_cell_down_and_right_per_period():
    assert after(EMBLEM, life.GLIDER_PERIOD) == moved(EMBLEM, 1, 1)


def test_empty_grid_stays_empty():
    assert life.step(set()) == set()


def test_block_stays():
    assert life.step(BLOCK) == BLOCK


def test_blinker_flips():
    upright, lying = {(5, 4), (5, 5), (5, 6)}, {(4, 5), (5, 5), (6, 5)}
    assert life.step(upright) == lying
    assert life.step(lying) == upright


def test_lonely_cells_die():
    assert life.step({(5, 5)}) == set()
    assert life.step({(5, 5), (6, 5)}) == set()


def test_crowded_cell_dies_and_cell_with_three_neighbours_is_born():
    plus = {(5, 5), (4, 5), (6, 5), (5, 4), (5, 6)}
    following = life.step(plus)
    assert (5, 5) not in following
    assert (4, 4) in following


def test_edges_wrap_around():
    right, bottom = life.WIDTH - 1, life.HEIGHT - 1
    assert life.step({(right, 0), (0, 0), (1, 0)}) == {(0, bottom), (0, 0), (0, 1)}
    assert life.step(moved(BLOCK, right - 5, bottom - 5)) == moved(BLOCK, right - 5, bottom - 5)
