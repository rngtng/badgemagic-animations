import pytest

import rocket
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH, upright

FLIGHT = range(rocket.LIFTOFF, rocket.FRAMES - rocket.FADE_IN)
BURNING = range(rocket.IGNITION, rocket.FRAMES - rocket.FADE_IN)


def top(number):
    return rocket.PAD_TOP - rocket.risen(number - rocket.LIFTOFF)


def craft(number):
    return rocket.rocket_pixels(top(number)) | rocket.flame_pixels(number)


def on_display(pixels):
    return {(x, y) for x, y in pixels if 0 <= x < rocket.COLUMNS and 0 <= y < rocket.ROWS}


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(rocket.frames())
    assert count == rocket.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_stays_on_the_upright_display():
    assert all(frame == on_display(frame) for frame in rocket.frames())


@pytest.mark.parametrize("side", ["left", "right"])
def test_stays_on_the_badge_when_turned(side):
    flat = [upright(frame, side) for frame in rocket.frames()]
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in flat for x, y in frame)


def test_is_the_same_on_every_run():
    assert rocket.frames() == rocket.frames()


def test_rocket_is_as_wide_as_the_display_and_symmetric():
    assert all(len(row) == rocket.COLUMNS and row == row[::-1] for row in rocket.ROCKET)


def test_rocket_stands_on_the_ground_first():
    first = rocket.frame(0)
    standing = rocket.rocket_pixels(rocket.PAD_TOP)
    assert standing <= first
    assert max(y for _, y in standing) == rocket.GROUND - 1
    assert {(x, rocket.GROUND) for x in range(rocket.COLUMNS)} <= first


def test_nothing_happens_before_ignition():
    assert all(rocket.frame(number) == rocket.frame(0) for number in range(rocket.IGNITION))
    assert all(rocket.flame_pixels(number) == set() for number in range(rocket.IGNITION))


def test_flame_burns_from_ignition_until_the_rocket_is_gone():
    assert 0 < rocket.IGNITION < rocket.LIFTOFF
    assert all(rocket.flame_pixels(number) for number in BURNING)


def test_flame_stays_below_the_nozzle_and_above_the_ground():
    for number in BURNING:
        nozzle = top(number) + len(rocket.ROCKET) - rocket.LEGS - 1
        ground = rocket.GROUND + rocket.sunk(number - rocket.LIFTOFF)
        assert all(nozzle < y < ground for _, y in rocket.flame_pixels(number))


def test_flame_leaves_the_nozzle_only_and_spreads_only_on_the_ground():
    for number in BURNING:
        beside = {(x, y) for x, y in rocket.flame_pixels(number) if x not in rocket.NOZZLE}
        assert number <= rocket.LIFTOFF or not beside
        assert all(y == rocket.GROUND - 1 for _, y in beside)


def test_flame_flickers():
    on_pad = [frozenset(rocket.flame_pixels(number)) for number in range(rocket.IGNITION, rocket.LIFTOFF)]
    changes = sum(before != after for before, after in zip(on_pad, on_pad[1:]))
    assert changes > len(on_pad) // 2


def test_flame_gets_longer_in_flight():
    def length(number):
        rows = [y for _, y in rocket.flame_pixels(number)]
        return max(rows) - min(rows) + 1
    assert max(map(length, FLIGHT)) == rocket.MAX_FLAME > max(map(length, range(rocket.IGNITION, rocket.LIFTOFF)))


def test_speeds_at_their_limits():
    assert rocket.rise_speed(-5) == rocket.rise_speed(0) == 0
    assert rocket.sky_speed(-5) == rocket.sky_speed(0) == 0
    assert rocket.rise_speed(1) == rocket.sky_speed(1) == 1
    assert rocket.sky_speed(10 ** 6) == rocket.MAX_SKY_SPEED


def test_rocket_creeps_while_the_sky_speeds_up():
    cruise = range(1, rocket.CRUISE + 1)
    assert all(rocket.rise_speed(time) <= 1 for time in cruise)
    assert 2 * rocket.risen(rocket.CRUISE) == rocket.CRUISE
    sky = [rocket.sky_speed(time) for time in cruise]
    assert sky == sorted(sky) and sky[-1] > sky[0]
    assert rocket.sunk(rocket.CRUISE) > 3 * rocket.risen(rocket.CRUISE)


def test_rocket_stays_in_sight_for_most_of_the_flight():
    whole = [number for number in FLIGHT if rocket.rocket_pixels(top(number)) <= rocket.frame(number)]
    assert len(whole) > len(FLIGHT) * 2 // 3


