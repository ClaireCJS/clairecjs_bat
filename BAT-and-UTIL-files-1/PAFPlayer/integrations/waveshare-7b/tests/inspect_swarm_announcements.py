"""Read fleet announcements without participating in leader election."""
import socket
import struct
import time

with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind(('', 36660))
    sock.settimeout(1)
    deadline = time.monotonic()+5
    while time.monotonic() < deadline:
        try:
            packet, peer = sock.recvfrom(128)
        except socket.timeout:
            continue
        if len(packet) == 24:
            magic, group, node, touch = struct.unpack('<I4sQQ', packet)
            if magic == 0x31574150:
                print(peer[0], socket.inet_ntoa(group), hex(node), touch, flush=True)
