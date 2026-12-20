# Sentinel-VRU — 10-Slide Pitch Deck Outline

**Event:** IIT Madras Road Safety Innovation Challenge & Hackathon 2027  
**Theme:** Protecting Two-Wheeler Riders and Pedestrians  
**Visual Style Recommendation:** Matte Charcoal (`#141619`), Warm Off-White (`#F4F3EE`), Safety Amber (`#F59E0B`), Stop Crimson (`#DC2626`), Safe Emerald (`#059669`). Clean flat typography, bold KPIs, no purple gradients.

---

### **Slide 1 — Title Slide**
- **Title:** **SENTINEL-VRU** — *Vulnerable Road User Shield*
- **Subtitle:** Offline-First Edge-AI Safety Co-Pilot & Crowd Hazard Intelligence for Two-Wheeler Riders and Pedestrians
- **Footer:** IIT Madras Road Safety Innovation Challenge & Hackathon 2027 | Team Name | GitHub Link

### **Slide 2 — The Silent Epidemic on Indian Roads**
- **Hero KPIs (MoRTH *Road Accidents in India* 2022–2023):**
  - **1,72,890** total fatalities in 2023 (**+2.6%** YoY)
  - **44.8%** Two-Wheeler Riders (~79,500 deaths — **9 riders/hour**)
  - **~20.4%** Pedestrians (**>65% combined VRU share**)
  - **66%+** victims aged **18–45 years**
- **Visual:** Clean horizontal stacked bar highlighting VRU share vs. all other vehicles.

### **Slide 3 — Why Current Safety Tech Fails VRUs**
- **Four Gaps:**
  1. Car ADAS costs ₹40k–₹1.5L and ignores two-wheelers & walkers.
  2. Cloud-only AI suffers 400–800 ms latency and drops in dead zones.
  3. Screen-heavy navigation apps pull riders' eyes off traffic.
  4. Civic agencies lack automated, continuous blackspot reporting.

### **Slide 4 — Introducing Sentinel-VRU**
- **Core Promise:** *Zero new vehicle hardware. Eyes-free audio protection. Automated civic road audit.*
- **Two-Layer Value:**
  - **Real-Time Shield (<100 ms):** Detect → Score Risk/TTC → Speak Alert.
  - **Crowd Intelligence (Offline-First):** Log GPS → Blackspot Heatmap → Municipal PDF Work Order.

### **Slide 5 — System Architecture (Edge-to-Civic Pipeline)**
- **Diagram:** Embed the Mermaid architecture flowchart from `README.md`:
  - Inputs (Helmet/Dashcam Video, Sample Clips, Live Webcam, GPS)
  - Edge Vision (`YOLOv8n-ONNX` <3GB VRAM + `RoadCV` CPU fallback)
  - Temporal Tracker → Dynamic Risk Engine (`0–100`, TTC Proxy)
  - Dual Outputs: Voice/Signage HUD + Offline SQLite/IndexedDB → OSM Heatmap → Municipal PDF/JSON

### **Slide 6 — Key Technical Innovations**
1. **Indian Road Hybrid Detector:** Pairs `YOLOv8n-ONNX` with asphalt-cavity pothole & horizontal unmarked speed-breaker detection.
2. **Monocular TTC Proxy:** `TTC ≈ 2 / (dA/A / dt)` from bounding-box expansion rate + ego-speed fallback (no LiDAR required).
3. **Dual VRU Mode Engine:** Instant re-weighting between **Two-Wheeler Rider Mode** and **Pedestrian Safe-Walk Mode**.
4. **Priority-Gated Voice Co-Pilot:** Concise offline-friendly spoken cues in Indian English with cooldown suppression.

### **Slide 7 — Live Prototype Walkthrough (Screenshots)**
- **3 Crisp Screenshots:**
  - Annotated Alert HUD detecting Pothole / Speed Breaker / Auto Lane-Cut (Night Signage Mode)
  - Sunlight High-Contrast Mode on Pedestrian Safe-Walk Crossing
  - Chennai/IITM OpenStreetMap VRU Blackspot Heatmap + Municipal PDF Export preview

### **Slide 8 — Performance, Feasibility & Privacy**
- **Benchmarks (Measured on CPU-only Prototype):**
  - `5–11 ms/frame` hybrid edge inference (CPU); strictly `<3 GB VRAM` cap on GPU
  - `Zero API keys` required — runs offline in dead zones
  - Privacy-first: raw video never stored; only anonymous hazard coordinates/class persisted

### **Slide 9 — Deployment & Scalability Roadmap**
- **Phase 1 (0–3 mo):** 50-rider pilot along **Adyar → Sardar Patel Rd → IIT Madras → OMR** with local authorities.
- **Phase 2 (3–6 mo):** Fine-tune `YOLOv8n-INT8` on **Indian Driving Dataset (IDD)** + Tamil/Hindi/Telugu/Kannada voice packs.
- **Phase 3 (6–18 mo):** Integrate as SDK for last-mile delivery fleets, EV smart-mirrors, Bluetooth helmet audio, and Smart Cities GIS portals.

### **Slide 10 — Impact & Call to Action**
- **Impact Pillars:**
  - *Immediate:* 1.5–3.0 s early warning margin for riders and pedestrians
  - *Systemic:* Converts everyday commutes into continuous automated road-surface audits
  - *Inclusive:* Accessible safety co-pilot for 25+ crore Indian two-wheelers
- **Ask:** Pilot partnership & IDD field validation along the IIT Madras / Chennai corridor.
- **Footer:** Live Demo Ready | One-Command Startup (`start.bat` / `docker compose up`)
