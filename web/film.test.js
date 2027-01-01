import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { readFileSync } from "node:fs";
import { test } from "node:test";

import { decodeFrame } from "./badge.js";
import { crc32 } from "./crc32.js";
import { HEIGHT, MAX_PICTURES, WIDTH, encodeFilm, timing } from "./film.js";

const PIXELS = WIDTH * HEIGHT;
const { display, animations } = JSON.parse(readFileSync(new URL("animations.json", import.meta.url)));

// Written after core/src/film.rs of ledbadge 1.4.0 and not after the encoder, so that they do not share mistakes.
function decodeFilm(film) {
  const code = film.subarray(8);
  const count = film[2] | (film[3] << 8);
  assert.equal(new DataView(film.buffer, film.byteOffset).getUint32(4, true), crc32(code));
  const max = film[1] & 15;

  let at = 0;
  const nextByte = () => code[at++] ?? 0;
  let value = 0n;
  let range = 0xffffffffn;
  for (let i = 0; i < 4; i++) value = (value << 8n) | BigInt(nextByte());
  const chances = Array.from({ length: 256 + 8 * 16 }, () => ({ fast: 8192, slow: 8192 }));
  const ask = (question) => {
    const chance = chances[question];
    const yes = (range >> 16n) * BigInt(Math.floor((chance.fast + chance.slow) / 2));
    const answer = value < yes;
    if (answer) {
      range = yes;
      chance.fast += Math.floor((65535 - chance.fast) / 8);
      chance.slow += Math.floor((65535 - chance.slow) / 64);
    } else {
      value -= yes;
      range -= yes;
      chance.fast -= Math.floor(chance.fast / 8);
      chance.slow -= Math.floor(chance.slow / 64);
    }
    while (range < 1n << 24n) {
      range <<= 8n;
      value = (value << 8n) | BigInt(nextByte());
    }
    return answer;
  };

  const frames = [];
  let was = new Array(PIXELS).fill(0);
  for (let i = 0; i < count; i++) {
    const now = [...was];
    const level = (picture, x, y) => (x < 0 || x >= WIDTH || y < 0 || y >= HEIGHT ? 0 : picture[y * WIDTH + x]);
    for (let x = 0; x < WIDTH; x++) {
      for (let y = 0; y < HEIGHT; y++) {
        const old = level(was, x, y);
        const left = level(now, x - 1, y);
        const above = level(now, x, y - 1);
        const corner = level(now, x - 1, y - 1);
        const around = [
          left, above, corner, level(was, x - 1, y), level(was, x, y - 1),
          level(now, x - 1, y + 1), level(now, x + 1, y), level(now, x, y + 1),
        ];
        if (!ask(parseInt(around.map((other) => (other === old ? "0" : "1")).join(""), 2))) continue;
        if (max === 1) {
          now[y * WIDTH + x] = old ? 0 : 1;
          continue;
        }
        const [, expected] = [Math.min(left, above), Math.max(0, left + above - corner), Math.max(left, above)].sort((a, b) => a - b);
        let bits = 1;
        for (let bit = 0; bit < 4; bit++) bits = bits * 2 + (ask(256 + Math.floor(expected / 2) * 16 + bits) ? 1 : 0);
        now[y * WIDTH + x] = bits - 16;
      }
    }
    frames.push(now);
    was = now;
  }
  return { millis: film[0], max, frames };
}

// The same numbers as in the program that made the reference films below.
function randomNumbers(seed) {
  let state = seed;
  return () => {
    state = (Math.imul(state, 1664525) + 1013904223) >>> 0;
    return state >>> 16;
  };
}

function randomFrames(count, max) {
  const next = randomNumbers(max);
  return Array.from({ length: count }, () => Array.from({ length: PIXELS }, () => next() % (max + 1)));
}

