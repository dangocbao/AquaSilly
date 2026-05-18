"""
SeeTrue + EmotiBit → Browser bridge (OSC version)
==================================================
Reads gaze from SeeTrue (ZMQ port 3428) and heart rate from
EmotiBit Oscilloscope (OSC port 12345), forwards both to the
browser over WebSocket as {nx, ny, heart_rate}.
 
────────────────────────────────────────────────────────────
SETUP (one time)
────────────────────────────────────────────────────────────
    pip3 install -r requirements.txt
 
In the EmotiBit Oscilloscope, enable OSC output:
    Output List dropdown (top right) → enable OSC
    Default settings (127.0.0.1:12345) work out of the box.
 
────────────────────────────────────────────────────────────
MODE 1 — Local simulator mode (no hardware)
────────────────────────────────────────────────────────────
Terminal 1:  python3 gaze_simulator.py
Terminal 2:  python3 emotibit_simulator.py    (still uses ZMQ — works as before)
Terminal 3:  python3 bridge.py --hr_source sim
 
────────────────────────────────────────────────────────────
MODE 2 — Real EmotiBit (no glasses)
────────────────────────────────────────────────────────────
Terminal 1:  python3 gaze_simulator.py
Terminal 2:  (EmotiBit Oscilloscope running, OSC enabled)
Terminal 3:  python3 bridge.py
 
────────────────────────────────────────────────────────────
MODE 3 — Real glasses + real EmotiBit (the FULL demo)
────────────────────────────────────────────────────────────
Terminal 1:  (technician's SeeTrue setup running remotely)
Terminal 2:  (EmotiBit Oscilloscope running, OSC enabled)
Terminal 3:  python3 bridge.py --remote_ip 192.168.20.191
 
────────────────────────────────────────────────────────────
MODE 4 — Real glasses + simulated heart rate (fallback)
────────────────────────────────────────────────────────────
Terminal 1:  (technician's SeeTrue setup running remotely)
Terminal 2:  python3 emotibit_simulator.py
Terminal 3:  python3 bridge.py --remote_ip 192.168.20.191 --hr_source sim
"""
 
import argparse
import asyncio
import json
import zmq
import zmq.asyncio
import websockets
 
from pythonosc.dispatcher import Dispatcher
from pythonosc.osc_server import AsyncIOOSCUDPServer
 
# -------------------- CONFIG --------------------
ZMQ_EYE_PORT = 3428    # SeeTrue gaze
ZMQ_HR_PORT  = 3429    # EmotiBit SIMULATOR (ZMQ) — used when --hr_source sim
OSC_HR_HOST  = "0.0.0.0"
OSC_HR_PORT  = 12345   # EmotiBit Oscilloscope's default OSC output port
WS_HOST      = "localhost"
WS_PORT      = 8765
# ------------------------------------------------
 
# Latest data sent to the browser.
latest_data = {"nx": 0.5, "ny": 0.5, "heart_rate": 75.0}
 
 
# ============================================================
# Gaze reader (ZMQ — same as before)
# ============================================================
async def eye_reader(eye_ip):
    endpoint = f"tcp://{eye_ip}:{ZMQ_EYE_PORT}"
    ctx = zmq.asyncio.Context()
    sock = ctx.socket(zmq.PULL)
    sock.setsockopt(zmq.RCVHWM, 0)
    sock.connect(endpoint)
    print(f"✓ Listening for SeeTrue gaze on {endpoint}")
 
    sample_count = 0
    while True:
        text = await sock.recv_string()
        fields = text.split(";")
        try:
            event = fields[20].strip() if len(fields) > 20 else ""
            if event == "NA":
                continue
 
            nx = float(fields[2])
            ny = float(fields[3])
 
            if nx == 0.0 and ny == 0.0:
                continue
 
            latest_data["nx"] = nx
            latest_data["ny"] = ny
 
            sample_count += 1
            if sample_count == 1:
                print(f"✓ First gaze sample: nx={nx:.3f} ny={ny:.3f}")
            elif sample_count % 300 == 0:
                print(f"  Gaze sample {sample_count}: nx={nx:.3f} ny={ny:.3f}")
        except (ValueError, IndexError):
            pass
 
 
# ============================================================
# Heart rate via OSC — from real EmotiBit Oscilloscope
# ============================================================
_hr_first_received = False
 
