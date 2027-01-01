import assert from "node:assert/strict";
import { test } from "node:test";

import { CHARACTERISTIC, CancelledError, SERVICE, send } from "./badge.js";
import { crc32 } from "./crc32.js";
import { ANSWERS, LEDBADGE_SERVICE, PacketReader, REQUESTS, USB_IDS, ledbadgeRoute, requestPacket, sendFilm, sendOverUsb } from "./ledbadge.js";
import { offersUsb } from "./preview.js";

const HELLO = 0, BEGIN = 8, WRITE = 9, COMMIT = 10;
const film = Uint8Array.from({ length: 1000 }, (_, i) => (i * 7) % 251);
const pause = () => new Promise((resolve) => setTimeout(resolve, 1));

// A badge that takes requests as core/src/storage.rs does and returns its answers.
function fakeBadge({ version = 1, refuse = () => false } = {}) {
  const badge = { commands: [], object: null, total: 0, stored: [], shown: null };
  badge.answer = (packet) => {
    assert.ok(packet.length <= 64);
    const [length, number, command, ...data] = packet;
    assert.equal(length, packet.length - 1);
    badge.commands.push(command);
    const word = (at) => new DataView(Uint8Array.from(data).buffer).getUint32(at, true);
    const status = (ok) => Uint8Array.of(2, number, ok && !refuse(command, badge) ? 0 : 2);
    if (command === HELLO) return Uint8Array.of(6, number, 0, version, 90, 0, 0);
    if (command === BEGIN) {
      [badge.object, badge.total] = [data[0], word(1)];
      return status(true);
    }
    if (command === WRITE) {
      const piece = data.slice(4);
      const fits = word(0) === badge.stored.length && piece.length <= 56;
      if (fits) badge.stored.push(...piece);
      return status(fits);
    }
    assert.equal(command, COMMIT);
    const complete = badge.stored.length === badge.total && word(0) === crc32(badge.stored);
    if (complete) badge.shown = badge.stored;
    return status(complete);
  };
  return badge;
}

function assertShown(badge) {
  assert.equal(badge.object, 3);
  assert.deepEqual(badge.shown, [...film]);
}

function fakeLink(badge) {
  const link = {
    closed: false,
    async send(packet) {
      const answer = badge.answer(packet);
      if (answer) setTimeout(() => link.onPacket(answer));
    },
    async close() {
      link.closed = true;
    },
  };
  return link;
}

test("crc32 is the one of zip", () => {
  assert.equal(crc32(new TextEncoder().encode("123456789")), 0xcbf43926);
  assert.equal(crc32([]), 0);
});

test("requestPacket counts the bytes after the first", () => {
  assert.deepEqual([...requestPacket(7, 1, [200])], [3, 7, 1, 200]);
  assert.deepEqual([...requestPacket(255, 0)], [2, 255, 0]);
  assert.equal(requestPacket(1, 9, new Array(61).fill(0)).length, 64);
  assert.throws(() => requestPacket(1, 9, new Array(62).fill(0)), /at most 64/);
});

test("PacketReader puts packets together however they arrive", () => {
  const packets = [[2, 1, 0], [5, 2, 0, 9, 9, 9], [2, 3, 2]];
  const bytes = packets.flat();
  for (let size = 1; size <= bytes.length; size++) {
    const reader = new PacketReader();
    const found = [];
    for (let at = 0; at < bytes.length; at += size) found.push(...reader.add(Uint8Array.from(bytes.slice(at, at + size))));
    assert.deepEqual(found.map((packet) => [...packet]), packets, `in pieces of ${size}`);
  }
});

test("PacketReader drops what cannot be a packet", () => {
  const reader = new PacketReader();
  for (const junk of [[0, 0, 0], [1, 5], [64, 1, 2]]) assert.deepEqual(reader.add(junk), []);
  assert.deepEqual(reader.add([2, 6, 0]).map((packet) => [...packet]), [[2, 6, 0]]);
});