const still = (level) => new Array(PIXELS).fill(level);
const slope = Array.from({ length: PIXELS }, (_, i) => ((i % WIDTH) + Math.floor(i / WIDTH)) % 16);
const sha256 = (bytes) => createHash("sha256").update(bytes).digest("hex");

test("every animation comes back exactly as it was, at every speed", () => {
  assert.ok(animations.length > 0);
  for (const { name, frames: hexes } of animations) {
    const frames = hexes.map((hex) => decodeFrame(hex, display));
    for (const fps of display.speedFps) {
      const { repeats, millis } = timing(fps);
      const film = decodeFilm(encodeFilm(frames, { fps }));
      assert.equal(film.millis, millis);
      assert.equal(film.max, 1);
      assert.deepEqual(film.frames, frames.flatMap((frame) => new Array(repeats).fill(frame.map(Number))), `${name} at ${fps}`);
    }
  }
});

test("random, empty and full pictures come back exactly as they were", () => {
  const cases = [
    [randomFrames(20, 1), 1],
    [randomFrames(20, 6), 6],
    [randomFrames(20, 15), 15],
    [[still(0)], 1],
    [[still(1)], 1],
    [[still(0), still(15), still(0), slope, still(15), still(15)], 15],
  ];
  for (const [frames, max] of cases) {
    const film = decodeFilm(encodeFilm(frames, { fps: 15, max }));
    assert.equal(film.max, max);
    assert.deepEqual(film.frames, frames);
  }
});

test("films equal the ones of the reference encoder", () => {
  // Made with encode() of the crate badge-film from the same frames, with a thrift of 0 and 67 ms per picture.
  const hash = (frames, max) => sha256(encodeFilm(frames, { fps: 15, max }));
  assert.equal(hash(randomFrames(50, 1), 1), "74a5d69166f4fdd8e996265c898e30383bd0c4059b41264f7171d8d032517f35");
  assert.equal(hash(randomFrames(50, 15), 15), "7ed29a9e3ff3ce9ff861f481858a653ba8bfb1e1c7109698b2f6f7c16b67655f");
  assert.equal(hash([still(0), slope, slope, still(15), still(0)], 15), "cb6855901650b9b786b1d699a3043f3c610d7df4024e49836d62fb2c313e0817");
});

test("the decoder reads a film that was not made here", { skip: !process.env.FILM && "needs a film in FILM" }, () => {
  const original = readFileSync(process.env.FILM);
  const { millis, max, frames } = decodeFilm(original);
  const again = encodeFilm(frames, { fps: 1000 / millis, max });
  // It may say that pictures blend, which is not encoded here.
  again[1] = original[1];
  assert.equal(sha256(again), sha256(original));
});

test("timing repeats pictures that would last too long and stays close to the pace", () => {
  assert.deepEqual(timing(15), { repeats: 1, millis: 67 });
  assert.deepEqual(timing(1000 / 255), { repeats: 1, millis: 255 });
  assert.deepEqual(timing(1.2), { repeats: 4, millis: 208 });
  for (const fps of display.speedFps) {
    const { repeats, millis } = timing(fps);
    assert.ok(millis <= 255);
    assert.ok(Math.abs((repeats * millis * fps) / 1000 - 1) < 0.01, `${fps}`);
  }
});

test("encodeFilm rejects what the badge cannot play", () => {
  assert.throws(() => encodeFilm([], { fps: 15 }), /at least one frame/);
  assert.throws(() => encodeFilm([[true]], { fps: 15 }), /484 pixels/);
  assert.throws(() => encodeFilm([still(2)], { fps: 15 }), /0 to 1, not 2/);
  assert.throws(() => encodeFilm([still(0)], { fps: 15, max: 16 }), /1 to 15/);
  assert.throws(() => encodeFilm(new Array(MAX_PICTURES + 1).fill(still(0)), { fps: 15 }), /too long/);
  assert.throws(() => encodeFilm(randomFrames(800, 15), { fps: 15, max: 15 }), /too large/);
});