def _osc_hr_handler(address, *args):
    """Called whenever EmotiBit sends an HR OSC message."""
    global _hr_first_received
    if not args:
        return
    try:
        hr = float(args[0])
        if hr <= 0:
            return
        latest_data["heart_rate"] = hr
        if not _hr_first_received:
            print(f"✓ First HR sample (OSC): {hr:.1f} bpm  (channel: {address})")
            _hr_first_received = True
    except (ValueError, TypeError):
        pass
 
 
async def hr_osc_server():
    """Listen for OSC messages from EmotiBit Oscilloscope."""
    dispatcher = Dispatcher()
    # Match any HR-related OSC address. EmotiBit usually sends to /EmotiBit/0/HR or /HR
    dispatcher.map("/EmotiBit/*/HR", _osc_hr_handler)
    dispatcher.map("/HR", _osc_hr_handler)
    dispatcher.map("/*/HR", _osc_hr_handler)
 
    loop = asyncio.get_running_loop()
    server = AsyncIOOSCUDPServer((OSC_HR_HOST, OSC_HR_PORT), dispatcher, loop)
    transport, protocol = await server.create_serve_endpoint()
    print(f"✓ Listening for EmotiBit HR via OSC on udp://{OSC_HR_HOST}:{OSC_HR_PORT}")
    print(f"  (waiting for first sample — make sure OSC is enabled in Oscilloscope)")
    # Keep the server alive forever
    while True:
        await asyncio.sleep(3600)
 
 
# ============================================================
# Heart rate via ZMQ — from our fake simulator
# ============================================================
async def hr_zmq_simulator_reader():
    endpoint = f"tcp://127.0.0.1:{ZMQ_HR_PORT}"
    ctx = zmq.asyncio.Context()
    sock = ctx.socket(zmq.PULL)
    sock.setsockopt(zmq.RCVHWM, 0)
    sock.connect(endpoint)
    print(f"✓ Listening for FAKE heart rate on {endpoint}")
 
    first_received = False
    while True:
        text = await sock.recv_string()
        parts = text.split(";")
        if len(parts) == 2 and parts[0] == "HR":
            try:
                latest_data["heart_rate"] = float(parts[1])
                if not first_received:
                    print(f"✓ First HR sample (sim): {latest_data['heart_rate']:.1f} bpm")
                    first_received = True
            except ValueError:
                pass
 
 
# ============================================================
# WebSocket: forward latest data to browser
# ============================================================
async def ws_handler(websocket):
    print("✓ Browser connected")
    try:
        while True:
            await websocket.send(json.dumps(latest_data))
            await asyncio.sleep(1 / 60)
    except websockets.exceptions.ConnectionClosed:
        print("✗ Browser disconnected")
 
 
async def main(eye_ip, hr_source):
    print(f"✓ Bridge running on ws://{WS_HOST}:{WS_PORT}")
 
    asyncio.create_task(eye_reader(eye_ip))
 
    if hr_source == "osc":
        asyncio.create_task(hr_osc_server())
    else:
        asyncio.create_task(hr_zmq_simulator_reader())
 
    async with websockets.serve(ws_handler, WS_HOST, WS_PORT):
        await asyncio.Future()
 
 
if __name__ == "__main__":
    parser = argparse.ArgumentParser(
        description="SeeTrue + EmotiBit → Browser bridge"
    )
    parser.add_argument(
        "--remote_ip",
        default=None,
        help="SeeTrue remote IP (e.g. 192.168.20.191). "
             "Omit to use the local gaze simulator on 127.0.0.1.",
    )
    parser.add_argument(
        "--hr_source",
        choices=["osc", "sim"],
        default="osc",
        help="Heart rate source. 'osc' = real EmotiBit Oscilloscope (default). "
             "'sim' = fake heart rate from emotibit_simulator.py",
    )
    args = parser.parse_args()
 
    eye_ip = args.remote_ip if args.remote_ip else "127.0.0.1"
 
    print(f"Mode: {'REMOTE glasses' if args.remote_ip else 'LOCAL gaze simulator'}")
    print(f"Heart rate: {'REAL EmotiBit (OSC)' if args.hr_source == 'osc' else 'FAKE simulator (ZMQ)'}")
    print()
 
    asyncio.run(main(eye_ip, args.hr_source))