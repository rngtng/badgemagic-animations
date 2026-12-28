# Badge chomper

Animation for the 44x11 LED name badge: a chomper eats the letters A, F and D.

Needs [Task](https://taskfile.dev), [uv](https://docs.astral.sh/uv/) and git. The upload uses the
[FOSSASIA upload tool](https://github.com/fossasia/led-name-badge-ls32), which `task` fetches by itself.

| Command | What it does |
| --- | --- |
| `task` | Render the animation and send it to the badge connected over USB |
| `task preview` | Print the frames in the terminal, no badge needed |
| `task generate` | Only render `build/chomper.gif` |
| `task test` | Run the tests |

Unplug the badge to watch the animation, while plugged in it may only show that it is charging.

Too fast or too slow? Pass a speed from 1 (slow) to 8 (fast): `task SPEED=2`.

Letters and positions are set at the top of `chomper.py`.
