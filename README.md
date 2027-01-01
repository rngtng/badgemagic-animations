# Badge animations

**[Open the web app](https://www.rngtng.com/badgemagic-animations/)** to watch all animations.

Animations for the 44x11 LED name badge, with its original firmware or with
[ledbadge](https://github.com/LeonKohli/ledbadge).

## Make a new animation

Describe it, and [Claude Code](https://claude.com/claude-code) draws it:

1. Open this repository, or your fork of it, in Claude Code.
2. Say what you want to see:
   ```
   /new-animation a cat chases a laser dot and falls asleep
   ```
3. Look at the preview, ask for changes until you like it, and let Claude open the pull request.

Once the pull request is merged, the animation is in the web app.

By hand it is a module with `PORTRAIT` and a `frames()` function, listed in `render.py`, and a test beside
it. [`loading.py`](loading.py) is a good example, and
[the skill](.claude/skills/new-animation/SKILL.md) describes the rules.

## Send one to the badge

**Over USB, original firmware:** needs [Task](https://taskfile.dev), [uv](https://docs.astral.sh/uv/) and git. Unplug the badge
afterwards to watch the animation.

```
task ANIMATION=rain
```

| Setting | Values |
| --- | --- |
| `ANIMATION` | A name from `task list` |
| `TOP` | `left` or `right`: the end that points up, for animations worn upright |
| `SPEED` | 1 (slow) to 8 (fast) |
| `BRIGHTNESS` | 25, 50, 75 or 100 percent. Some badges show only garbage at 25; send again with 50 or more |

**Over Bluetooth:** use the web app in Chrome on Android or on a computer, or in Bluefy on an iPhone. Browsers
only allow Bluetooth over HTTPS or from localhost; `task serve` runs the app on http://localhost:8000. The app
finds out by itself which firmware the badge has.

### Badges with the ledbadge firmware

The web app also has a button to send over USB, in browsers with Web Serial such as Chrome on a computer.
`task` cannot send to this firmware.

- An animation replaces the film stored on the badge. Name and patterns stay.
- Set the brightness on the badge, the app does not change it.
- Bluetooth needs pairing once: hold the top button of the badge for the menu, open Phone, send, compare the six
  digits on both, confirm them on your device and press the side button of the badge. On Windows and Linux, pair it
  in the Bluetooth settings of the system first.
- If a badge that got another firmware is not recognized, remove it in the Bluetooth settings of your device.
- If the badge is in use, close other tabs and programs connected to it, such as ledbadge.vercel.app. On Linux, your
  user needs access to serial ports to send over USB.

## Develop

`task play ANIMATION=rain` plays an animation in the terminal, `task test` runs the tests (needs Node), and
`task --list` shows the rest.

The upload with `task` uses the [FOSSASIA upload tool](https://github.com/fossasia/led-name-badge-ls32), which `task`
fetches by itself.

`web/film.js` is a port of the film encoder of ledbadge, under the [Apache License 2.0](web/LICENSE-ledbadge.txt).
To check its test decoder against a film from elsewhere, run `FILM=path/to/bad_apple.film task test`.
