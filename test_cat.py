import cat
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH

SCENES = list(cat.story())
DOTS = [place for _, place, _ in SCENES]
SNORES = [snore for _, _, snore in SCENES]


def left_edge(pixels):
    return min(x for x, _ in pixels)


def test_frames_stay_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in cat.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(cat.frames())
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert cat.frames() == cat.frames()


def test_pictures_are_equally_wide_so_that_the_cat_turns_on_the_spot():
    assert {len(row) for rows in (cat.SIT, *cat.RUN, *cat.SLEEP) for row in rows} == {len(cat.SIT[0])}


def test_mirrored_picture_looks_the_other_way():
    assert cat.picture(("#..",), 5, 0) == {(5, 0)}
    assert cat.picture(("#..",), 5, 0, mirrored=True) == {(7, 0)}


def test_dot_is_whole_and_keeps_a_dark_rim_to_the_cat():
    for frame, place in zip(cat.frames(), DOTS):
        if place:
            dot = cat.picture(cat.DOT, *place)
            rim = {(x + dx, y + dy) for x, y in dot for dx in (-1, 0, 1) for dy in (-1, 0, 1)} - dot
            assert dot <= frame and not rim & frame


def test_dot_flees_from_one_end_to_the_other():
    ends = [place[0] > WIDTH // 2 for place in DOTS if place and place[1] == cat.DOT_TOP]
    assert sum(before != after for before, after in zip(ends, ends[1:])) == 3


def test_cat_moves_at_most_a_step_per_frame():
    # The pictures leave a few columns dark on either side, which adds to the step when they change.
    edges = [left_edge(pixels) for pixels, _, _ in SCENES]
    assert all(abs(after - before) <= cat.STEP + 4 for before, after in zip(edges, edges[1:]))


def test_dot_is_gone_once_the_cat_lands_on_it():
    gone = DOTS.index(None)
    assert all(DOTS[:gone]) and not any(DOTS[gone:])
    dot = cat.picture(cat.DOT, cat.DOT_LEFT, cat.DOT_TOP)
    assert left_edge(SCENES[gone][0]) <= max(x for x, _ in dot) + 1


def test_cat_snores_only_in_its_sleep_and_until_the_end():
    asleep = len(SCENES) - cat.SLEEP_FRAMES
    sleeping = [cat.cat_pixels(rows, cat.HOME) for rows in cat.SLEEP]
    assert not any(SNORES[:asleep]) and any(SNORES[asleep:])
    assert all((pixels in sleeping) == (number >= asleep) for number, (pixels, _, _) in enumerate(SCENES))


def test_snores_do_not_touch_the_cat():
    for pixels, _, snore in SCENES:
        assert not {(x + dx, y + dy) for x, y in snore for dx in (-1, 0, 1) for dy in (-1, 0, 1)} & pixels


def test_loop_wakes_the_cat_where_it_slept():
    assert SCENES[0][0] == cat.cat_pixels(cat.SIT, cat.HOME)
    assert SCENES[-1][0] in [cat.cat_pixels(rows, cat.HOME) for rows in cat.SLEEP]
