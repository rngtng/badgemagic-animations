// The data format of the badge and its way over Bluetooth, as the original firmware expects them.
// A frame is an array with one entry per pixel, row by row, true for a lit one.

// Written out in full: Bluefy on iOS rejects a request with the short numeric form (0xfee0).
export const SERVICE = "0000fee0-0000-1000-8000-00805f9b34fb";
export const CHARACTERISTIC = "0000fee1-0000-1000-8000-00805f9b34fb";

const HEADER_SIZE = 64;
const PACKET_SIZE = 16;
const ANIMATION_MODE = 5;
const SPEEDS = 8;
const BRIGHTNESS_CODES = { 100: 0x00, 75: 0x10, 50: 0x20, 25: 0x40 };
// The firmware stores the header for exactly this many messages.
const HEADER_MESSAGES = 8;

export function decodeFrame(hex, display) {
  const digits = Math.ceil(display.width / 4);
  if (hex.length !== digits * display.height) {
    throw new Error(`A frame needs ${digits * display.height} hex digits, got ${hex.length}`);
  }
  const frame = [];
  for (let y = 0; y < display.height; y++) {
    for (let x = 0; x < display.width; x++) {
      const digit = parseInt(hex[y * digits + (x >> 2)], 16);
      frame.push(Boolean((digit >> (3 - (x & 3))) & 1));
    }
  }
  return frame;
}

// The frame for a badge that is worn with its other end up.
export function turned(frame) {
  return [...frame].reverse();
}

// The frames of one message side by side, as columns of 8 pixels with one byte per row.
export function messageBitmap(frames, display) {
  const columns = Math.ceil((frames.length * display.framePitch) / 8);
  const bitmap = new Uint8Array(columns * display.height);
  frames.forEach((frame, index) => {
    for (let y = 0; y < display.height; y++) {
      for (let x = 0; x < display.width; x++) {
        if (frame[y * display.width + x]) {
          const column = index * display.framePitch + x;
          bitmap[(column >> 3) * display.height + y] |= 0x80 >> (column & 7);
        }
      }
    }
  });
  return bitmap;
}

// Everything the badge is sent for an animation: the header and the bitmaps of its messages.
export function payload(frames, display, { speed, brightness, date = new Date() }) {
  if (!Number.isInteger(speed) || speed < 1 || speed > SPEEDS) {
    throw new Error(`Speed has to be 1 to ${SPEEDS}, not ${speed}`);
  }
  if (!(brightness in BRIGHTNESS_CODES)) {
    throw new Error(`Brightness has to be one of ${Object.keys(BRIGHTNESS_CODES).join(", ")}, not ${brightness}`);
  }
  if (frames.length === 0) {
    throw new Error("An animation needs at least one frame");
  }
  const bitmaps = [];
  for (let start = 0; start < frames.length; start += display.framesPerMessage) {
    bitmaps.push(messageBitmap(frames.slice(start, start + display.framesPerMessage), display));
  }
  if (bitmaps.length > display.maxMessages) {
    throw new Error(`${frames.length} frames do not fit into ${display.maxMessages} messages`);
  }

  const size = HEADER_SIZE + bitmaps.reduce((sum, bitmap) => sum + bitmap.length, 0);
  const bytes = new Uint8Array(Math.ceil(size / PACKET_SIZE) * PACKET_SIZE);
  bytes.set([0x77, 0x61, 0x6e, 0x67]); // "wang"
  bytes[5] = BRIGHTNESS_CODES[brightness];
  bytes.fill(((speed - 1) << 4) | ANIMATION_MODE, 8, 8 + HEADER_MESSAGES);
  bitmaps.forEach((bitmap, index) => {
    const columns = bitmap.length / display.height;
    bytes[16 + 2 * index] = columns >> 8;
    bytes[17 + 2 * index] = columns & 0xff;
  });
  bytes.set(
    [date.getFullYear() % 100, date.getMonth() + 1, date.getDate(), date.getHours(), date.getMinutes(), date.getSeconds()],
    38,
  );
  let offset = HEADER_SIZE;
  for (const bitmap of bitmaps) {
    bytes.set(bitmap, offset);
    offset += bitmap.length;
  }
  return bytes;
}

export function packets(bytes) {
  if (bytes.length % PACKET_SIZE) {
    throw new Error(`The data has to come in blocks of ${PACKET_SIZE} bytes, got ${bytes.length}`);
  }
  const result = [];
  for (let start = 0; start < bytes.length; start += PACKET_SIZE) {
    result.push(bytes.slice(start, start + PACKET_SIZE));
  }
  return result;
}

// Bluefy rejects with bare values such as 2 instead of an Error, which have no message.
export function errorText(error) {
  return error?.message || String(error);
}

// The person closed the browser's list of devices without picking one.
export class CancelledError extends Error {}

// Waits for the pick. Browsers reject with the same name when a service is missing later on, so it only
// means this here. hint is added for a person who did not find their badge.
export async function picked(request, hint = "") {
  try {
    return await request;
  } catch (error) {
    if (error?.name === "NotFoundError") throw new CancelledError(`No badge was picked.${hint && ` ${hint}`}`, { cause: error });
    throw error;
  }
}

// Whether a service was not found because the connection broke. The names of errors do not tell in every browser.
export function isLost(server) {
  return server.connected === false;
}

// Lets the person pick a badge and writes the data to it. bluetooth is navigator.bluetooth. A badge without the
// service of the original firmware is left to the other route, if there is one: its service, how to send,
// and hints for when its badge is not in the list or does not connect.
export async function send(bytes, bluetooth, onProgress = () => {}, other = null) {
  const otherServices = other ? [other.service] : [];
  const device = await picked(bluetooth.requestDevice({
    // The original firmware calls itself LSLED, the open one LED Badge Magic. Not every badge puts
    // the service into what it advertises, so the names are accepted as well.
    filters: [
      { services: [SERVICE] },
      { namePrefix: "LSLED" },
      { namePrefix: "LED Badge" },
      ...otherServices.map((service) => ({ services: [service] })),
    ],
    optionalServices: [SERVICE, ...otherServices],
  }), other?.notListed);
  let server;
  try {
    server = await device.gatt.connect();
  } catch (cause) {
    throw new Error(["The badge did not connect.", other?.notConnected, `(${errorText(cause)})`].filter(Boolean).join(" "), { cause });
  }
  try {
    let service;
    try {
      service = await server.getPrimaryService(SERVICE);
    } catch (error) {
      if (!other || isLost(server)) throw error;
      await other.send(device, server, onProgress);
      return;
    }
    const characteristic = await service.getCharacteristic(CHARACTERISTIC);
    const all = packets(bytes);
    for (const [index, packet] of all.entries()) {
      await characteristic.writeValueWithResponse(packet);
      onProgress((index + 1) / all.length);
    }
  } finally {
    server.disconnect();
  }
}
