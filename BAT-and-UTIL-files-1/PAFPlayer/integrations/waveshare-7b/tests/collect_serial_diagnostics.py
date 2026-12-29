"""Record device timing diagnostics without toggling reset or boot pins."""
import argparse
from pathlib import Path
import time
import serial

parser = argparse.ArgumentParser()
parser.add_argument('output', type=Path)
parser.add_argument('--seconds', type=float, default=65)
args = parser.parse_args()
port = serial.Serial(port=None, baudrate=115200, timeout=.25)
port.port = 'COM5'
port.dtr = port.rts = False
with args.output.open('x', encoding='utf-8') as report, port:
    until = time.monotonic() + args.seconds
    while time.monotonic() < until:
        line = port.readline().decode('utf-8', 'replace').strip()
        if not line:
            continue
        report.write(line+'\n')
        report.flush()
        if any(word in line for word in ('Lyric', 'Cached', 'panic', 'Backtrace', 'Restarting', 'App version', 'verified', 'requested')):
            print(line, flush=True)
print('Saved '+str(args.output.resolve()), flush=True)