test("sendFilm stores the film and nothing else, reports progress and closes the link", async () => {
  const badge = fakeBadge();
  const link = fakeLink(badge);
  const progress = [];
  await sendFilm(film, link, (share) => progress.push(share));
  assertShown(badge);
  assert.deepEqual(badge.commands, [HELLO, BEGIN, ...new Array(18).fill(WRITE), COMMIT]);
  assert.equal(progress.length, 18);
  assert.equal(progress.at(-1), 1);
  assert.ok(link.closed);
});

test("sendFilm copes with more requests than there are numbers", async () => {
  const badge = fakeBadge();
  const long = new Uint8Array(56 * 300 + 5).fill(3);
  await sendFilm(long, fakeLink(badge));
  assert.deepEqual(badge.shown, [...long]);
});

test("sendFilm leaves at most 4 requests unanswered", async () => {
  const badge = fakeBadge();
  let unanswered = 0;
  let most = 0;
  const link = fakeLink(badge);
  link.send = async (packet) => {
    most = Math.max(most, ++unanswered);
    const answer = badge.answer(packet);
    setTimeout(() => {
      unanswered--;
      link.onPacket(answer);
    }, 1);
  };
  await sendFilm(film, link);
  assert.equal(most, 4);
  assertShown(badge);
});

test("sendFilm gives up when the badge does not answer", async () => {
  for (const silent of [HELLO, WRITE, COMMIT]) {
    const badge = fakeBadge();
    const link = fakeLink(badge);
    const { answer } = badge;
    badge.answer = (packet) => (packet[2] === silent ? null : answer(packet));
    await assert.rejects(sendFilm(film, link, undefined, 20), /does not answer/);
    assert.ok(link.closed);
    assert.equal(badge.shown, null);
  }
});

test("sendFilm stops when the badge refuses something", async () => {
  for (const refused of [BEGIN, WRITE, COMMIT]) {
    const badge = fakeBadge({ refuse: (command, { stored }) => command === refused && (command !== WRITE || stored.length > 200) });
    const link = fakeLink(badge);
    await assert.rejects(sendFilm(film, link), /refused/);
    const { length } = badge.commands;
    await pause();
    assert.equal(badge.commands.length, length);
    assert.ok(length < 12 || refused === COMMIT);
    assert.ok(link.closed);
  }
});

test("sendFilm writes nothing to a badge with another protocol version", async () => {
  const badge = fakeBadge({ version: 2 });
  await assert.rejects(sendFilm(film, fakeLink(badge)), /protocol version 2/);
  assert.deepEqual(badge.commands, [HELLO]);
});

test("sendFilm fails at once when the connection or a write breaks", async () => {
  const lost = fakeLink(fakeBadge());
  lost.send = async () => lost.onClose();
  await assert.rejects(sendFilm(film, lost), /connection to the badge was lost/);
  const broken = fakeLink(fakeBadge());
  broken.send = async () => Promise.reject(new Error("write failed"));
  await assert.rejects(sendFilm(film, broken), /write failed/);
});

