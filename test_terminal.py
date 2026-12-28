import pytest

import terminal
from display import FRAMES_PER_MESSAGE, HEIGHT, MAX_FRAMES, WIDTH

LINE = terminal.PROMPT + terminal.COMMAND


def test_fills_the_memory_of_the_badge_with_whole_messages():
    assert len(terminal.frames()) == MAX_FRAMES
    assert len(terminal.frames()) % FRAMES_PER_MESSAGE == 0


def test_stays_on_the_display():
    assert all(0 <= x < WIDTH and 0 <= y < HEIGHT for frame in terminal.frames() for x, y in frame)


def test_is_the_same_on_every_run():
    assert terminal.frames() == terminal.frames()


def test_starts_with_the_prompt_and_a_lit_cursor():
    prompt = terminal.text_pixels(terminal.PROMPT)
    assert terminal.frames()[0] == prompt | terminal.cursor_pixels(terminal.PROMPT)
    assert terminal.frames()[0] != prompt


def test_text_is_typed_one_character_at_a_time():
    typed = [count for count, _ in terminal.keystrokes()]
    assert typed[0] == 0 and typed[-1] == len(terminal.COMMAND)
    assert {b - a for a, b in zip(typed, typed[1:])} == {0, 1}
    assert all(typed.count(count) >= terminal.FRAMES_PER_KEY for count in range(len(terminal.COMMAND) + 1))


def test_frames_show_what_was_typed():
    for frame, (typed, cursor) in zip(terminal.frames(), terminal.keystrokes()):
        assert frame == terminal.screen(typed, cursor)
        assert terminal.text_pixels(terminal.PROMPT + terminal.COMMAND[:typed]) <= frame


def test_cursor_blinks_while_nobody_types_and_stays_lit_while_typing():
    waiting = [cursor for typed, cursor in terminal.keystrokes() if typed == 0]
    assert True in waiting and False in waiting
    assert all(cursor for typed, cursor in terminal.keystrokes() if 0 < typed < len(terminal.COMMAND))


def test_cursor_stands_right_behind_the_text():
    for typed in range(len(terminal.COMMAND) + 1):
        text = terminal.PROMPT + terminal.COMMAND[:typed]
        columns = {x for x, _ in terminal.cursor_pixels(text)}
        assert min(columns) == terminal.text_width(text) + terminal.LETTER_GAP
        assert not terminal.cursor_pixels(text) & terminal.text_pixels(text)


def test_cursor_of_an_empty_line_stands_at_the_left_edge():
    assert terminal.text_pixels("") == set()
    assert min(x for x, _ in terminal.cursor_pixels("")) == 0


def test_decay_starts_with_the_whole_line_and_ends_empty():
    steps = list(terminal.decay())
    assert steps[0] == (terminal.text_pixels(LINE), set())
    assert steps[-1] == (set(), set())
    assert steps[-2] != (set(), set())


def test_decay_only_removes_pixels_from_the_line():
    previous = terminal.text_pixels(LINE)
    for standing, _ in terminal.decay():
        assert standing <= previous
        previous = standing


def test_loose_pixels_only_fall_down_their_column():
    line = terminal.text_pixels(LINE)
    previous = set()
    for standing, falling in terminal.decay():
        gone = line - standing
        assert all(any(gx == x and gy < y for gx, gy in gone) for x, y in falling)
        assert len(falling) <= len(gone)
        # Whatever fell a frame ago is a row lower now, or has left the display.
        assert {(x, y + 1) for x, y in previous if y + 1 < HEIGHT} <= falling
        previous = falling


def test_command_crumbles_before_the_prompt():
    loose = terminal.loosening()
    prompt = terminal.text_pixels(terminal.PROMPT)
    assert set(loose) == terminal.text_pixels(LINE)
    assert max(loose[pixel] for pixel in set(loose) - prompt) <= min(loose[pixel] for pixel in prompt)
    assert 1 <= min(loose.values()) and max(loose.values()) <= terminal.LOOSEN_FRAMES


def test_error_closes_the_animation_and_the_loop_restarts_from_a_dark_display():
    frames = terminal.frames()
    error = terminal.centered(terminal.ERROR)
    shown = slice(-terminal.ERROR_FRAMES - terminal.REBOOT_FRAMES, -terminal.REBOOT_FRAMES)
    assert frames[shown] == [error] * terminal.ERROR_FRAMES
    assert frames[shown.start - 1] == set()
    assert frames[-terminal.REBOOT_FRAMES:] == [set()] * terminal.REBOOT_FRAMES


def test_texts_fit_the_display():
    assert terminal.text_width(LINE) + terminal.LETTER_GAP + terminal.CURSOR_WIDTH <= WIDTH
    columns = [x for x, _ in terminal.centered(terminal.ERROR)]
    assert 0 <= min(columns) and max(columns) < WIDTH
    assert abs(min(columns) - (WIDTH - 1 - max(columns))) <= 1


def test_letters_are_as_high_as_the_font_and_differ_from_each_other():
    for rows in terminal.FONT.values():
        assert len(rows) == terminal.FONT_HEIGHT
        assert len({len(row) for row in rows}) == 1
    assert len({tuple(rows) for rows in terminal.FONT.values()}) == len(terminal.FONT)


def test_text_with_a_character_missing_from_the_font_is_rejected():
    with pytest.raises(KeyError):
        terminal.text_pixels("rm -rf ~")


def test_text_wider_than_the_display_is_rejected():
    with pytest.raises(ValueError):
        terminal.text_pixels(terminal.ERROR + terminal.ERROR)
    with pytest.raises(ValueError):
        terminal.text_pixels(terminal.ERROR, WIDTH - terminal.text_width(terminal.ERROR) + 1)
    with pytest.raises(ValueError):
        terminal.text_pixels(terminal.ERROR, -1)


def test_cursor_without_room_behind_the_text_is_rejected():
    with pytest.raises(ValueError):
        terminal.cursor_pixels(LINE + " ")
