"""Probe NTS-KE from the build host without changing its clock or retaining keys."""
import argparse
import socket
import ssl
import struct


def negotiate(host):
    context = ssl.create_default_context()
    context.minimum_version = ssl.TLSVersion.TLSv1_3
    context.set_alpn_protocols(["ntske/1"])
    with socket.create_connection((host, 4460), timeout=6) as raw:
        with context.wrap_socket(raw, server_hostname=host) as connection:
            if connection.selected_alpn_protocol() != "ntske/1":
                raise ValueError("Peer did not select NTS-KE")
            # Request NTPv4 with AEAD_AES_SIV_CMAC_256, then End of Message.
            connection.sendall(bytes.fromhex("80010002000080040002000f80000000"))
            selected = {}
            cookies = 0
            with connection.makefile("rb") as reader:
                for _ in range(64):
                    critical_type, length = struct.unpack("!HH", reader.read(4))
                    kind = critical_type & 0x7FFF
                    data = reader.read(length)
                    if len(data) != length:
                        raise ValueError("Truncated NTS-KE record")
                    if kind == 0:
                        if critical_type != 0x8000 or length or not cookies or selected != {1: 0, 4: 15}:
                            raise ValueError("Incomplete NTS-KE negotiation")
                        return cookies
                    if kind in (1, 4):
                        if kind in selected:
                            raise ValueError("Duplicate negotiation record")
                        selected[kind], = struct.unpack("!H", data)
                    elif kind == 5 and length:
                        cookies += 1
                    elif kind == 2 or (critical_type & 0x8000 and kind not in (3, 6, 7)):
                        raise ValueError(f"Unexpected NTS-KE record {kind}")
    raise ValueError("Missing NTS-KE end record")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host", nargs="?", default="time.cloudflare.com")
    count = negotiate(parser.parse_args().host)
    print(f"Negotiated NTPv4 and AES-SIV-CMAC-256, received {count} cookies")
