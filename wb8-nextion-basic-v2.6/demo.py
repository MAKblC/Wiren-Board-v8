#!/usr/bin/env python3
"""Standalone Nextion bench test; no MQTT or actuator access."""
import argparse
import time
from datetime import datetime

END = b'\xff'*3
POLL = b'P'+END
CLICK = b'B'+END

class Demo:
    def __init__(self):
        self.count = 0
        self.buffer = bytearray()

    def feed(self, data):
        self.buffer.extend(data)
        frames = []
        while END in self.buffer:
            frame, _, rest = self.buffer.partition(END)
            self.buffer = bytearray(rest)
            if frame in (b'P', b'B'):
                frames.append(bytes(frame))
        if len(self.buffer) > 1024:
            self.buffer.clear()
        return frames

    def reply(self, frame):
        if frame == b'B':
            self.count += 1
        temp = 24.0 + (self.count % 10)*0.1
        cmds = [f'tTime.txt="{datetime.now():%H:%M:%S}"',
                f'tTemp.txt="{temp:.1f} C"', f'nCount.val={self.count}',
                'tLink.txt="ONLINE"', 'tLink.pco=2016', 'vaAge.val=0']
        return b''.join(x.encode('ascii')+END for x in cmds)

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--port', required=True)
    p.add_argument('--baud', type=int, default=9600)
    args = p.parse_args()
    import serial
    demo = Demo()
    print(f'Listening on {args.port}, {args.baud}, 8N1', flush=True)
    with serial.Serial(args.port, args.baud, timeout=0.1, write_timeout=1, exclusive=True) as ser:
        last = None
        while True:
            for frame in demo.feed(ser.read(ser.in_waiting or 1)):
                time.sleep(0.035) # allow auto-direction converter to release bus
                ser.write(demo.reply(frame))
                ser.flush()
                last = time.monotonic()
                if frame == b'B':
                    print(f'Button: count={demo.count}', flush=True)
            if last is not None and time.monotonic()-last > 4:
                print('Display polling lost', flush=True)
                last = None

if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print('\nStopped')