def test_rocket_stays_put_until_liftoff():
    assert all(top(number) == rocket.PAD_TOP for number in range(rocket.LIFTOFF + 1))


def test_rocket_never_moves_down_and_leaves_faster_than_it_cruised():
    steps = [top(number - 1) - top(number) for number in FLIGHT[1:]]
    assert min(steps) >= 0
    leaving = steps[rocket.CRUISE:]
    assert leaving == sorted(leaving) and leaving[-1] > 1


def test_every_frame_shows_the_rocket_where_it_has_climbed_to():
    for number in range(rocket.FRAMES - rocket.FADE_IN):
        assert on_display(craft(number)) <= rocket.frame(number)


def test_rocket_is_cut_off_at_the_top_edge_and_then_gone():
    cut = [number for number in FLIGHT if on_display(craft(number)) not in (set(), craft(number))]
    gone = [number for number in FLIGHT if not on_display(craft(number))]
    assert cut and gone
    assert max(cut) < min(gone)
    assert gone == list(range(min(gone), FLIGHT[-1] + 1))


def test_stars_streak_on_alone_for_a_while_after_the_rocket_left():
    alone = [number for number in FLIGHT if not on_display(craft(number))]
    assert len(alone) > rocket.FRAMES // 8
    assert all(rocket.frame(number) for number in alone)


def test_stars_stand_still_as_single_dots_until_liftoff():
    still = rocket.star_pixels(0)
    assert len(still) == len(rocket.stars())
    assert rocket.star_pixels(-rocket.LIFTOFF) == still
    assert all((x, y + 1) not in still for x, y in still)


def test_stars_streak_downwards_in_flight():
    for time in range(1, len(FLIGHT)):
        moved = {(x, y + rocket.sky_speed(time)) for x, y in rocket.star_pixels(time - 1)}
        assert moved <= rocket.star_pixels(time)
    fastest = rocket.star_pixels(len(FLIGHT) - 1)
    assert all((x, y - 1) in fastest or (x, y + 1) in fastest for x, y in fastest)


def test_sky_does_not_run_out_of_stars():
    rows = {y for _, y in on_display(rocket.star_pixels(len(FLIGHT) - 1))}
    assert min(rows) < 2 * rocket.STAR_SPACING


def test_stars_keep_their_distance_from_the_rocket():
    for number in range(rocket.FRAMES - rocket.FADE_IN):
        body = craft(number)
        around = {(x + dx, y + dy) for x, y in body for dx in (-1, 0, 1) for dy in (-1, 0, 1)}
        assert rocket.frame(number) & around <= body | rocket.ground_pixels(number - rocket.LIFTOFF)


def test_ground_sinks_out_of_sight_at_liftoff():
    ground = {(x, rocket.GROUND) for x in range(rocket.COLUMNS)}
    assert ground <= rocket.frame(rocket.LIFTOFF)
    assert not on_display(rocket.ground_pixels(1))


def test_streaks_thin_out_at_the_end_of_the_flight():
    fading = FLIGHT[-rocket.FADE_OUT:]
    whole = [rocket.scene(number - rocket.LIFTOFF) for number in fading]
    shares = [len(rocket.frame(number)) / len(scene) for number, scene in zip(fading, whole)]
    assert all(rocket.frame(number) < scene for number, scene in zip(fading, whole))
    assert shares[0] > 2 * shares[-1] > 0
    assert rocket.frame(fading[0] - 1) == rocket.scene(fading[0] - 1 - rocket.LIFTOFF)


def test_first_frame_builds_up_at_the_end():
    building = rocket.frames()[-rocket.FADE_IN:] + [rocket.frame(0)]
    assert rocket.FADE_IN > 0
    assert all(before < after for before, after in zip(building, building[1:]))
    assert len(building[0]) < len(rocket.frame(0)) / 2


def test_faded_at_its_limits():
    pixels = rocket.frame(0)
    assert rocket.faded(pixels, 0) == set()
    assert rocket.faded(pixels, 1) == pixels
    assert rocket.faded(set(), 0.5) == set()
    assert rocket.faded(pixels, 0.3) <= rocket.faded(pixels, 0.6)


@pytest.mark.parametrize("number", [-1, rocket.FRAMES, rocket.FRAMES + 7])
def test_frame_outside_the_animation_is_rejected(number):
    with pytest.raises(ValueError):
        rocket.frame(number)
