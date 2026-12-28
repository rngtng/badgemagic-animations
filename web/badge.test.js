import assert from "node:assert/strict";
import { createHash } from "node:crypto";
import { test } from "node:test";

import { CHARACTERISTIC, SERVICE, decodeFrame, errorText, messageBitmap, packets, payload, send, turned } from "./badge.js";

const display = { width: 44, height: 11, framePitch: 48, framesPerMessage: 10, maxMessages: 8 };
const options = { speed: 7, brightness: 25, date: new Date(2026, 11, 29, 13, 37, 42) };

function frameOf(...pixels) {
  const frame = new Array(display.width * display.height).fill(false);
  for (const [x, y] of pixels) frame[y * display.width + x] = true;
  return frame;
}

// The same frames the reference payload below was made from.
function sampleFrames(count) {
  return Array.from({ length: count }, (_, i) => frameOf([i, i % 11], [43 - i, 10 - (i % 11)], [(i * 3) % 44, 5]));
}

test("decodeFrame reads rows of hex digits with the leftmost pixel first", () => {
  const empty = "0".repeat(121);
  assert.deepEqual(decodeFrame(empty, display), frameOf());
  assert.deepEqual(decodeFrame("8" + empty.slice(1), display), frameOf([0, 0]));
  assert.deepEqual(decodeFrame(empty.slice(1) + "1", display), frameOf([43, 10]));
  assert.deepEqual(decodeFrame("0".repeat(11) + "08" + "0".repeat(108), display), frameOf([4, 1]));
});

test("decodeFrame rejects a frame of the wrong size", () => {
  assert.throws(() => decodeFrame("00", display), /hex digits/);
});

test("turned puts the other end up", () => {
  assert.deepEqual(turned(frameOf([0, 0], [5, 2])), frameOf([43, 10], [38, 8]));
  assert.deepEqual(turned(turned(frameOf([7, 3]))), frameOf([7, 3]));
});

test("messageBitmap stores columns of 8 pixels and steps 48 columns per frame", () => {
  const bitmap = messageBitmap([frameOf([0, 0], [9, 2]), frameOf([0, 0])], display);
  assert.equal(bitmap.length, 12 * 11);
  assert.equal(bitmap[0], 0x80);
  assert.equal(bitmap[11 + 2], 0x40);
  assert.equal(bitmap[6 * 11], 0x80);
  assert.equal(bitmap.reduce((sum, byte) => sum + byte, 0), 0x80 + 0x40 + 0x80);
});

test("payload has the header the firmware expects", () => {
  const bytes = payload(sampleFrames(12), display, options);
  assert.deepEqual([...bytes.slice(0, 8)], [0x77, 0x61, 0x6e, 0x67, 0, 0x40, 0, 0]);
  assert.deepEqual([...bytes.slice(8, 16)], new Array(8).fill(0x65));
  assert.deepEqual([...bytes.slice(16, 22)], [0, 60, 0, 12, 0, 0]);
  assert.deepEqual([...bytes.slice(38, 44)], [26, 12, 29, 13, 37, 42]);
  assert.equal(bytes.length % 16, 0);
});

test("payload equals what the reference upload tool builds", () => {
  // Made with header() and bitmap_img() of lednamebadge.py from the same frames, speed, brightness and date.
  const bytes = payload(sampleFrames(12), display, options);
  const unpadded = bytes.slice(0, 64 + 72 * 11);
  assert.equal(createHash("sha256").update(unpadded).digest("hex"), "243444abea75d1ea46185fdf5657fefef42ec0e73f416a12e9dffd4495376b39");
  assert.ok(bytes.slice(unpadded.length).every((byte) => byte === 0));
});

test("payload knows every brightness of the badge", () => {
  const code = (brightness) => payload(sampleFrames(1), display, { ...options, brightness })[5];
  assert.deepEqual([100, 75, 50, 25].map(code), [0x00, 0x10, 0x20, 0x40]);
});

test("payload rejects what the badge cannot play", () => {
  assert.throws(() => payload(sampleFrames(81), display, options), /do not fit/);
  assert.throws(() => payload([], display, options), /at least one frame/);
  assert.throws(() => payload(sampleFrames(1), display, { ...options, speed: 9 }), /Speed/);
  assert.throws(() => payload(sampleFrames(1), display, { ...options, speed: 0 }), /Speed/);
  assert.throws(() => payload(sampleFrames(1), display, { ...options, brightness: 60 }), /Brightness/);
});

test("packets cuts the data into blocks of 16 bytes", () => {
  const all = packets(Uint8Array.from({ length: 48 }, (_, i) => i));
  assert.equal(all.length, 3);
  assert.deepEqual([...all[1]], Array.from({ length: 16 }, (_, i) => 16 + i));
  assert.throws(() => packets(new Uint8Array(17)), /blocks of 16/);
});

function fakeBluetooth({ failAt } = {}) {
  const log = { written: [], disconnected: false, request: null };
  const characteristic = {
    async writeValueWithResponse(packet) {
      if (log.written.length === failAt) throw new Error("write failed");
      log.written.push([...packet]);
    },
  };
  const server = {
    async getPrimaryService(uuid) {
      assert.equal(uuid, SERVICE);
      return { getCharacteristic: async (id) => (assert.equal(id, CHARACTERISTIC), characteristic) };
    },
    disconnect() {
      log.disconnected = true;
    },
  };
  const bluetooth = {
    async requestDevice(request) {
      log.request = request;
      return { gatt: { connect: async () => server } };
    },
  };
  return { bluetooth, log };
}

test("send writes every packet in order, reports progress and disconnects", async () => {
  const { bluetooth, log } = fakeBluetooth();
  const bytes = payload(sampleFrames(3), display, options);
  const progress = [];
  await send(bytes, bluetooth, (share) => progress.push(share));
  assert.deepEqual(log.written.flat(), [...bytes]);
  assert.equal(progress.length, bytes.length / 16);
  assert.equal(progress.at(-1), 1);
  assert.ok(log.disconnected);
  assert.ok(log.request.optionalServices.includes(SERVICE));
});

test("send disconnects when a write fails", async () => {
  const { bluetooth, log } = fakeBluetooth({ failAt: 2 });
  await assert.rejects(send(payload(sampleFrames(3), display, options), bluetooth), /write failed/);
  assert.equal(log.written.length, 2);
  assert.ok(log.disconnected);
});

test("send passes on that the person picked no badge", async () => {
  const bluetooth = { requestDevice: async () => Promise.reject(new Error("cancelled")) };
  await assert.rejects(send(new Uint8Array(16), bluetooth), /cancelled/);
});

test("send names the service by its full UUID, as Bluefy cannot read numbers", async () => {
  const { bluetooth, log } = fakeBluetooth();
  await send(new Uint8Array(16), bluetooth);
  const uuids = [...log.request.optionalServices, ...log.request.filters.flatMap((filter) => filter.services ?? [])];
  assert.ok(uuids.length > 0);
  for (const uuid of uuids) assert.match(uuid, /^0000fee0-0000-1000-8000-00805f9b34fb$/);
});

test("errorText copes with errors that are no Error", () => {
  assert.equal(errorText(new Error("write failed")), "write failed");
  assert.equal(errorText(2), "2");
});
