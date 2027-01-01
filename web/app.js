import { CancelledError, decodeFrame, errorText, payload, send, turned } from "./badge.js";
import { encodeFilm } from "./film.js";
import { ledbadgeRoute, sendOverUsb } from "./ledbadge.js";
import { BRIGHTNESSES, GLOW, Player, TOPS, address, animationAt, bluetoothProblem, brightnessWarning, offersUsb, readSettings, settingsText } from "./preview.js";

const LED_ON = "#ff4d2e";
const LED_OFF = "#2b1612";
const SETTINGS_KEY = "badge-settings";
const TITLE = document.title;

const elements = Object.fromEntries(
  [
    "overview", "flat", "upright", "problem",
    "detail", "back", "name", "facts", "description", "preview",
    "speed", "speed-step", "brightness", "brightness-warning", "top", "top-row", "send", "send-usb", "usb-note", "progress", "status",
  ].map((id) => [id, document.getElementById(id)]),
);

let display;
let animations = [];
// The animation whose details are on the page, or null while the overview is.
let current = null;
let sending = false;
// Where the overview was left, to return to the same place.
let overviewScroll = 0;
// Whether the overview is the page before the details, so that going back leads there.
let overviewShown = false;
const settings = storedSettings();

function storedSettings() {
  try {
    return readSettings(localStorage.getItem(SETTINGS_KEY));
  } catch {
    // Without access to the storage the page starts with the defaults.
    return readSettings(null);
  }
}

function storeSettings() {
  try {
    localStorage.setItem(SETTINGS_KEY, settingsText(settings));
  } catch {
    // Without storage the settings just last until the page is closed.
  }
}

// Draws a frame the way the badge is worn: upright animations stand on their short side.
function draw(canvas, frame, upright, dot, glow = 1) {
  const [columns, rows] = upright ? [display.height, display.width] : [display.width, display.height];
  if (canvas.width !== columns * dot || canvas.height !== rows * dot) {
    canvas.width = columns * dot;
    canvas.height = rows * dot;
  }
  const context = canvas.getContext("2d");
  context.clearRect(0, 0, canvas.width, canvas.height);
  for (let y = 0; y < display.height; y++) {
    for (let x = 0; x < display.width; x++) {
      const [column, row] = upright ? [display.height - 1 - y, x] : [x, y];
      context.beginPath();
      context.arc((column + 0.5) * dot, (row + 0.5) * dot, dot * 0.38, 0, 2 * Math.PI);
      context.fillStyle = LED_OFF;
      context.fill();
      if (frame[y * display.width + x]) {
        context.globalAlpha = glow;
        context.fillStyle = LED_ON;
        context.fill();
        context.globalAlpha = 1;
      }
    }
  }
}

function fps() {
  return display.speedFps[settings.speed - 1];
}

const player = new Player();
// The number of the frame on the page, or null if it has to be drawn anew.
let shown = null;

function animate(time) {
  const position = player.advance(time, fps());
  // The screen refreshes far more often than the frame changes, and drawing all animations costs battery.
  if (position !== shown) {
    shown = position;
    if (current) {
      draw(elements.preview, current.frames[position % current.frames.length], current.upright, 16, GLOW[settings.brightness]);
    } else {
      for (const animation of animations) {
        draw(animation.thumbnail, animation.frames[position % animation.frames.length], animation.upright, 8);
      }
    }
  }
  requestAnimationFrame(animate);
}

function choice(container, values, label, key) {
  for (const value of values) {
    const button = document.createElement("button");
    button.type = "button";
    button.textContent = label(value);
    button.addEventListener("click", () => {
      settings[key] = value;
      update();
    });
    container.append(button);
  }
  return () => {
    [...container.children].forEach((button, index) => button.setAttribute("aria-pressed", values[index] === settings[key]));
  };
}

const updates = [
  choice(elements.brightness, BRIGHTNESSES, (value) => `${value} %`, "brightness"),
  choice(elements.top, TOPS, (value) => value, "top"),
];

function update() {
  elements.speed.value = settings.speed;
  elements["speed-step"].textContent = `${settings.speed} of ${elements.speed.max}`;
  updates.forEach((refresh) => refresh());
  const warning = brightnessWarning(settings.brightness);
  elements["brightness-warning"].textContent = warning ?? "";
  elements["brightness-warning"].hidden = warning === null;
  shown = null;
  storeSettings();
}

