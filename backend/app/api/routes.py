"""Sentinel-VRU REST & WebSocket API routes."""
from __future__ import annotations

import base64
import json
import shutil
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional

import cv2
import numpy as np
from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile, WebSocket, WebSocketDisconnect
from fastapi.responses import JSONResponse, Response

from app.config import SAMPLE_VIDEOS_DIR, UPLOAD_DIR
from app.core.database import (
    clear_live_hazards,
    compute_analytics,
    create_trip,
    insert_hazard,
    list_hazards,
    load_gps_traces,
    mark_hazards_synced,
)
from app.core.vision_engine import EdgeVisionEngine
from app.models.schemas import (
    HazardLogCreate,
    OperatingMode,
    SyncPayload,
    TripCreate,
)
from app.services.report_service import build_municipal_json, build_municipal_pdf
from app.services.sample_generator import SAMPLE_VIDEOS_META
from app.services.video_processor import ProcessingSession, process_uploaded_video_summary

router = APIRouter(prefix="/api")

vision_engine = EdgeVisionEngine()
processing_session = ProcessingSession(vision_engine)


@router.get("/health")
def health():
    return {
        "status": "ok",
        "service": "Sentinel-VRU Backend",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "engine": vision_engine.get_status(),
    }


@router.get("/engine/status")
def engine_status():
    return vision_engine.get_status()


@router.post("/session/reset")
def reset_session():
    processing_session.reset()
    return {"status": "reset"}


@router.get("/samples/videos")
def list_sample_videos():
    items = []
    for meta in SAMPLE_VIDEOS_META:
        fpath = SAMPLE_VIDEOS_DIR / meta["filename"]
        items.append(
            {
                **meta,
                "exists": fpath.exists(),
                "size_kb": round(fpath.stat().st_size / 1024, 1) if fpath.exists() else 0,
                "video_url": f"/media/samples/{meta['filename']}",
            }
        )
    return {"videos": items}


@router.post("/samples/videos/{sample_id}/analyze")
def analyze_sample_video(
    sample_id: str,
    mode: OperatingMode = Query("two_wheeler"),
):
    meta = next((m for m in SAMPLE_VIDEOS_META if m["id"] == sample_id), None)
    if not meta:
        raise HTTPException(status_code=404, detail="Sample video not found")
    fpath = SAMPLE_VIDEOS_DIR / meta["filename"]
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="Sample video asset missing on disk")
    trip = create_trip(mode=mode, corridor=meta["corridor"], source_name=meta["title"])
    result = process_uploaded_video_summary(
        video_path=str(fpath),
        session=processing_session,
        mode=mode,
        trip_id=trip.id,
        source_name=meta["id"],
        sample_stride=3,
        max_samples=38,
    )
    return result


@router.get("/samples/videos/{sample_id}/frame/{frame_idx}")
def get_sample_video_frame(
    sample_id: str,
    frame_idx: int,
    mode: OperatingMode = Query("two_wheeler"),
    trip_id: Optional[str] = Query(None),
    return_annotated: bool = Query(True),
):
    """Serve & analyze a single frame from a bundled sample MP4 (codec-agnostic browser playback)."""
    meta = next((m for m in SAMPLE_VIDEOS_META if m["id"] == sample_id), None)
    if not meta:
        raise HTTPException(status_code=404, detail="Sample video not found")
    fpath = SAMPLE_VIDEOS_DIR / meta["filename"]
    if not fpath.exists():
        raise HTTPException(status_code=404, detail="Sample video missing")

    cap = cv2.VideoCapture(str(fpath))
    if not cap.isOpened():
        raise HTTPException(status_code=500, detail="Unable to open sample clip")
    try:
        total = int(cap.get(cv2.CAP_PROP_FRAME_COUNT) or 1)
        fps = float(cap.get(cv2.CAP_PROP_FPS) or 12.0)
        safe_idx = frame_idx % max(1, total)
        cap.set(cv2.CAP_PROP_POS_FRAMES, safe_idx)
        ok, frame = cap.read()
        if not ok or frame is None:
            raise HTTPException(status_code=404, detail="Frame read failed")
        frame = cv2.resize(frame, (640, 360))
        res = processing_session.analyze_frame(
            frame_bgr=frame,
            mode=mode,
            frame_index=safe_idx,
            timestamp_sec=safe_idx / max(1.0, fps),
            trip_id=trip_id,
            source=f"sample:{sample_id}",
            return_annotated=return_annotated,
            corridor=meta["corridor"],
        )
        return res
    finally:
        cap.release()


@router.get("/samples/traces")
def get_gps_traces():
    return {"traces": load_gps_traces()}


@router.post("/trips")
def start_trip(payload: TripCreate):
    trip = create_trip(mode=payload.mode, corridor=payload.corridor, source_name=payload.source_name)
    processing_session.reset()
    return trip


