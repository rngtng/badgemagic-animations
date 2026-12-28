# Badge animations

Animations for the 44x11 LED name badge with its original firmware.

| Animation | Worn | What it shows |
| --- | --- | --- |
| `chomper` | flat | A chomper eats the letters A, F and D and lets a few little puffs go. Then the badge says that they are gone. |
| `dog` | flat | A dog trots in, leaves a steaming pile behind and trots out. |
| `handshake` | flat | Two hosts shake hands over TCP, lose a packet and send it again. |
| `hexcount` | flat | A hex counter with the same number as binary lights. |
| `life` | flat | Gliders of Conway's Game of Life fly across the display. |
| `loading` | flat | A progress bar races to 99 %, hangs and drops back. |
| `scope` | flat | An oscilloscope trace turns from sine to square to sawtooth. |
| `terminal` | flat | `rm -rf /` is typed, the display falls apart and ends in a segfault. |
| `automaton` | upright | Sierpinski triangles grow from a cellular automaton. |
| `fire` | upright | The demoscene fire effect: embers below, flames and sparks above. |
| `helix` | upright | A DNA double helix turns. |
| `rain` | upright | Code rain. |
| `rocket` | upright | A rocket lifts off and creeps up while the stars streak past faster and faster. |
| `sand` | upright | An hourglass runs through. |
| `stack` | upright | Stack frames pile up until the stack overflows. |

Needs [Task](https://taskfile.dev), [uv](https://docs.astral.sh/uv/) and git. The upload uses the
[FOSSASIA upload tool](https://github.com/fossasia/led-name-badge-ls32), which `task` fetches by itself.

| Command | What it does |
| --- | --- |
| `task` | Render the animation and send it to the badge connected over USB |
| `task list` | List the animations |
| `task play` | Play the animation in the terminal, no badge needed. Stop with Ctrl-C |
| `task preview` | Print the frames as the upload tool reads them, no badge needed |
| `task generate` | Only render the images in `build/` |
| `task test` | Run the tests |

Unplug the badge to watch the animation, while plugged in it may only show that it is charging.

Settings are passed along, for example `task ANIMATION=rain TOP=right`:

| Setting | Values |
| --- | --- |
| `ANIMATION` | One of the animations above |
| `TOP` | `left` or `right`: the end of the display that points up, for the animations worn upright |
| `SPEED` | 1 (slow) to 8 (fast) |
| `BRIGHTNESS` | 25, 50, 75 or 100 percent |

The badge holds one animation at a time. The original firmware plays only 10 frames per message, so an
animation is spread over several messages, which the badge plays one after another.

A new animation is a module with a `frames()` function, listed in `render.py`.
