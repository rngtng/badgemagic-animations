# Badge chomper

Animation for the 44x11 LED name badge: a chomper eats the letters A, F and D and lets a few little puffs go. Then the badge says that they are gone.

Needs [Task](https://taskfile.dev), [uv](https://docs.astral.sh/uv/) and git. The upload uses the
[FOSSASIA upload tool](https://github.com/fossasia/led-name-badge-ls32), which `task` fetches by itself.

| Command | What it does |
| --- | --- |
| `task` | Render the animation and send it to the badge connected over USB |
| `task preview` | Print the frames in the terminal, no badge needed |
| `task generate` | Only render the images in `build/` |
| `task test` | Run the tests |

Unplug the badge to watch the animation, while plugged in it may only show that it is charging.

The original firmware plays only 10 frames per message, so the animation is spread over several messages,
which the badge plays one after another.

Speed (1 slow to 8 fast) and brightness (25, 50, 75 or 100 percent) can be passed along:
`task SPEED=6 BRIGHTNESS=50`. Letters and positions are set at the top of `chomper.py`.
