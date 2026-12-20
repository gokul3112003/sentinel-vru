# Sentinel-VRU (Vulnerable Road User Shield)

> **IIT Madras Road Safety Innovation Challenge & Hackathon 2027**  
> **Theme:** Protecting Two-Wheeler Riders and Pedestrians on Indian Roads

**Sentinel-VRU** is an offline-first, edge-AI safety co-pilot and crowd hazard-intelligence platform built specifically for **Indian two-wheeler riders and pedestrians**. It transforms any handlebar-mounted phone, dashcam, or laptop edge unit into a real-time spoken-alert hazard shield that also maps recurring blackspots for municipal road authorities.

---

## Problem Statement

According to the **Ministry of Road Transport and Highways (MoRTH) *Road Accidents in India* reports**:
- **2022:** 4,61,312 crashes and **1,68,491 fatalities** — two-wheelers accounted for **44.5%** and pedestrians **19.5%** (~64% combined).
- **2023:** 4,80,583 crashes and **1,72,890 fatalities** — two-wheelers reached **44.8%** (~79,500 deaths, ~9 riders every hour) and pedestrians **~20.4%** (>65% combined with cyclists).
- Over **66%** of victims are young productive adults aged **18–45 years**.

Unlike passenger cars, two-wheelers and pedestrians have zero crumple zones or ADAS suites. Sentinel-VRU delivers low-cost, **offline-first, voice-first** protection tuned to Indian road anomalies that standard Western ADAS misses: **potholes, unmarked speed breakers, blind-spot pedestrians, stray cattle/obstacles, close two-wheelers, and sudden lane-cutting vehicles**.

---

## Architecture

```mermaid
flowchart LR
    subgraph Input["Edge Video & Sensor Inputs"]
        A1["Bundled Indian<br/>Test Clips (MP4)"]
        A2["Uploaded Dashcam /<br/>Helmet-Cam Video"]
        A3["Live Webcam /<br/>Phone Camera"]
        G["GPS Trace /<br/>Simulated Corridor"]
    end

    subgraph Backend["FastAPI Edge Vision Backend (<3GB VRAM / CPU)"]
        VE["Vision Engine<br/>YOLOv8n-ONNX + RoadCV"]
        TR["IoU / Centroid Tracker<br/>Expansion & Lateral Vel."]
        RE["Dynamic Risk Engine<br/>Score 0–100 + TTC Proxy"]
        DB[("SQLite Offline Store<br/>Hazards & Trips")]
        REP["Report Service<br/>JSON & Municipal PDF"]
    end

    subgraph Frontend["React / TS / Vite Safety-Signage HUD"]
        HUD["High-Contrast Alert HUD<br/>Night & Sunlight Modes"]
        TTS["Hands-Free Audio<br/>Web Speech API TTS"]
        MAP["Leaflet OSM Map<br/>VRU Blackspot Heatmap"]
        IDB[("IndexedDB Cache<br/>Sync Queue")]
        AN["Civic Action &<br/>Safety Analytics"]
    end

    A1 & A2 & A3 --> VE
    G --> RE
    VE --> TR --> RE
    RE -->|"REST / WebSocket"| HUD
    RE -->|"Severity >= 55"| DB
    HUD --> TTS
    DB <--> IDB
    IDB --> MAP
    DB --> AN
    DB --> REP
```

---

## Key Features

1. **Real-Time Edge Vision Engine (`YOLOv8n-ONNX` + `OpenCV RoadCV`)**
   - Strictly capped under **3 GB VRAM** (`CUDAExecutionProvider` memory limit) with automatic **CPU fallback**.
   - Runs **YOLOv8n ONNX Runtime** seamlessly when `backend/models/yolov8n.onnx` is present, and automatically falls back to a fast multi-cue OpenCV Edge Hybrid detector (**5–11 ms/frame on CPU**) so the prototype works out-of-the-box with zero external weight downloads.
   - Detects: **potholes/surface anomalies, unmarked speed breakers, pedestrians in blind spots, two-wheelers, stray animals/obstacles, sudden lane-cutting vehicles, and fast approaching vehicles**.
   - Computes **Dynamic Risk Score (0–100)** and **Time-to-Collision (TTC) proxy** from optical bounding-box expansion rate + ego-speed ground perspective.

