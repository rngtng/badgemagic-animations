import toast
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH


def test_frames_stay_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in toast.frames() for x, y in frame)


def test_frames_fill_whole_messages_and_fit_the_badge():
    count = len(toast.frames())
    assert count == toast.FRAMES
    assert count % FRAMES_PER_MESSAGE == 0 and 0 < count <= MAX_FRAMES


def test_is_the_same_on_every_run():
    assert toast.frames() == toast.frames()


def test_glasses_mirror_each_other():
    for number in range(toast.WORD_START):
        frame = toast.frame(number)
        assert toast.mirrored(frame) == frame


def test_glasses_touch_only_for_the_clink():
    lefts = [toast.left_column(number) for number in range(toast.FRAMES)]
    touching = [number for number, left in enumerate(lefts) if left == toast.TOUCH]
    assert touching[0] == toast.CLINK and touching == list(range(touching[0], touching[-1] + 1))
    assert max(lefts) == toast.TOUCH and 2 * (toast.TOUCH + toast.GLASS_WIDTH) == WIDTH


def test_sparks_fly_from_the_clink_on():
    assert not toast.spark_pixels(-1) and not toast.spark_pixels(toast.SPARK_FRAMES)
    assert all(toast.spark_pixels(age) for age in range(toast.SPARK_FRAMES - 1))


def test_word_is_held_and_keeps_clear_of_the_glasses():
    word = toast.word_pixels()
    halo = {(x + dx, y) for x, y in word for dx in (-1, 0, 1)}
    held = [number for number in range(toast.FRAMES) if word <= toast.frame(number)]
    assert len(held) >= 20
    for number in range(toast.WORD_START, toast.FRAMES):
        glass = toast.glass_pixels(toast.left_column(number), number)
        assert not halo & (glass | toast.mirrored(glass))


def test_loop_closes():
    assert toast.left_column(toast.FRAMES - 1) == toast.left_column(0)
    assert toast.FRAMES % len(toast.BUBBLE_WAY) == 0
