"""Save a Waveshare 7B screenshot over USB UART without rebooting it."""

import argparse
import base64
from pathlib import Path
import time

import serial


def capture(port_name):
    limit = 512 * 1024
    port = serial.Serial(baudrate=115200, timeout=0.3)
    port.port = port_name
    port.dtr = False
    port.rts = False
    with port:
        port.reset_input_buffer()
        port.write(b"PAF_SCREENSHOT\n")
        port.flush()
        until = time.monotonic() + 95
        image = bytearray()
        expected = None
        while time.monotonic() < until:
            line = port.readline().strip()
            if line.startswith(b"PAFSHOT ERROR"):
                raise RuntimeError(line.decode("ascii", errors="replace"))
            if line.startswith(b"PAFSHOT BEGIN "):
                expected = int(line.split()[-1])
                if not 0 < expected <= limit:
                    raise RuntimeError("Invalid screenshot size")
                image.clear()
            if expected is None:
                continue
            if line.startswith(b"PAFSHOT DATA "):
                image.extend(base64.b64decode(line[len(b"PAFSHOT DATA "):], validate=True))
                if len(image) > expected:
                    raise RuntimeError("Screenshot is larger than the declared size")
            elif line == b"PAFSHOT END":
                if len(image) == expected and image.startswith(b"\xff\xd8") and image.endswith(b"\xff\xd9"):
                    return image
                raise RuntimeError("Incomplete screenshot")
        raise RuntimeError("Timed out waiting for a screenshot")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("port", help="USB-to-UART COM port, for example COM5")
    parser.add_argument("output", type=Path, help="Path for the new JPEG file")
    args = parser.parse_args()
    if args.output.exists():
        parser.error(f"{args.output} already exists")
    image = capture(args.port)
    with args.output.open("xb") as out:
        out.write(image)
    print(f"Saved {args.output.resolve()} ({len(image)} bytes)")


if __name__ == "__main__":
    main()
