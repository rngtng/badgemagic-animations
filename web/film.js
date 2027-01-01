// Encodes animations as films for badges with the ledbadge firmware.
//
// Ported to JavaScript from film/src/lib.rs and core/src/film.rs of ledbadge 1.4.0,
// https://github.com/LeonKohli/ledbadge, Copyright 2026 Leon Kohli, licensed under the Apache License 2.0, see
// LICENSE-ledbadge.txt.
// Changed: it always encodes the exact level of a pixel, without looking ahead or giving up detail to save space.
//
// A film is a header of 8 bytes and an arithmetic code. A pixel is a series of yes-or-no questions, and the
// likelier an answer was by the ones before it, the less space it takes.

import { crc32 } from "./crc32.js";

export const WIDTH = 44;
export const HEIGHT = 11;
export const MAX_LEVEL = 15;
export const MAX_BYTES = 0x28000 - 8;
export const MAX_PICTURES = 0xffff;
const MAX_MILLIS = 0xff;
const HEADER_SIZE = 8;

// The questions are numbered: first whether a pixel changes, by which neighbours differ, then the bits of its level.
const CHANGED = 256;
const QUESTIONS = CHANGED + 8 * 16;
const START_CHANCE = 1 << 13;

// How to keep a pace although a picture lasts 255 milliseconds at most: slower ones are repeated.
export function timing(fps) {
  const duration = 1000 / fps;
  const repeats = Math.ceil(duration / MAX_MILLIS);
  return { repeats, millis: Math.max(1, Math.round(duration / repeats)) };
}

// frames hold one level per pixel, row by row, from 0 to max. On and off count as 1 and 0.
export function encodeFilm(frames, { fps, max = 1 }) {
  if (!Number.isInteger(max) || max < 1 || max > MAX_LEVEL) {
    throw new Error(`The highest level has to be 1 to ${MAX_LEVEL}, not ${max}`);
  }
  if (frames.length === 0) throw new Error("An animation needs at least one frame");
  const { repeats, millis } = timing(fps);
  const count = frames.length * repeats;
  if (count > MAX_PICTURES) throw new Error(`The animation is too long for the badge: ${count} of ${MAX_PICTURES} pictures`);

  const coder = new Coder();
  const chances = new Chances();
  // The new level of each pixel in the lower half of a byte and the old one in the upper, column by column.
  const levels = new Uint8Array(WIDTH * HEIGHT);
  for (const frame of frames) {
    const picture = byColumn(frame, max);
    for (let i = 0; i < repeats; i++) encodePicture(picture, levels, max, chances, coder);
  }
  const code = coder.finish();
  if (HEADER_SIZE + code.length > MAX_BYTES) {
    throw new Error(`The animation is too large for the badge: ${HEADER_SIZE + code.length} of ${MAX_BYTES} bytes`);
  }

  const film = new Uint8Array(HEADER_SIZE + code.length);
  const header = new DataView(film.buffer);
  header.setUint8(0, millis);
  header.setUint8(1, max);
  header.setUint16(2, count, true);
  header.setUint32(4, crc32(code), true);
  film.set(code, HEADER_SIZE);
  return film;
}

function byColumn(frame, max) {
  if (frame.length !== WIDTH * HEIGHT) throw new Error(`A frame needs ${WIDTH * HEIGHT} pixels, got ${frame.length}`);
  const picture = new Uint8Array(WIDTH * HEIGHT);
  for (let x = 0; x < WIDTH; x++) {
    for (let y = 0; y < HEIGHT; y++) {
      const level = Number(frame[y * WIDTH + x]);
      if (!Number.isInteger(level) || level < 0 || level > max) throw new Error(`A level has to be 0 to ${max}, not ${level}`);
      picture[x * HEIGHT + y] = level;
    }
  }
  return picture;
}

