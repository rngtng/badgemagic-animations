// Sends films to badges with the ledbadge firmware, https://github.com/LeonKohli/ledbadge, over Bluetooth or USB.
//
// A request is [length, number, command, data...], its answer [length, number, status, data...]. The length does
// not count itself, the answer repeats the number of the request, and numbers are little-endian.

import { isLost, picked } from "./badge.js";
import { crc32 } from "./crc32.js";

export const LEDBADGE_SERVICE = "9bfc0001-ef32-4d55-ae7b-73b33a9f318e";
export const REQUESTS = "9bfc0002-ef32-4d55-ae7b-73b33a9f318e";
export const ANSWERS = "9bfc0003-ef32-4d55-ae7b-73b33a9f318e";
export const USB_IDS = { usbVendorId: 0x0416, usbProductId: 0x5020 };

const PROTOCOL_VERSION = 1;
const COMMANDS = { hello: 0, begin: 8, write: 9, commit: 10 };
const STATUS_OK = 0;
// The badge stores more than films, its own firmware included. Nothing else may ever be written from here.
const FILM = 3;
const CHUNK_SIZE = 56;
const MIN_PACKET_SIZE = 3;
const MAX_PACKET_SIZE = 64;
const MAX_UNANSWERED = 4;
const TIMEOUT_MILLIS = 5000;

const PAIRING_STEPS =
  "hold the top button of the badge for the menu, open Phone, compare the six digits on both, confirm them here and press the side button of the badge";
const SYSTEM_PAIRING = "On Windows and Linux, pair it in the Bluetooth settings of the system first, while Phone is open on the badge.";
const REMOVE_PAIRING = "If that does not help, remove the badge in the Bluetooth settings of this device.";

function littleEndian(value) {
  return [value & 0xff, (value >>> 8) & 0xff, (value >>> 16) & 0xff, value >>> 24];
}

export function requestPacket(number, command, data = []) {
  const packet = Uint8Array.of(data.length + 2, number, command, ...data);
  if (packet.length > MAX_PACKET_SIZE) throw new Error(`A request has at most ${MAX_PACKET_SIZE} bytes, not ${packet.length}`);
  return packet;
}

// Finds the packets in the bytes from USB, which arrive in pieces of any size.
export class PacketReader {
  #bytes = [];