// Shows the overview or the details, whichever the address asks for.
function route() {
  const previous = current;
  if (!previous) overviewScroll = scrollY;
  current = animationAt(location.hash, animations);
  shown = null;
  elements.overview.hidden = current !== null;
  elements.detail.hidden = current === null;
  document.title = current ? `${current.name} - ${TITLE}` : TITLE;
  if (current) {
    elements.name.textContent = current.name;
    elements.facts.textContent = `Badge worn ${current.upright ? "upright" : "flat"}, ${current.frames.length} frames`;
    elements.description.textContent = current.description;
    elements["top-row"].hidden = !current.upright;
    if (!sending) status("");
    scrollTo(0, 0);
    elements.name.focus({ preventScroll: true });
  } else {
    overviewShown = true;
    scrollTo(0, overviewScroll);
    previous?.card.focus({ preventScroll: true });
  }
}

function status(text, bad = false) {
  elements.status.textContent = text;
  elements.status.classList.toggle("bad", bad);
}

// Sends the animation on the page. transfer gets its frames, a function for the progress and one for other news.
async function upload(transfer) {
  // The page may move on to another animation while this one is sent.
  const animation = current;
  const frames = animation.upright && settings.top === "right" ? animation.frames.map(turned) : animation.frames;
  sending = true;
  refreshSendButtons();
  elements.progress.hidden = false;
  elements.progress.value = 0;
  status("Pick your badge in the list ...");
  try {
    await transfer(frames, (share) => {
      elements.progress.value = share;
      status(`Sending ${animation.name} ... ${Math.round(share * 100)} %`);
    }, status);
    status(`${animation.name} is on the badge.`);
  } catch (error) {
    // Closing the list of devices is no failure worth a red line.
    const cancelled = error instanceof CancelledError;
    status(cancelled ? `Nothing sent. ${error.message}` : `That did not work: ${errorText(error)}`, !cancelled);
  } finally {
    sending = false;
    refreshSendButtons();
    elements.progress.hidden = true;
  }
}

function refreshSendButtons() {
  elements.send.disabled = sending || !navigator.bluetooth;
  elements["send-usb"].disabled = sending;
}

function sendByBluetooth(frames, onProgress, onStatus) {
  const bytes = payload(frames, display, { speed: settings.speed, brightness: settings.brightness });
  const route = ledbadgeRoute(encodeFilm(frames, { fps: fps() }), onStatus);
  return send(bytes, navigator.bluetooth, onProgress, route);
}

function sendByUsb(frames, onProgress) {
  return sendOverUsb(encodeFilm(frames, { fps: fps() }), navigator.serial, onProgress);
}

async function start() {
  const data = await (await fetch("animations.json")).json();
  display = data.display;
  animations = data.animations.map((animation) => {
    const card = document.createElement("a");
    card.className = "card";
    card.href = address(animation.name);
    const thumbnail = document.createElement("canvas");
    const name = document.createElement("span");
    name.textContent = animation.name;
    card.append(thumbnail, name);
    elements[animation.upright ? "upright" : "flat"].append(card);
    return { ...animation, frames: animation.frames.map((hex) => decodeFrame(hex, display)), card, thumbnail };
  });

  elements.speed.addEventListener("input", () => {
    settings.speed = Number(elements.speed.value);
    update();
  });
  elements.send.addEventListener("click", () => upload(sendByBluetooth));
  elements["send-usb"].addEventListener("click", () => upload(sendByUsb));
  elements["send-usb"].hidden = elements["usb-note"].hidden = !offersUsb(navigator);
  refreshSendButtons();
  const problem = bluetoothProblem(navigator.bluetooth, isSecureContext);
  elements.problem.textContent = problem ?? "";
  elements.problem.hidden = problem === null;
  elements.back.addEventListener("click", (event) => {
    if (!overviewShown) return;
    event.preventDefault();
    history.back();
  });
  history.scrollRestoration = "manual";
  addEventListener("hashchange", route);
  update();
  route();
  requestAnimationFrame(animate);
}

start().catch((error) => {
  elements.problem.textContent = `Could not load the animations: ${error.message}`;
  elements.problem.hidden = false;
});
