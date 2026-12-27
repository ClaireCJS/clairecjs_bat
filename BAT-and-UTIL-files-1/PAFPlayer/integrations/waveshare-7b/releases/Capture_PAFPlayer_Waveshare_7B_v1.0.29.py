"""Capture the Waveshare framebuffer over a USB-armed local connection."""

import argparse
import binascii
from pathlib import Path
import struct
import time
from urllib.request import urlopen
import zlib

import serial

WIDTH, HEIGHT = 1024, 600


def capture(port_name, address):
    port = serial.Serial(baudrate=115200, timeout=0.3)
    port.port = port_name
    port.dtr = port.rts = False
    with port:
        port.reset_input_buffer()
        port.write(b"\nPAF_SHOT_ARM\n")
        deadline = time.monotonic() + 4
        while time.monotonic() < deadline:
            if b"PAFSHOT HTTP READY" in port.readline():
                break
        else:
            raise RuntimeError("The Waveshare did not arm the snapshot")
    with urlopen(f"http://{address}:36661/screen", timeout=10) as response:
        data = response.read(WIDTH * HEIGHT * 2 + 1)
    if len(data) != WIDTH * HEIGHT * 2:
        raise RuntimeError(f"Incomplete framebuffer ({len(data)} bytes)")
    return data


def make_png(frame):
    pixels = iter(struct.unpack(f"<{WIDTH * HEIGHT}H", frame))
    rows = bytearray()
    for _ in range(HEIGHT):
        rows.append(0)
        for _ in range(WIDTH):
            value = next(pixels)
            red = value >> 11
            green = (value >> 5) & 63
            blue = value & 31
            rows.extend(((red << 3) | (red >> 2),
                         (green << 2) | (green >> 4),
                         (blue << 3) | (blue >> 2)))

    def chunk(kind, payload):
        return (struct.pack(">I", len(payload)) + kind + payload
                + struct.pack(">I", binascii.crc32(kind + payload)))

    header = struct.pack(">IIBBBBB", WIDTH, HEIGHT, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header)
            + chunk(b"IDAT", zlib.compress(rows)) + chunk(b"IEND", b""))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB serial port (for example COM5)")
    parser.add_argument("address", help="Waveshare IPv4 address")
    parser.add_argument("output", type=Path, help="Path for the new PNG")
    args = parser.parse_args()
    image = make_png(capture(args.port, args.address))
    with args.output.open("xb") as file:
        file.write(image)
    print(f"Saved {args.output.resolve()}")


if __name__ == "__main__":
    main()