// A device with the original firmware or, if it is given, the badge with ledbadge.
function fakeBluetooth({ badge, method = "writeValueWithoutResponse", pairs = true, breaksAt = null } = {}) {
  const log = { request: null, original: [], disconnected: false };
  const notFound = () => Object.assign(new Error("not found"), { name: "NotFoundError" });
  const answers = new EventTarget();
  answers.startNotifications = async () => {
    if (!pairs) throw new Error("GATT operation not permitted.");
  };
  let writing = false;
  const requests = {
    async [method](packet) {
      assert.ok(!writing, "one write at a time");
      writing = true;
      await pause();
      writing = false;
      const answer = badge.answer(packet);
      // Somewhere within a larger buffer, as browsers may deliver it.
      answers.value = new DataView(Uint8Array.of(99, ...answer, 99).buffer, 1, answer.length);
      answers.dispatchEvent(new Event("characteristicvaluechanged"));
    },
  };
  const original = { writeValueWithResponse: async (packet) => log.original.push(...packet) };
  const services = badge
    ? { [LEDBADGE_SERVICE]: { [REQUESTS]: requests, [ANSWERS]: answers } }
    : { [SERVICE]: { [CHARACTERISTIC]: original } };
  const device = new EventTarget();
  device.gatt = {
    connect: async () => ({
      connected: true,
      async getPrimaryService(uuid) {
        if (uuid === breaksAt) {
          this.connected = false;
          throw Object.assign(new Error("GATT Server is disconnected."), { name: "NetworkError" });
        }
        if (!services[uuid]) throw notFound();
        return { getCharacteristic: async (id) => services[uuid][id] ?? Promise.reject(notFound()) };
      },
      disconnect: () => (log.disconnected = true),
    }),
  };
  const bluetooth = {
    async requestDevice(request) {
      log.request = request;
      return device;
    },
  };
  return { bluetooth, log, services };
}

test("the list of devices has badges with either firmware, and both services may be used", async () => {
  const { bluetooth, log } = fakeBluetooth();
  await send(new Uint8Array(16), bluetooth, undefined, ledbadgeRoute(film));
  assert.deepEqual(log.request.optionalServices, [SERVICE, LEDBADGE_SERVICE]);
  assert.deepEqual(log.request.filters.flatMap((filter) => filter.services ?? []), [SERVICE, LEDBADGE_SERVICE]);
});

test("a badge with the original firmware gets the original data", async () => {
  const { bluetooth, log } = fakeBluetooth();
  const bytes = Uint8Array.from({ length: 48 }, (_, i) => i);
  await send(bytes, bluetooth, undefined, ledbadgeRoute(film));
  assert.deepEqual(log.original, [...bytes]);
  assert.ok(log.disconnected);
});

test("a badge with ledbadge gets the film, with either way to write", async () => {
  for (const method of ["writeValueWithoutResponse", "writeValue"]) {
    const badge = fakeBadge();
    const { bluetooth, log } = fakeBluetooth({ badge, method });
    const [progress, news] = [[], []];
    await send(new Uint8Array(16), bluetooth, (share) => progress.push(share), ledbadgeRoute(film, (text) => news.push(text)));
    assertShown(badge);
    assert.equal(progress.at(-1), 1);
    assert.match(news[0], /six digits/);
    assert.ok(log.disconnected);
  }
});

test("a badge that is not paired leads to the steps for pairing", async () => {
  const badge = fakeBadge();
  const { bluetooth, log } = fakeBluetooth({ badge, pairs: false });
  await assert.rejects(send(new Uint8Array(16), bluetooth, undefined, ledbadgeRoute(film)), /paired.*Phone.*six digits.*side button.*Windows and Linux/);
  assert.deepEqual(badge.commands, []);
  assert.ok(log.disconnected);
});

test("a device with neither service is no cancelled pick", async () => {
  const { bluetooth, log, services } = fakeBluetooth();
  delete services[SERVICE];
  await assert.rejects(send(new Uint8Array(16), bluetooth, undefined, ledbadgeRoute(film)), (error) => {
    assert.match(error.message, /No firmware/);
    return !(error instanceof CancelledError);
  });
  assert.ok(log.disconnected);
});

test("a connection that breaks early is not taken for another firmware", async () => {
  for (const breaksAt of [SERVICE, LEDBADGE_SERVICE]) {
    const { bluetooth, log } = fakeBluetooth({ badge: fakeBadge(), breaksAt });
    const news = [];
    await assert.rejects(send(new Uint8Array(16), bluetooth, undefined, ledbadgeRoute(film, (text) => news.push(text))), /GATT Server is disconnected/);
    assert.equal(news.length, breaksAt === SERVICE ? 0 : 1);
    assert.ok(log.disconnected);
  }
});