2. **Two-Wheeler & Pedestrian Alert HUD**
   - Crisp **safety-signage contrast palette** (matte charcoal, amber, crimson, emerald — zero glassmorphism, zero purple-black themes) with a **Sunlight / Night Mode toggle**.
   - **Hands-Free Audio Warnings (Web Speech API)** with Indian-English voice preference and priority cooldown gating (e.g., *"Pothole ahead, 12 meters"*, *"Pedestrian crossing left, 8 meters"*, *"Stop! Fast vehicle approaching from ahead"*).
   - **Mode Switcher:** Instant re-weighting between **Two-Wheeler Rider Mode** and **Pedestrian Safe-Walk Mode**.

3. **Offline-First Crowd Hazard Map (OpenStreetMap / Leaflet)**
   - Automatically logs high-severity hazards (`risk >= 55`) with GPS coordinates, timestamp, distance, TTC, and hazard type.
   - Renders **VRU Blackspot Heatmap circles** and color-coded corridor stretches (**Emerald Safe / Amber Caution / Crimson Blackspot**).
   - Offline caching via **SQLite + IndexedDB** with sync-queue tracking and one-click **JSON export**.

4. **Civic Action & Safety Analytics Panel**
   - Tracks **Trip Safety Score**, **Hazards Avoided**, severity distribution, and **Priority Blackspot Corridors**.
   - One-click export of a structured **Municipal Hazard Audit Report** (**JSON & print-ready PDF**) for Greater Chennai Corporation / Urban Local Bodies / Traffic Police.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11, FastAPI, Uvicorn, Pydantic v2, WebSockets |
| **Edge Vision** | ONNX Runtime (`<3GB VRAM` cap + CPU fallback), OpenCV, NumPy, optional Ultralytics YOLOv8n export script |
| **Storage & Sync** | SQLite (WAL mode) + Browser IndexedDB offline cache |
| **Reporting** | ReportLab PDF + structured Municipal JSON |
| **Frontend** | React 18, TypeScript, Vite, Leaflet (OpenStreetMap), Lucide Icons, Web Speech API TTS |
| **Packaging** | `start.bat` (Windows), `start.sh` (Linux/macOS), `docker-compose.yml` |

---

## Reference Heritage

This prototype inspected `Gokzz-glitch/sentinel_app` (Expo React Native starter scaffold) and follows the offline-first FastAPI + React/TypeScript/Vite engineering pattern established in `Gokzz-glitch/chakra-voice-hud`. *(Note: No public `SmartSalai` / `Edge-Sentinel` repository was accessible on `Gokzz-glitch`; if private, its mobile capture layer can connect directly to `/api/analyze/frame` or `/api/ws/stream`.)*

---

## Quick Start (1 Command)

### Windows
```bat
start.bat
```
### Linux / macOS
```bash
chmod +x start.sh && ./start.sh
```
### Docker Compose
```bash
docker compose up --build
```

Then open **http://localhost:5173** (local dev) or **http://localhost:4173** (Docker).  
API Swagger docs: **http://localhost:8000/docs**.

### Optional: Plug in YOLOv8n ONNX Weights
```bash
pip install ultralytics onnx
python backend/scripts/export_yolov8n_onnx.py
```
Place any custom IDD (Indian Driving Dataset) fine-tuned `yolov8n.onnx` at `backend/models/yolov8n.onnx` and restart — the engine automatically switches to `YOLOv8n-ONNX + RoadCV`.

---

## Out-of-the-Box Demo Assets (`sample_data/`)

Generated automatically on first launch if absent:
- `sample_data/videos/chennai_pothole_speedbreaker.mp4` — Adyar → IIT Madras potholes, unmarked speed breaker, auto lane-cut
- `sample_data/videos/blindspot_pedestrian_stray.mp4` — Guindy market pedestrians in blind spots, stray cattle obstacle
- `sample_data/videos/pedestrian_safewalk_crossing.mp4` — OMR dusk Pedestrian Safe-Walk crossing with fast vehicles
- `sample_data/chennai_gps_trace.json` & `sample_data/bengaluru_gps_trace.json`
- `sample_data/seed_hazards.json` — 18 pre-seeded Chennai/IITM blackspot hazards + 2 completed trips

---

## Repository Documentation

- [docs/IDEA_DESCRIPTION.md](docs/IDEA_DESCRIPTION.md) — Judge-ready idea document (Stats, Solution, Innovation, Feasibility, Scalability, Impact)
- [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md) — 2–3 minute step-by-step screen-recording script
- [docs/PITCH_DECK_OUTLINE.md](docs/PITCH_DECK_OUTLINE.md) — 10-slide presentation outline
