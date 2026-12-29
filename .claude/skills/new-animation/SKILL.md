---
name: new-animation
description: Create a new LED badge animation, or change an existing one, from a description in plain words, preview it and open a pull request. Use when someone asks for a new animation, new frames or a new badge motif in this repository.
---

# New badge animation

Turn the description into an animation. The person may not program: choose sensible defaults, show pictures
rather than code, and ask only if the idea itself is unclear.

## Limits

- 44x11 pixels, each on or off, no grey. `display.faded` dissolves a frame instead of dimming it.
- At most 80 frames (`MAX_FRAMES`), and a multiple of 10 (`FRAMES_PER_MESSAGE`).
- Speed 7, the default, plays 7.5 frames per second, so 80 frames last about 11 seconds.
- It loops: the last frame has to lead into the first, or the cut has to be intended.
- Few pixels: bold silhouettes, one idea, at least one dark pixel between shapes. Hold what has to be read.

## Steps

1. Work on a branch of its own, started from the latest `main`.
2. Read `display.py` and an animation close to the idea: `dog.py` for sprites, `loading.py` for text and
   numbers, `rain.py` for an upright one with chance in it.
3. Write `<name>.py`, a short lowercase name that is no module of Python's:
   - a docstring of one line that says what is seen,
   - `PORTRAIT`: `False` for a badge lying flat, 44 columns by 11 rows; `True` for one worn upright, 11
     columns by 44 rows. Draw upright ones upright, `render.py` turns them,
   - `frames()`: a list of sets of lit pixels `(column, row)`, counted from the top left. It returns the
     same on every run, so seed `random.Random`.
4. Add the module to the imports and to `ANIMATIONS` in `render.py`.
5. Look at it, and do not skip this:
   ```
   uv run --with pillow .claude/skills/new-animation/sheet.py <name>
   ```
   This writes `build/<name>.png`, all frames numbered, and `build/<name>.gif`, at the badge's pace. Open the
   PNG. Is the motif recognisable, the movement smooth, the loop clean? Fix it and look again.
6. Write `test_<name>.py`: frames stay on the display, fill whole messages, are the same on every run, and
   what makes this animation work, for example that the loop closes. `test_loading.py` shows the style.
7. Run the tests: `task test`, or without Task
   `uv run --with pillow --with pytest pytest -q && node --test web/badge.test.js`.
8. Show the person the GIF and describe the animation in a sentence or two. Change it until they are happy.
9. Once they are, commit, push and open a pull request to `main` with what is seen, how the badge is worn and
   the number of frames. Without write access, push to their fork. Merging publishes it in the web app; leave
   that to a person.

One animation per pull request. Leave the other animations alone.
