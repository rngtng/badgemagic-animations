// What the page decides without touching the document: its settings, the pace of the preview, and what to say
// when Bluetooth is missing.

export const SPEEDS = 8;
export const DEFAULTS = { speed: 7, brightness: 50, top: "left" };
// For a badge worn upright: the end of the display that points up.
export const TOPS = ["left", "right"];
// How strongly a lit LED covers the dark one in the preview. The eye sees a quarter of the light as more than
// a quarter as bright, so the steps are closer together than the percentages.
export const GLOW = { 25: 0.4, 50: 0.6, 75: 0.8, 100: 1 };
export const BRIGHTNESSES = Object.keys(GLOW).map(Number);

// At 25 percent some badges show only garbage, their own Bluetooth sign included, until they are sent something
// brighter: https://github.com/fossasia/led-name-badge-ls32/issues/10
const GARBLING_BRIGHTNESS = 25;
// Goes up when stored settings have to be read differently. Those without one are from when 25 percent was the default.
const REVISION = 2;

const VALID = {
  speed: (value) => Number.isInteger(value) && value >= 1 && value <= SPEEDS,
  brightness: (value) => BRIGHTNESSES.includes(value),
  top: (value) => TOPS.includes(value),
};

// The settings from their stored text. Whatever is missing or cannot be used falls back to its default.
export function readSettings(text) {
  let stored;
  try {
    stored = JSON.parse(text) ?? {};
  } catch {
    stored = {};
  }
  // Nobody can tell whether it was chosen or just the old default, so it is dropped once.
  if (stored.revision !== REVISION && stored.brightness === GARBLING_BRIGHTNESS) delete stored.brightness;
  return Object.fromEntries(
    Object.entries(DEFAULTS).map(([key, fallback]) => [key, VALID[key](stored[key]) ? stored[key] : fallback]),
  );
}

// The text to store settings as, for readSettings.
export function settingsText(settings) {
  return JSON.stringify({ ...settings, revision: REVISION });
}

// What to know before sending at a brightness, or null if there is nothing.
export function brightnessWarning(brightness) {
  if (brightness !== GARBLING_BRIGHTNESS) return null;
  return `Some badges show only garbage at ${GARBLING_BRIGHTNESS} %. If yours does, send again with 50 % or more.`;
}

// Each animation has an address of its own, so that the back button leads to the overview.
export function address(name) {
  return `#/${encodeURIComponent(name)}`;
}

// The animation an address stands for, or null for the overview.
export function animationAt(hash, animations) {
  return animations.find((animation) => address(animation.name) === hash) ?? null;
}

// Counts the frames played, so that a new speed goes on from the frame shown instead of jumping.
export class Player {
  #played = 0;
  #last;

  // The number of the frame to show at a time in milliseconds.
  advance(time, fps) {
    this.#played += ((time - (this.#last ?? time)) / 1000) * fps;
    this.#last = time;
    return Math.floor(this.#played);
  }
}

// Why nothing can be sent, or null if it can. Browsers hide Bluetooth from pages that did not come over HTTPS,
// so there another browser would not help.
export function bluetoothProblem(bluetooth, secure) {
  if (bluetooth) return null;
  if (!secure) return "Browsers only allow Bluetooth over HTTPS. Open this page with https:// at the start of its address.";
  return "This browser cannot use Bluetooth. Use Chrome on Android or a computer, or the Bluefy browser on an iPhone.";
}

// Whether to offer sending over USB. Chrome on Android has the interface too, but does not list the badge on
// most phones, so Bluetooth is the way there.
export function offersUsb({ serial, bluetooth, userAgent }) {
  return Boolean(serial) && !(bluetooth && /Android/.test(userAgent));
}
