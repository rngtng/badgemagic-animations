# Badge animations

Animations for the 44x11 LED name badge with its original firmware.

| Animation | What it shows |
| --- | --- |
| `chomper` | A chomper eats the letters A, F and D and lets a few little puffs go. Then the badge says that they are gone. |
| `rain` | Code rain, for a badge worn upright. |

Needs [Task](https://taskfile.dev), [uv](https://docs.astral.sh/uv/) and git. The upload uses the
[FOSSASIA upload tool](https://github.com/fossasia/led-name-badge-ls32), which `task` fetches by itself.

| Command | What it does |
| --- | --- |
| `task` | Render the animation and send it to the badge connected over USB |
| `task preview` | Print the frames in the terminal, no badge needed |
| `task generate` | Only render the images in `build/` |
| `task test` | Run the tests |

Unplug the badge to watch the animation, while plugged in it may only show that it is charging.

Settings are passed along, for example `task ANIMATION=rain TOP=right`:

| Setting | Values |
| --- | --- |
| `ANIMATION` | One of the animations above |
| `TOP` | `left` or `right`: the end of the display that points up when the badge is worn upright |
| `SPEED` | 1 (slow) to 8 (fast) |
| `BRIGHTNESS` | 25, 50, 75 or 100 percent |

The badge holds one animation at a time. The original firmware plays only 10 frames per message, so an
animation is spread over several messages, which the badge plays one after another.

A new animation is a module with a `frames()` function, listed in `render.py`.