function encodePicture(picture, levels, max, chances, coder) {
  const answer = (question, yes) => {
    coder.encode(chances.yes(question), yes);
    chances.learn(question, yes);
  };
  for (let i = 0; i < levels.length; i++) levels[i] = (levels[i] & 15) * 17;
  for (let x = 0; x < WIDTH; x++) {
    for (let y = 0; y < HEIGHT; y++) {
      const at = x * HEIGHT + y;
      const level = picture[at];
      const { differing, expected } = neighbourhood(levels, x, y);
      const changes = level !== (levels[at] & 15);
      answer(differing, changes);
      if (changes && max > 1) {
        const start = CHANGED + (expected >> 1) * 16;
        for (let bit = 3, bits = 1; bit >= 0; bit--) {
          const isSet = (level >> bit) & 1;
          answer(start + bits, Boolean(isSet));
          bits = (bits << 1) | isSet;
        }
      }
      levels[at] = (levels[at] & 0xf0) | level;
    }
  }
}

// What is known about a pixel before it is encoded: which neighbours differ from its old level, one bit each,
// and the level they suggest.
function neighbourhood(levels, x, y) {
  const both = (dx, dy) => {
    const inside = x + dx >= 0 && x + dx < WIDTH && y + dy >= 0 && y + dy < HEIGHT;
    return inside ? levels[(x + dx) * HEIGHT + y + dy] : 0;
  };
  const near = (dx, dy) => both(dx, dy) & 15;
  const old = near(0, 0);
  const [left, above, corner] = [near(-1, 0), near(0, -1), near(-1, -1)];
  const around = [left, above, corner, both(-1, 0) >> 4, both(0, -1) >> 4, near(-1, 1), near(1, 0), near(0, 1)];
  const differing = around.reduce((bits, level) => (bits << 1) | Number(level !== old), 0);
  // The prediction of JPEG-LS: an edge continues, and a slope goes on.
  const slope = Math.max(0, left + above - corner);
  const expected = Math.min(Math.max(slope, Math.min(left, above)), Math.max(left, above));
  return { differing, expected };
}

// How likely the answer to each question is yes, of 65536: the mean of a guess that follows the last few answers
// and one that follows many.
class Chances {
  #fast = new Uint16Array(QUESTIONS).fill(START_CHANCE);
  #slow = new Uint16Array(QUESTIONS).fill(START_CHANCE);

  yes(question) {
    return (this.#fast[question] + this.#slow[question]) >> 1;
  }

  learn(question, answer) {
    for (const [guesses, speed] of [[this.#fast, 3], [this.#slow, 6]]) {
      if (answer) guesses[question] += (0xffff - guesses[question]) >> speed;
      else guesses[question] -= guesses[question] >> speed;
    }
  }
}

// Writes the arithmetic code. Bit operators cut numbers to 32 bits, but low has a carry above them, so it is
// calculated with instead.
class Coder {
  #low = 0;
  #range = 0xffffffff;
  #bytes = [];

  encode(chance, answer) {
    const yes = (this.#range >>> 16) * chance;
    if (answer) {
      this.#range = yes;
    } else {
      this.#low += yes;
      this.#range -= yes;
    }
    while (this.#range < 2 ** 24) {
      this.#range *= 256;
      this.#shift();
    }
  }

  // Moves the top byte out, and adds a carry to those before it.
  #shift() {
    if (this.#low >= 2 ** 32) {
      let i = this.#bytes.length - 1;
      while (this.#bytes[i] === 0xff) this.#bytes[i--] = 0;
      this.#bytes[i]++;
    }
    this.#bytes.push(Math.floor(this.#low / 2 ** 24) % 256);
    this.#low = (this.#low % 2 ** 24) * 256;
  }

  finish() {
    for (let i = 0; i < 4; i++) this.#shift();
    // The badge reads zeros after the end.
    while (this.#bytes.at(-1) === 0) this.#bytes.pop();
    return Uint8Array.from(this.#bytes);
  }
}
