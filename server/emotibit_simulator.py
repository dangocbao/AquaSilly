"""
emotibit_simulator.py
=====================
Fake EmotiBit heart rate server for testing without real hardware.
Streams oscillating heart rate (55-110 bpm) on tcp://127.0.0.1:3429.

Message format: "HR;<bpm_value>"  e.g. "HR;85.42"
Sample rate: 10 Hz

USAGE
-----
    python3 emotibit_simulator.py
    (then run bridge.py + open the HTML)
"""

import math
import time
import zmq


def run_emotibit_simulator():
    ctx = zmq.Context()
    sock = ctx.socket(zmq.PUSH)
    sock.bind("tcp://127.0.0.1:3429")
    print("💓 EmotiBit simulator running on tcp://127.0.0.1:3429")
    print("   Heart rate oscillates 55–110 bpm. Press Ctrl+C to stop.")

    base_hr = 75.0
    while True:
        # Two combined sine waves give a more organic, less-mechanical rhythm
        current_hr = (
            base_hr
            + math.sin(time.time() * 0.5) * 20
            + math.cos(time.time() * 0.1) * 15
        )

        message = f"HR;{current_hr:.2f}"

        try:
            sock.send_string(message, zmq.NOBLOCK)
        except zmq.Again:
            pass

        time.sleep(0.1)   # 10 Hz


if __name__ == "__main__":
    try:
        run_emotibit_simulator()
    except KeyboardInterrupt:
        print("\n🛑 EmotiBit simulator stopped.")
