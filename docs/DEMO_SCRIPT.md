# Sentinel-VRU — 2 to 3 Minute Demo Recording Script

**Target Duration:** 2 minutes 35 seconds  
**Setup Before Recording:**
1. Run `start.bat` (or `start.sh` / `docker compose up --build`).
2. Open `http://localhost:5173` in Chrome/Edge at `1280×720` or `1920×1080` fullscreen.
3. Ensure system audio is enabled for recording so judges hear the hands-free spoken alerts!
4. Keep one short real Indian dashcam `.mp4` clip handy on Desktop for the optional upload beat.

---

## Timeline & Narration

### **0:00 – 0:25 | Hook & Problem Framing**
- **On screen:** Full Sentinel-VRU dashboard idle on Night Signage mode, showing the Chennai IIT Madras corridor map, seeded hazards, and clean HUD.
- **Say:**  
  *"In India, over 1.72 lakh people die in road crashes every year—and more than 65% are two-wheeler riders and pedestrians. They have zero airbags and zero ADAS. Meet **Sentinel-VRU**: an offline-first, edge-AI safety co-pilot and crowd hazard map built specifically for Indian roads."*

### **0:25 – 0:55 | Live Edge Vision — Two-Wheeler Rider Mode**
- **Action:** Click **Play & Detect** on **"Chennai Surface Hazards (Adyar → IITM)"** (ensure **Voice ON** is enabled).
- **On screen:** Point mouse toward the live ego-lane trapezoid, bounding boxes (`Pothole`, `Speed Breaker`, `Lane Cut`, `Two-Wheeler`), Dynamic Risk gauge swinging into amber/crimson, Min TTC proxy dropping, and inference latency (~5–11 ms CPU).
- **Let audio speak:** Pause 2–3 seconds so judges clearly hear *"Pothole ahead..."* / *"Unmarked speed breaker ahead..."* / *"Vehicle cutting in from right!"*
- **Say:**  
  *"Notice there are no cloud APIs here. Our hybrid YOLOv8n-ONNX plus RoadCV engine runs strictly under 3 GB VRAM—with automatic CPU fallback—detecting Indian road-specific hazards in real time. From bounding-box expansion rate and ground perspective, it computes a live Dynamic Risk Score and Time-to-Collision proxy, speaking concise alerts so riders keep their eyes on the road."*

### **0:55 – 1:25 | Blind-Spot & Pedestrian Safe-Walk Mode Switcher**
- **Action:** Click **"Urban Blind-Spot & Stray Obstacle (Guindy)"**, let it play 5 seconds. Then click **Pedestrian Safe-Walk** in the top mode switcher and select **"Pedestrian Safe-Walk Dusk Crossing (OMR)"** and press **Play & Detect**.
- **On screen:** Show the top mode button turn emerald, risk scores re-weight for fast-approaching vehicles, and the spoken alert shifts to pedestrian guidance (*"Stop! Fast vehicle approaching..."*).
- **Say:**  
  *"Sentinel-VRU protects both sides of the road. In Guindy market, it warns two-wheelers about blind-spot pedestrians and stray cattle. With one tap, **Pedestrian Safe-Walk Mode** flips the risk engine to guard walkers against fast-approaching vehicles during dusk crossings on OMR."*

### **1:25 – 1:50 | Sunlight Contrast & Real Input Flexibility**
- **Action:** Click the **Sunlight** toggle in the top bar for 3 seconds (show crisp outdoor readability!), then toggle back to **Night** (or keep Sunlight). Briefly click **Upload Video** and **Live Webcam** tabs to show they are wired and ready.
- **Say:**  
  *"Because Indian riders face harsh noon glare, our signage-inspired UI switches instantly between Night and Sunlight high-contrast modes—no purple gradients, zero clutter. Users can analyze bundled demos, upload any dashcam MP4, or arm a live webcam or handlebar phone camera over WebSocket."*

### **1:50 – 2:20 | Offline-First Crowd Hazard Map & Civic Action**
- **Action:** Scroll/point to the **Offline-First Crowd Hazard Map (OSM)** showing newly logged pins from the playback + red VRU Blackspot heatmap circles around Sardar Patel Rd / IIT Madras Main Gate. Click one pin to open its popup (GPS, risk, TTC, action). Click **Queue / Sync** chip, then switch to **Bengaluru** and back to **Chennai IITM**.
- **Say:**  
  *"Every high-severity detection is automatically geotagged offline into SQLite and browser IndexedDB—zero data lost in cellular dead zones. Our heatmap highlights safe green stretches versus crimson VRU blackspots along the Adyar–IIT Madras corridor, ready to sync when connectivity returns."*

### **2:20 – 2:40 | Municipal Report Export & Close**
- **Action:** Click **Municipal PDF** button in **Civic Action & Safety Analytics** and briefly open the downloaded PDF showing KPI table, priority corridors, and actionable civic work orders.
- **Say:**  
  *"Finally, Sentinel-VRU closes the civic loop: one click exports a print-ready Municipal Hazard Audit PDF for Greater Chennai Corporation and Traffic Police—turning daily commutes into safer roads for everyone. Thank you!"*