  add(piece) {
    this.#bytes.push(...piece);
    const found = [];
    while (this.#bytes.length > 0) {
      const size = this.#bytes[0] + 1;
      if (size < MIN_PACKET_SIZE || size > MAX_PACKET_SIZE) {
        // This is no start of a packet, and nothing tells where the next one is.
        this.#bytes = [];
      } else if (size > this.#bytes.length) {
        break;
      } else {
        found.push(Uint8Array.from(this.#bytes.splice(0, size)));
      }
    }
    return found;
  }
}

// Matches answers to requests. A link has send(packet), close(), and calls onPacket and onClose.
class Client {
  #link;
  #timeout;
  #number = 0;
  #waiting = new Map();

  constructor(link, timeout) {
    this.#link = link;
    this.#timeout = timeout;
    link.onPacket = (packet) => this.#receive(packet);
    link.onClose = () => this.fail(new Error("The connection to the badge was lost."));
  }

  request(command, data) {
    this.#number = (this.#number + 1) % 256;
    const number = this.#number;
    return new Promise((resolve, reject) => {
      const settle = (finish) => (value) => {
        clearTimeout(timer);
        this.#waiting.delete(number);
        finish(value);
      };
      const waiting = { resolve: settle(resolve), reject: settle(reject) };
      const timer = setTimeout(() => waiting.reject(new Error("The badge does not answer.")), this.#timeout);
      this.#waiting.set(number, waiting);
      this.#link.send(requestPacket(number, command, data)).catch(waiting.reject);
    });
  }

  fail(error) {
    for (const waiting of [...this.#waiting.values()]) waiting.reject(error);
  }

  #receive(packet) {
    const [length, number, status] = packet;
    const waiting = this.#waiting.get(number);
    if (!waiting) return;
    if (status === STATUS_OK) waiting.resolve(packet.slice(3, length + 1));
    else waiting.reject(new Error(`The badge refused the animation (status ${status}).`));
  }
}

// Stores the film on the badge, which then shows it, and closes the link.
export async function sendFilm(film, link, onProgress = () => {}, timeout = TIMEOUT_MILLIS) {
  const client = new Client(link, timeout);
  try {
    const [version] = await client.request(COMMANDS.hello);
    if (version !== PROTOCOL_VERSION) {
      throw new Error(`The firmware on the badge speaks protocol version ${version}, but this page only knows ${PROTOCOL_VERSION}.`);
    }
    await client.request(COMMANDS.begin, [FILM, ...littleEndian(film.length)]);
    let next = 0;
    let stored = 0;
    let failed = false;
    // The badge takes the pieces only in order. All senders take them from next, and the link keeps their order.
    const sendPieces = async () => {
      while (next < film.length && !failed) {
        const offset = next;
        const piece = film.subarray(offset, offset + CHUNK_SIZE);
        next += piece.length;
        try {
          await client.request(COMMANDS.write, [...littleEndian(offset), ...piece]);
        } catch (error) {
          failed = true;
          throw error;
        }
        stored += piece.length;
        onProgress(stored / film.length);
      }
    };
    await Promise.all(Array.from({ length: MAX_UNANSWERED }, sendPieces));
    await client.request(COMMANDS.commit, littleEndian(crc32(film)));
  } finally {
    client.fail(new Error("The connection was closed."));
    await link.close();
  }
}

async function bluetoothLink(device, server) {
  let service;
  try {
    service = await server.getPrimaryService(LEDBADGE_SERVICE);
  } catch (cause) {
    if (isLost(server)) throw cause;
    throw new Error(
      "No firmware that this page knows was found on the badge. If its firmware was changed, remove the badge in the Bluetooth settings of this device and send again.",
      { cause },
    );
  }
  const requests = await service.getCharacteristic(REQUESTS);
  const answers = await service.getCharacteristic(ANSWERS);
  try {
    // The badge refuses this to devices it does not know, and the system then pairs with it.
    await answers.startNotifications();
  } catch (cause) {
    throw new Error(
      `The badge has to be paired with this device first: ${PAIRING_STEPS}. Then send again. ${SYSTEM_PAIRING} ${REMOVE_PAIRING}`,
      { cause },
    );
  }

  let lastWrite = Promise.resolve();
  const link = {
    onPacket: () => {},
    onClose: () => {},
    send(packet) {
      // Bluefy on iOS has only the older method.
      const method = requests.writeValueWithoutResponse ?? requests.writeValue;
      // Browsers refuse a write while another one is running.
      const write = lastWrite.then(() => method.call(requests, packet));
      lastWrite = write.catch(() => {});
      return write;
    },
    async close() {
      answers.removeEventListener("characteristicvaluechanged", receive);
      device.removeEventListener("gattserverdisconnected", lost);
    },
  };
  const receive = ({ target: { value } }) => link.onPacket(new Uint8Array(value.buffer, value.byteOffset, value.byteLength));
  const lost = () => link.onClose();
  answers.addEventListener("characteristicvaluechanged", receive);
  device.addEventListener("gattserverdisconnected", lost);
  return link;
}

// The way for send() in badge.js to go with a badge that has this firmware. Whoever called it disconnects.
export function ledbadgeRoute(film, onStatus = () => {}) {
  return {
    service: LEDBADGE_SERVICE,
    // This firmware hides from devices, or refuses them, until they are paired, except while Phone is open.
    notListed: "With the ledbadge firmware, a badge that is new to this device needs Phone open: hold its top button for the menu.",
    notConnected: `With the ledbadge firmware, hold the top button of the badge for the menu, open Phone and send again. ${SYSTEM_PAIRING} ${REMOVE_PAIRING}`,
    async send(device, server, onProgress) {
      onStatus(`Connecting. If the badge is new to this device, ${PAIRING_STEPS}.`);
      await sendFilm(film, await bluetoothLink(device, server), onProgress);
    },
  };
}

async function usbLink(port) {
  try {
    // USB has no baud rate, but the browser asks for one.
    await port.open({ baudRate: 115200 });
  } catch (cause) {
    throw new Error(
      "The badge did not connect. It may be in use: close other tabs and programs that are connected to it, such as ledbadge.vercel.app, and send again. On Linux, your user needs access to serial ports.",
      { cause },
    );
  }
  const reader = port.readable.getReader();
  const writer = port.writable.getWriter();
  const link = {
    onPacket: () => {},
    onClose: () => {},
    send: (packet) => writer.write(packet),
    async close() {
      await reader.cancel().catch(() => {});
      await finished;
    },
  };
  const receive = async () => {
    const packets = new PacketReader();
    try {
      for (;;) {
        const { value, done } = await reader.read();
        if (done) break;
        packets.add(value).forEach((packet) => link.onPacket(packet));
      }
    } catch {
      // The cable was unplugged.
    }
    link.onClose();
    reader.releaseLock();
    await writer.abort().catch(() => {});
    writer.releaseLock();
    await port.close().catch(() => {});
  };
  const finished = receive();
  return link;
}

// Lets the person pick a badge on USB and sends the film to it. serial is navigator.serial.
export async function sendOverUsb(film, serial, onProgress) {
  const port = await picked(serial.requestPort({ filters: [USB_IDS] }));
  await sendFilm(film, await usbLink(port), onProgress);
}
