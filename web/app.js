import { decodeFrame, errorText, payload, send, turned } from "./badge.js";

const BRIGHTNESSES = [25, 50, 75, 100];
// For a badge worn upright: the end of the display that points up.
const TOPS = ["left", "right"];
const LED_ON = "#ff4d2e";
const LED_OFF = "#2b1612";
// How strongly a lit LED covers the dark one in the preview. The eye sees a quarter of the light as more than
// a quarter as bright, so the steps are closer together than the percentages.
const GLOW = { 25: 0.4, 50: 0.6, 75: 0.8, 100: 1 };
const SETTINGS_KEY = "badge-settings";

const elements = Object.fromEntries(
  ["preview", "speed", "speed-step", "brightness", "top", "top-row", "send", "progress", "status", "animations"].map((id) => [
    id,
    document.getElementById(id),
  ]),
);

let display;
let animations = [];
const settings = { animation: null, speed: 7, brightness: 25, top: "left", ...storedSettings() };

function storedSettings() {
  try {
    return JSON.parse(localStorage.getItem(SETTINGS_KEY)) ?? {};
  } catch {
    return {};
  }
}

function storeSettings() {
  try {
    localStorage.setItem(SETTINGS_KEY, JSON.stringify(settings));
  } catch {
    // Without storage the settings just last until the page is closed.
  }
}

function selected() {
  return animations.find((animation) => animation.name === settings.animation) ?? animations[0];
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

// Frames played so far. Counted up, so that a new speed goes on from the frame shown instead of jumping.
let played = 0;
let lastTime;

function animate(time) {
  played += ((time - (lastTime ?? time)) / 1000) * fps();
  lastTime = time;
  const position = Math.floor(played);
  const current = selected();
  draw(elements.preview, current.frames[position % current.frames.length], current.upright, current.upright ? 10 : 16, GLOW[settings.brightness]);
  for (const animation of animations) {
    draw(animation.thumbnail, animation.frames[position % animation.frames.length], animation.upright, 6);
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
  elements["top-row"].hidden = !selected().upright;
  updates.forEach((refresh) => refresh());
  for (const animation of animations) {
    animation.card.setAttribute("aria-pressed", animation === selected());
  }
  storeSettings();
}

function status(text, bad = false) {
  elements.status.textContent = text;
  elements.status.classList.toggle("bad", bad);
}

async function upload() {
  const current = selected();
  const frames = current.upright && settings.top === "right" ? current.frames.map(turned) : current.frames;
  elements.send.disabled = true;
  elements.progress.hidden = false;
  elements.progress.value = 0;
  status("Pick your badge in the list ...");
  try {
    const bytes = payload(frames, display, { speed: settings.speed, brightness: settings.brightness });
    await send(bytes, navigator.bluetooth, (share) => {
      elements.progress.value = share;
      status(`Sending ${current.name} ... ${Math.round(share * 100)} %`);
    });
    status(`${current.name} is on the badge.`);
  } catch (error) {
    // Closing the list of devices is no failure worth a red line.
    const cancelled = error?.name === "NotFoundError";
    status(cancelled ? "Nothing sent." : `That did not work: ${errorText(error)}`, !cancelled);
  } finally {
    elements.send.disabled = false;
    elements.progress.hidden = true;
  }
}

async function start() {
  const data = await (await fetch("animations.json")).json();
  display = data.display;
  animations = data.animations.map((animation) => {
    const card = document.createElement("button");
    card.type = "button";
    card.className = "card";
    const thumbnail = document.createElement("canvas");
    const name = document.createElement("span");
    name.textContent = animation.name;
    const worn = document.createElement("small");
    worn.textContent = `${animation.upright ? "upright" : "flat"}, ${animation.frames.length} frames`;
    card.append(thumbnail, name, worn);
    card.addEventListener("click", () => {
      settings.animation = animation.name;
      update();
      scrollTo({ top: 0, behavior: "smooth" });
    });
    elements.animations.append(card);
    return { ...animation, frames: animation.frames.map((hex) => decodeFrame(hex, display)), card, thumbnail };
  });

  elements.speed.addEventListener("input", () => {
    settings.speed = Number(elements.speed.value);
    update();
  });
  elements.send.addEventListener("click", upload);
  if (navigator.bluetooth) {
    elements.send.disabled = false;
  } else {
    status("This browser cannot use Bluetooth. Use Chrome on Android or a computer, or the Bluefy browser on an iPhone.", true);
  }
  update();
  requestAnimationFrame(animate);
}

start().catch((error) => status(`Could not load the animations: ${error.message}`, true));
