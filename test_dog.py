import pytest

import dog
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH

PILE = dog.sprite_pixels(dog.PILE[-1], dog.PILE_LEFT)


def columns(pixels):
    return [x for x, _ in pixels]


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(dog.frames())
    assert count == dog.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_stays_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in dog.frames() for x, y in frame)


def test_is_the_same_on_every_run():
    assert dog.frames() == dog.frames()


def test_all_pictures_of_the_dog_have_one_size_and_stand_on_the_ground():
    sprites = dog.STRIDE + dog.STRAIN
    assert {len(sprite) for sprite in sprites} == {len(dog.STRIDE[0])}
    assert {len(row) for sprite in sprites for row in sprite} == {len(dog.STRIDE[0][0])}
    assert all("#" in sprite[-1] for sprite in sprites)
    assert len(dog.STRIDE[0]) <= HEIGHT


def test_display_is_empty_at_the_start():
    assert dog.frame(0) == set()


def test_dog_trots_in_from_the_left_and_stops_at_the_spot():
    lefts = [min(columns(dog.dog_pixels(number))) for number in range(dog.ENTERED + 1)]
    assert all(after - before == dog.STEP for before, after in zip(lefts, lefts[1:]))
    assert lefts[0] < 0 and lefts[-1] == dog.SPOT
    assert all(min(columns(dog.dog_pixels(number))) == dog.SPOT for number in range(dog.ENTERED, dog.LEAVING))


def test_legs_move_while_the_dog_trots():
    shapes = [frozenset((x - dog.STEP * number, y) for x, y in dog.dog_pixels(number)) for number in range(4)]
    assert shapes[0] == shapes[2] != shapes[1] == shapes[3]


def test_dog_squats_lower_than_it_stands():
    def rump(number):
        return min(y for x, y in dog.dog_pixels(number) if x == dog.SPOT + 2)
    assert rump(dog.SQUATTING) > rump(dog.SQUATTING - 1) == rump(dog.DONE)


def test_pile_appears_only_under_the_squatting_dog_and_only_grows():
    stages = [dog.pile_stage(number) for number in range(dog.FRAMES)]
    first = next(number for number, stage in enumerate(stages) if stage is not None)
    assert dog.SQUATTING < first < dog.DONE
    grown = [stage for stage in stages if stage is not None]
    assert grown == sorted(grown) and grown[0] == 0
    assert stages[dog.DONE] == len(dog.PILE) - 1


def test_pile_lies_behind_the_dog_and_stays_there():
    assert max(columns(PILE)) < dog.SPOT
    assert all(PILE <= dog.frame(number) for number in range(dog.DONE, dog.FRAMES - dog.FADE))


def test_pile_steams_once_it_is_finished():
    assert all(not dog.steam_pixels(number) for number in range(dog.SQUATTING + dog.PUSH * len(dog.PILE)))
    steaming = [dog.steam_pixels(number) for number in range(dog.DONE, dog.FRAMES)]
    assert all(steaming)
    assert all(y < min(y for _, y in PILE) for steam in steaming for _, y in steam)
    assert len(set(map(frozenset, steaming))) > 1


def test_dog_trots_out_to_the_right():
    lefts = [min(columns(dog.dog_pixels(number))) for number in range(dog.LEAVING, dog.FRAMES)]
    assert all(after - before == dog.STEP for before, after in zip(lefts, lefts[1:]))
    gone = next(number for number in range(dog.LEAVING, dog.FRAMES) if lefts[number - dog.LEAVING] >= WIDTH)
    assert gone < dog.FRAMES - dog.FADE
    assert all(max(columns(dog.frame(number))) < dog.SPOT for number in range(gone, dog.FRAMES))


def test_pile_fades_before_the_next_dog_comes():
    fading = [dog.frame(number) for number in range(dog.FRAMES - dog.FADE, dog.FRAMES)]
    assert all(after <= before for before, after in zip(fading, fading[1:]))
    assert len(fading[-1]) < len(PILE) / 2
    assert not PILE <= fading[0]


@pytest.mark.parametrize("number", [-1, dog.FRAMES, dog.FRAMES + 5])
def test_frame_outside_the_animation_is_rejected(number):
    with pytest.raises(ValueError):
        dog.frame(number)
