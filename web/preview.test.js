import assert from "node:assert/strict";
import { test } from "node:test";

import { payload } from "./badge.js";
import { BRIGHTNESSES, DEFAULTS, GLOW, Player, SPEEDS, address, animationAt, bluetoothProblem, brightnessWarning, readSettings, settingsText } from "./preview.js";

test("readSettings returns what was stored", () => {
  const settings = { speed: 3, brightness: 100, top: "right" };
  assert.deepEqual(readSettings(JSON.stringify(settings)), settings);
});

test("readSettings falls back to the defaults without usable text", () => {
  for (const text of [null, "", "{", "null", "5", "[]", '"text"']) assert.deepEqual(readSettings(text), DEFAULTS);
});

test("readSettings replaces only the values that cannot be used", () => {
  for (const speed of [0, 9, 2.5, "7", null]) {
    assert.deepEqual(readSettings(JSON.stringify({ speed, top: "right" })), { ...DEFAULTS, top: "right" });
  }
  assert.deepEqual(readSettings('{"brightness":60,"top":"up","old":true,"speed":2}'), { ...DEFAULTS, speed: 2 });
});

test("readSettings drops 25 percent once, which was the default and garbles some badges", () => {
  assert.deepEqual(readSettings('{"speed":3,"brightness":25,"top":"right"}'), { speed: 3, brightness: 50, top: "right" });
  const chosen = { speed: 3, brightness: 25, top: "right" };
  assert.deepEqual(readSettings(settingsText(chosen)), chosen);
});

test("only 25 percent comes with a warning, and it is not the default", () => {
  assert.deepEqual(BRIGHTNESSES.filter(brightnessWarning), [25]);
  assert.equal(brightnessWarning(DEFAULTS.brightness), null);
});

test("animationAt finds the animation of an address and shows the overview for any other", () => {
  const animations = [{ name: "cat" }, { name: "two words" }];
  for (const animation of animations) assert.equal(animationAt(address(animation.name), animations), animation);
  for (const hash of ["", "#", "#/", "#cat", "#/nope", "#/%"]) assert.equal(animationAt(hash, animations), null);
});

test("the badge knows every speed and brightness on offer", () => {
  const display = { width: 44, height: 11, framePitch: 48, framesPerMessage: 10, maxMessages: 8 };
  const frame = new Array(44 * 11).fill(false);
  for (const brightness of BRIGHTNESSES) payload([frame], display, { speed: SPEEDS, brightness });
  assert.throws(() => payload([frame], display, { speed: SPEEDS + 1, brightness: 25 }));
});

test("the preview gets brighter with every step", () => {
  const glows = BRIGHTNESSES.map((brightness) => GLOW[brightness]);
  assert.ok(glows[0] > 0 && glows.at(-1) === 1);
  assert.ok(glows.every((glow, index) => index === 0 || glow > glows[index - 1]));
});

test("Player starts at the first frame and keeps the pace", () => {
  const player = new Player();
  assert.equal(player.advance(5000, 2), 0);
  assert.equal(player.advance(5400, 2), 0);
  assert.equal(player.advance(5500, 2), 1);
  assert.equal(player.advance(7000, 2), 4);
});

test("Player goes on from the frame shown when the speed changes", () => {
  const player = new Player();
  player.advance(0, 7.5);
  const shown = player.advance(60000, 7.5);
  assert.equal(shown, 450);
  assert.equal(player.advance(60000, 15), shown);
  assert.equal(player.advance(61000, 15), shown + 15);
});

test("bluetoothProblem blames the address before the browser", () => {
  assert.equal(bluetoothProblem({}, true), null);
  assert.match(bluetoothProblem(undefined, false), /https:\/\//);
  assert.match(bluetoothProblem(undefined, true), /Chrome/);
});