@router.post("/analyze/frame")
async def analyze_frame_upload(
    file: UploadFile = File(...),
    mode: OperatingMode = Form("two_wheeler"),
    frame_index: int = Form(0),
    timestamp_sec: Optional[float] = Form(None),
    trip_id: Optional[str] = Form(None),
    source: str = Form("live_edge"),
    return_annotated: bool = Form(True),
    gps_lat: Optional[float] = Form(None),
    gps_lng: Optional[float] = Form(None),
    corridor: Optional[str] = Form(None),
):
    raw = await file.read()
    arr = np.frombuffer(raw, dtype=np.uint8)
    frame = cv2.imdecode(arr, cv2.IMREAD_COLOR)
    if frame is None:
        raise HTTPException(status_code=400, detail="Could not decode image frame")
    frame = cv2.resize(frame, (640, 360))
    res = processing_session.analyze_frame(
        frame_bgr=frame,
        mode=mode,
        frame_index=frame_index,
        timestamp_sec=timestamp_sec,
        trip_id=trip_id,
        source=source,
        return_annotated=return_annotated,
        gps_lat=gps_lat,
        gps_lng=gps_lng,
        corridor=corridor,
    )
    return res


@router.post("/analyze/video")
async def analyze_uploaded_video(
    file: UploadFile = File(...),
    mode: OperatingMode = Form("two_wheeler"),
    corridor: str = Form("Uploaded Indian Dashcam Clip"),
):
    suffix = Path(file.filename or "clip.mp4").suffix.lower() or ".mp4"
    if suffix not in (".mp4", ".avi", ".mov", ".mkv", ".webm"):
        raise HTTPException(status_code=400, detail="Unsupported video format. Use MP4, AVI, MOV, MKV, or WebM.")
    dest = UPLOAD_DIR / f"upload_{uuid.uuid4().hex[:10]}{suffix}"
    with dest.open("wb") as out:
        shutil.copyfileobj(file.file, out)

    trip = create_trip(mode=mode, corridor=corridor, source_name=file.filename or "Uploaded Video")
    try:
        result = process_uploaded_video_summary(
            video_path=str(dest),
            session=processing_session,
            mode=mode,
            trip_id=trip.id,
            source_name=file.filename or "upload",
            sample_stride=4,
            max_samples=36,
        )
        return result
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    finally:
        # Clean up temporary upload after analysis
        try:
            dest.unlink(missing_ok=True)
        except Exception:
            pass


@router.websocket("/ws/stream")
async def websocket_stream(ws: WebSocket):
    """Low-latency bidirectional frame-analysis socket for live webcam & video playback."""
    await ws.accept()
    try:
        while True:
            raw_msg = await ws.receive_text()
            msg = json.loads(raw_msg)
            img_b64 = msg.get("frame_b64", "")
            if "," in img_b64:
                img_b64 = img_b64.split(",", 1)[1]
            if not img_b64:
                continue
            buf = np.frombuffer(base64.b64decode(img_b64), dtype=np.uint8)
            frame = cv2.imdecode(buf, cv2.IMREAD_COLOR)
            if frame is None:
                continue
            frame = cv2.resize(frame, (640, 360))
            res = processing_session.analyze_frame(
                frame_bgr=frame,
                mode=msg.get("mode", "two_wheeler"),
                frame_index=int(msg.get("frame_index", 0)),
                timestamp_sec=msg.get("timestamp_sec"),
                trip_id=msg.get("trip_id"),
                source=msg.get("source", "webcam_live"),
                return_annotated=bool(msg.get("return_annotated", False)),
                gps_lat=msg.get("gps_lat"),
                gps_lng=msg.get("gps_lng"),
                corridor=msg.get("corridor"),
            )
            await ws.send_text(res.model_dump_json())
    except WebSocketDisconnect:
        return
    except Exception:
        return


@router.get("/hazards")
def get_hazards(
    limit: int = Query(200, ge=1, le=500),
    severity: Optional[str] = Query(None),
    hazard_type: Optional[str] = Query(None),
    unsynced_only: bool = Query(False),
):
    items = list_hazards(limit=limit, severity=severity, hazard_type=hazard_type, unsynced_only=unsynced_only)
    return {"hazards": [h.model_dump() for h in items], "count": len(items)}


@router.post("/hazards")
def log_hazard_manual(payload: HazardLogCreate):
    rec = insert_hazard(payload)
    return rec


@router.post("/hazards/sync")
def sync_hazards(payload: SyncPayload):
    imported = 0
    if payload.hazards:
        for h in payload.hazards:
            insert_hazard(h)
            imported += 1
    synced = mark_hazards_synced(payload.hazard_ids)
    return {
        "status": "synced",
        "synced_count": synced,
        "imported_count": imported,
        "timestamp": datetime.now(timezone.utc).isoformat(),
    }


@router.delete("/hazards/live")
def reset_live_hazards():
    removed = clear_live_hazards()
    return {"removed": removed}


@router.get("/analytics/summary")
def analytics_summary():
    return compute_analytics(vision_engine.get_status())


@router.get("/reports/municipal.json")
def export_municipal_json():
    payload = build_municipal_json(vision_engine.get_status())
    return JSONResponse(
        content=payload,
        headers={
            "Content-Disposition": 'attachment; filename="sentinel-vru-municipal-report.json"'
        },
    )


@router.get("/reports/municipal.pdf")
def export_municipal_pdf():
    pdf_bytes = build_municipal_pdf(vision_engine.get_status())
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": 'attachment; filename="sentinel-vru-municipal-report.pdf"'
        },
    )
