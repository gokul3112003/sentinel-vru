# Sentinel-VRU — Idea Description

**Challenge:** IIT Madras Road Safety Innovation Challenge & Hackathon 2027  
**Theme:** Protecting Two-Wheeler Riders and Pedestrians on Indian Roads  
**Solution Name:** **Sentinel-VRU (Vulnerable Road User Shield)**

---

## 1. The Problem

India accounts for the world's highest absolute road-traffic fatality toll, and the burden falls disproportionately on **Vulnerable Road Users (VRUs)**—two-wheeler riders and pedestrians.

According to the Ministry of Road Transport and Highways (MoRTH) *Road Accidents in India* reports:
- **2022:** 4,61,312 accidents, **1,68,491 deaths** — **44.5%** two-wheeler riders and **19.5%** pedestrians (~64% combined).
- **2023:** 4,80,583 accidents, **1,72,890 deaths** — **44.8%** two-wheeler riders (~79,533 lives lost; **~9 riders every hour**) and **~20.4%** pedestrians (**>65% combined** with cyclists).
- Over **66%** of all road crash victims are in the prime working age group of **18–45 years**, inflicting devastating social and economic losses on Indian families.

### Why Existing Solutions Fail on Indian Roads
1. **ADAS is built for cars, not bikes or walkers:** Commercial driver-assistance hardware costs ₹40,000–₹1,50,000 and targets Western highway lanes.
2. **Visual dashboards distract riders:** Looking down at a map or phone screen while riding a scooter in mixed traffic *increases* crash risk.
3. **Connectivity & cloud latency break real-time safety:** Dead cellular zones, monsoon glare, and 400–800 ms cloud round-trips make cloud-only AI unusable for collision avoidance.
4. **Civic feedback loops are manual and reactive:** Municipalities only patch potholes or repaint unmarked speed breakers *after* crashes or viral complaints.

---

## 2. Our Solution: Sentinel-VRU

**Sentinel-VRU** is an **offline-first, edge-AI safety co-pilot and crowd hazard-intelligence platform** designed specifically for Indian two-wheeler riders and pedestrians.

It delivers two tightly coupled layers:
- **Active Protection (Milliseconds):** Real-time edge vision processes handlebar-cam, helmet-cam, or pedestrian phone-cam frames locally (<3 GB VRAM / CPU fallback), computes a **Dynamic Risk Score (0–100)** and **TTC proxy**, and triggers **hands-free spoken audio alerts** (e.g., *"Pothole ahead, 12 meters"*, *"Pedestrian crossing left"*, *"Stop! Fast vehicle approaching ahead"*).
- **Preventive Civic Intelligence (Days/Weeks):** High-severity hazards are automatically geotagged offline (SQLite + IndexedDB), aggregated into a **VRU Blackspot Heatmap** on OpenStreetMap, and exported in one click as a structured **Municipal Hazard Audit Report (PDF & JSON)** with actionable work orders for local road authorities.

---

## 3. Core Innovation

| Innovation | What Makes It Different |
| :--- | :--- |
| **Dual VRU Mode Switcher** | Instant physics-informed risk re-weighting between **Two-Wheeler Rider Mode** (prioritizes potholes, unmarked speed breakers, blind-spot pedestrians, stray cattle, lane cuts) and **Pedestrian Safe-Walk Mode** (prioritizes fast-approaching vehicles & unsafe crossings). |
| **Hybrid Edge Vision (`YOLOv8n-ONNX` + `RoadCV`)** | Standard COCO models lack Indian road-surface hazards. We fuse ONNX YOLOv8n with a lightweight OpenCV asphalt-cavity & horizontal-ridge detector—achieving real-time **5–11 ms/frame on CPU** with strict `<3 GB VRAM` capping. |
| **Optical Expansion TTC Proxy** | Estimates Time-to-Collision directly from monocular bounding-box expansion rate (`TTC ≈ 2 / (dA/A / dt)`) blended with ground-plane perspective distance—requiring **zero LiDAR or radar**. |
| **Voice-First + Sunlight Signage HUD** | Eliminates eyes-off-road distraction via priority-gated Web Speech TTS and a high-contrast charcoal/amber/crimson/emerald UI with a dedicated **Sunlight Mode**. |
| **Offline-First Closed Civic Loop** | Every ride passively audits road infrastructure and stores hazards locally when offline, turning riders and walkers into an automated civic-safety sensing network. |

---

## 4. Technical Feasibility

- **Hardware-Agnostic Edge Runtime:** Runs smoothly on any entry-level laptop CPU, Jetson Orin Nano, Raspberry Pi 5, or budget Android device via ONNX Runtime (`<3 GB VRAM` cap, automatic CPU fallback).
- **Zero API Keys / Zero Paid Cloud:** OpenStreetMap/Leaflet for mapping, SQLite + IndexedDB for local persistence, Web Speech API for zero-latency local TTS, ReportLab for PDF export.
- **Working End-to-End Prototype:** Bundled with 3 synthetic Indian road scenarios (Chennai/IITM, Guindy, OMR) plus support for arbitrary MP4/WebM dashcam uploads and live webcam streaming via WebSockets.
- **Privacy by Design:** Raw video frames are processed ephemerally in memory; only anonymous structured hazard metadata (class, risk score, GPS, timestamp) is persisted for the civic map.

---

## 5. Scalability Roadmap

1. **Pilot Phase (Months 1–3):** Deploy on 50 campus/delivery two-wheelers across the **IIT Madras — Adyar — Guindy — OMR corridor**, partnering with Chennai Traffic Police / GCC to benchmark pothole and blind-spot precision.
2. **Dataset & Model Upgrade (Months 3–6):** Fine-tune **YOLOv8n-INT8** on the **Indian Driving Dataset (IDD)** + collected anonymized edge-case frames, adding regional voice packs (Tamil, Hindi, Telugu, Kannada).
3. **Fleet & OEM Scale (Months 6–18):** Bundle Sentinel-VRU as a background SDK for food/last-mile delivery fleets (Swiggy/Zomato/Zepto riders), EV two-wheeler OEMs (smart mirrors/helmet Bluetooth audio), and municipal corporation GIS dashboards (Smart Cities Mission).

---

## 6. Projected Impact

- **Rider & Pedestrian Survival:** Early 1.5–3.0 s audio warnings give VRUs critical reaction margin against sudden braking, blind-spot encroachments, unmarked speed breakers, and darting pedestrians.
- **Proactive Civic Maintenance:** Converts passive daily commutes into continuous automated road-surface audits—reducing time-to-patch for monsoon potholes and prioritizing street lighting & zebra crossings at high-risk corridors.
- **Equity at Scale:** Requires **zero expensive vehicle hardware**—making advanced collision warning accessible to India's 25+ crore two-wheeler riders and hundreds of millions of daily pedestrians.
