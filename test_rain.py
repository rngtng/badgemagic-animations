import rain


def test_fills_the_memory_of_the_badge():
    assert len(rain.frames()) == rain.FRAMES == rain.MAX_FRAMES


def test_stays_on_the_upright_display():
    assert all(0 <= x < rain.COLUMNS and 0 <= y < rain.ROWS for frame in rain.frames() for x, y in frame)


def test_loops_without_a_jump():
    assert rain.frame(rain.FRAMES) == rain.frame(0)
    assert rain.frame(rain.FRAMES + 1) == rain.frame(1)


def test_is_the_same_on_every_run():
    assert rain.frames() == rain.frames()


def test_every_column_rains():
    lit_columns = {x for frame in rain.frames() for x, _ in frame}
    assert lit_columns == set(range(rain.COLUMNS))


def test_drops_fall_down():
    for stream in rain.streams():
        heads = [stream.head(number) for number in range(rain.FRAMES + 1)]
        steps = {(b - a) % stream.cycle for a, b in zip(heads, heads[1:])}
        assert steps <= {0, stream.rows} and stream.rows in steps


def test_head_of_a_drop_is_lit_and_the_gap_before_the_next_one_is_dark():
    columns = rain.streams()
    for number in (0, 7, 33):
        lit = rain.frame(number)
        for x, stream in enumerate(columns):
            head = stream.head(number)
            if head < rain.ROWS:
                assert (x, head) in lit
            below = (head + 1) % stream.cycle
            if below < rain.ROWS and stream.cycle - 1 > stream.tail:
                assert (x, below) not in lit