test("a badge that refuses to connect leads to Phone, and the reason stays visible", async () => {
  const device = { gatt: { connect: async () => Promise.reject(new Error("Connection attempt failed.")) } };
  const bluetooth = { requestDevice: async () => device };
  await assert.rejects(send(new Uint8Array(16), bluetooth, undefined, ledbadgeRoute(film)), /did not connect.*open Phone.*Connection attempt failed/);
  await assert.rejects(send(new Uint8Array(16), bluetooth), { message: "The badge did not connect. (Connection attempt failed.)" });
});

function fakeSerial({ badge = fakeBadge(), busy = false, pieceSize = 2 } = {}) {
  const log = { request: null, options: null, closed: false };
  let toPage;
  const port = {
    async open(options) {
      if (busy) throw Object.assign(new Error("Failed to open serial port."), { name: "NetworkError" });
      log.options = options;
      port.readable = new ReadableStream({ start: (controller) => (toPage = controller) });
      port.writable = new WritableStream({
        write(packet) {
          const answer = badge.answer(packet);
          for (let at = 0; at < answer.length; at += pieceSize) toPage.enqueue(answer.slice(at, at + pieceSize));
        },
      });
    },
    async close() {
      assert.ok(!port.readable.locked && !port.writable.locked, "a locked port cannot be closed");
      log.closed = true;
    },
  };
  const serial = {
    async requestPort(request) {
      log.request = request;
      return port;
    },
  };
  return { serial, log, badge, unplug: () => toPage.error(new Error("The device has been lost.")) };
}

test("sendOverUsb sends the film and frees the port", async () => {
  const { serial, log, badge } = fakeSerial();
  await sendOverUsb(film, serial);
  assertShown(badge);
  assert.deepEqual(log.request, { filters: [USB_IDS] });
  assert.deepEqual(USB_IDS, { usbVendorId: 0x0416, usbProductId: 0x5020 });
  assert.equal(log.options.baudRate, 115200);
  assert.ok(log.closed);
});

test("sendOverUsb frees the port after a failure", async () => {
  const { serial, log } = fakeSerial({ badge: fakeBadge({ version: 9 }) });
  await assert.rejects(sendOverUsb(film, serial), /protocol version 9/);
  assert.ok(log.closed);
});

test("sendOverUsb notices that the cable was unplugged", async () => {
  const { serial, log, unplug } = fakeSerial();
  await assert.rejects(sendOverUsb(film, serial, (share) => share > 0.5 && unplug()), /connection to the badge was lost/);
  assert.ok(log.closed);
});

test("sendOverUsb says when the port is in use", async () => {
  await assert.rejects(sendOverUsb(film, fakeSerial({ busy: true }).serial), /may be in use.*ledbadge\.vercel\.app.*On Linux/);
});

test("closing the list of devices counts as cancelled, on both ways", async () => {
  const cancel = async () => Promise.reject(Object.assign(new Error("No port selected"), { name: "NotFoundError" }));
  await assert.rejects(sendOverUsb(film, { requestPort: cancel }), CancelledError);
  await assert.rejects(send(new Uint8Array(16), { requestDevice: cancel }, undefined, ledbadgeRoute(film)), (error) => {
    assert.match(error.message, /^No badge was picked\. .*needs Phone open/);
    return error instanceof CancelledError;
  });
  await assert.rejects(send(new Uint8Array(16), { requestDevice: cancel }), { message: "No badge was picked." });
});

test("USB is offered where the browser has it, but not next to Bluetooth on Android", () => {
  const [serial, bluetooth] = [{}, {}];
  assert.ok(offersUsb({ serial, bluetooth, userAgent: "Macintosh" }));
  assert.ok(offersUsb({ serial, userAgent: "X11; Linux" }));
  assert.ok(!offersUsb({ bluetooth, userAgent: "Macintosh" }));
  assert.ok(!offersUsb({ serial, bluetooth, userAgent: "Linux; Android 16" }));
});
