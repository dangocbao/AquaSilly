# 🐟 Aquarium — A Meditative Gaze-Tracking Experience

A meditative aquarium driven by **eye gaze** and **heart rate**. Look at a spot on the screen and a fish appears and grows; look away and it swims off. Your heart rate shapes the water — calm pulse, calm waves; anxious pulse, choppier waves.

Built for the Thinkin' Rocks Hackathon 2026 with **SeeTrue eye-tracking glasses** and **EmotiBit biosensors**.

---

## 📁 Project structure

```
aquarium/
├── README.md                    ← you are here
├── aquarium_opening.html        ← the main app (open this in your browser)
│
├── server/
│   ├── bridge.py                ← merged bridge (gaze + heart rate)
│   ├── gaze_simulator.py        ← fake gaze for testing without glasses
│   ├── emotibit_simulator.py    ← fake heart rate for testing without EmotiBit
│   └── requirements.txt         ← Python dependencies
│
└── assets/
    ├── fish0.png                ← smallest fish (just hatched)
    ├── fish1.png
    ├── fish2.png
    ├── fish3.png
    └── fish4.png                ← biggest fish (fully grown)
```

---

## 🛠 Setup (one time only)

Install Python dependencies:

```bash
cd server
pip3 install -r requirements.txt
```

---

## ▶️ How to run

There are **two modes**: pick the one that fits your hardware situation.

### MODE 1 — Local simulator (no hardware needed)

For development, testing, or a fallback if hardware fails on demo day. Everything runs on your Mac.

Open **3 terminal tabs**, run one command in each:

```bash
# Terminal 1 — fake gaze (figure-of-eight pattern)
cd server
python3 gaze_simulator.py
```

```bash
# Terminal 2 — fake heart rate (oscillating 55-110 bpm)
cd server
python3 emotibit_simulator.py
```

```bash
# Terminal 3 — bridge that merges both streams
cd server
python3 bridge.py
```

Then open `aquarium_opening.html` in a browser. The opening ritual will play, then a red marker will trace a figure-eight while the water gently rolls.

### MODE 2 — Real SeeTrue glasses (the real demo)

For the actual demonstration with eye-tracking glasses.

```bash
# Terminal 1 — (skip; the technician's SeeTrue server runs remotely)
```

```bash
# Terminal 2 — fake heart rate
cd server
python3 emotibit_simulator.py
```

```bash
# Terminal 3 — bridge in remote mode (replace IP with the technician's IP)
cd server
python3 bridge.py --remote_ip 192.168.20.191
```

Then open `aquarium_opening.html` in a browser. Wear the glasses — the red marker now follows your real eye movement.

---

## 🌊 What you should see

1. **"breathe"** fades in and out
2. **"follow each dot with your eyes"** fades in and out
3. **4 red dots** pulse in the corners, one by one
4. **The aquarium opens** — water flows, bubbles rise, and fish appear at your gaze
5. As you look at a spot, a fish there **grows through 5 stages**
6. When you look away, the fish **swims off-screen**
7. Heart rate **changes the water turbulence** — calm = peaceful, fast = stormy

---

## 🛑 How to stop

Press **Ctrl+C** in each running terminal. Close the browser tab.

---

## 🐛 Troubleshooting

| Problem | Try this |
|---|---|
| `ModuleNotFoundError` when running Python files | Re-run `pip3 install -r requirements.txt` from the `server/` folder |
| Bridge says "address already in use" | Run `lsof -ti:8765 \| xargs kill -9` then try again |
| No fish appear in the browser | Check that `assets/fish0.png` through `fish4.png` exist next to the HTML |
| Browser shows a frozen red dot | Bridge isn't getting data. Check that the simulator(s) are running before the bridge |
| Real glasses don't update the marker | Make sure you used `--remote_ip <IP>` and the technician's server is running |

---

## 💡 Concept

The aquarium is a meditation on **attention and aliveness**. We give life by looking. We let things go by looking elsewhere. Our bodies — our actual heartbeats — shape the world around us.
