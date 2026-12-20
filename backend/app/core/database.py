"""Offline-first SQLite database for Sentinel-VRU hazard logs, trips & GPS traces."""
from __future__ import annotations

import json
import sqlite3
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Optional

from app.config import DB_PATH, SAMPLE_DATA_DIR
from app.models.schemas import HazardLogCreate, HazardLogRecord, TripSummary

_lock = threading.Lock()


def _connect() -> sqlite3.Connection:
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL;")
    return conn


def init_db() -> None:
    """Create tables if they do not exist and seed initial Indian corridor data."""
    with _lock:
        conn = _connect()
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS hazards (
                    id TEXT PRIMARY KEY,
                    hazard_type TEXT NOT NULL,
                    label TEXT NOT NULL,
                    severity TEXT NOT NULL,
                    risk_score INTEGER NOT NULL,
                    distance_m REAL NOT NULL,
                    ttc_sec REAL,
                    lat REAL NOT NULL,
                    lng REAL NOT NULL,
                    corridor TEXT NOT NULL,
                    mode TEXT NOT NULL,
                    source TEXT NOT NULL,
                    confidence REAL NOT NULL,
                    recommended_action TEXT NOT NULL DEFAULT '',
                    trip_id TEXT,
                    timestamp TEXT NOT NULL,
                    synced INTEGER NOT NULL DEFAULT 0
                );

                CREATE INDEX IF NOT EXISTS idx_hazards_ts ON hazards(timestamp DESC);
                CREATE INDEX IF NOT EXISTS idx_hazards_type ON hazards(hazard_type);
                CREATE INDEX IF NOT EXISTS idx_hazards_sev ON hazards(severity);

                CREATE TABLE IF NOT EXISTS trips (
                    id TEXT PRIMARY KEY,
                    started_at TEXT NOT NULL,
                    ended_at TEXT,
                    mode TEXT NOT NULL,
                    corridor TEXT NOT NULL,
                    source_name TEXT NOT NULL,
                    frames_processed INTEGER NOT NULL DEFAULT 0,
                    avg_risk REAL NOT NULL DEFAULT 0.0,
                    max_risk INTEGER NOT NULL DEFAULT 0,
                    safety_score INTEGER NOT NULL DEFAULT 100,
                    hazards_detected INTEGER NOT NULL DEFAULT 0,
                    hazards_avoided INTEGER NOT NULL DEFAULT 0,
                    critical_alerts INTEGER NOT NULL DEFAULT 0
                );
                """
            )
            conn.commit()
        finally:
            conn.close()

    seed_if_empty()


def seed_if_empty() -> None:
    """Populate realistic Chennai/IITM & Bengaluru hazards from sample_data if DB is empty."""
    seed_file = SAMPLE_DATA_DIR / "seed_hazards.json"
    if not seed_file.exists():
        return
    with _lock:
        conn = _connect()
        try:
            count = conn.execute("SELECT COUNT(*) FROM hazards").fetchone()[0]
            if count > 0:
                return
            data = json.loads(seed_file.read_text(encoding="utf-8"))
            for item in data.get("hazards", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO hazards (
                        id, hazard_type, label, severity, risk_score, distance_m, ttc_sec,
                        lat, lng, corridor, mode, source, confidence, recommended_action,
                        trip_id, timestamp, synced
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item.get("id", str(uuid.uuid4())),
                        item["hazard_type"],
                        item["label"],
                        item["severity"],
                        int(item["risk_score"]),
                        float(item["distance_m"]),
                        item.get("ttc_sec"),
                        float(item["lat"]),
                        float(item["lng"]),
                        item.get("corridor", "Adyar — Sardar Patel Rd — IIT Madras"),
                        item.get("mode", "two_wheeler"),
                        item.get("source", "crowd_seed"),
                        float(item.get("confidence", 0.88)),
                        item.get("recommended_action", ""),
                        item.get("trip_id"),
                        item.get("timestamp", datetime.now(timezone.utc).isoformat()),
                        1 if item.get("synced", False) else 0,
                    ),
                )
            for trip in data.get("trips", []):
                conn.execute(
                    """
                    INSERT OR IGNORE INTO trips (
                        id, started_at, ended_at, mode, corridor, source_name,
                        frames_processed, avg_risk, max_risk, safety_score,
                        hazards_detected, hazards_avoided, critical_alerts
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        trip["id"],
                        trip["started_at"],
                        trip.get("ended_at"),
                        trip["mode"],
                        trip["corridor"],
                        trip["source_name"],
                        int(trip.get("frames_processed", 0)),
                        float(trip.get("avg_risk", 0.0)),
                        int(trip.get("max_risk", 0)),
                        int(trip.get("safety_score", 85)),
                        int(trip.get("hazards_detected", 0)),
                        int(trip.get("hazards_avoided", 0)),
                        int(trip.get("critical_alerts", 0)),
                    ),
                )
            conn.commit()
        finally:
            conn.close()


def insert_hazard(payload: HazardLogCreate, hazard_id: Optional[str] = None) -> HazardLogRecord:
    hid = hazard_id or f"hz-{uuid.uuid4().hex[:10]}"
    ts = datetime.now(timezone.utc).isoformat()
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO hazards (
                    id, hazard_type, label, severity, risk_score, distance_m, ttc_sec,
                    lat, lng, corridor, mode, source, confidence, recommended_action,
                    trip_id, timestamp, synced
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0)
                """,
                (
                    hid,
                    payload.hazard_type,
                    payload.label,
                    payload.severity,
                    int(payload.risk_score),
                    round(float(payload.distance_m), 1),
                    round(float(payload.ttc_sec), 2) if payload.ttc_sec is not None else None,
                    round(float(payload.lat), 6),
                    round(float(payload.lng), 6),
                    payload.corridor,
                    payload.mode,
                    payload.source,
                    round(float(payload.confidence), 3),
                    payload.recommended_action,
                    payload.trip_id,
                    ts,
                ),
            )
            conn.commit()
        finally:
            conn.close()

    return HazardLogRecord(id=hid, timestamp=ts, synced=False, **payload.model_dump())


def list_hazards(
    limit: int = 200,
    severity: Optional[str] = None,
    hazard_type: Optional[str] = None,
    unsynced_only: bool = False,
) -> list[HazardLogRecord]:
    clauses = []
    params: list[Any] = []
    if severity:
        clauses.append("severity = ?")
        params.append(severity)
    if hazard_type:
        clauses.append("hazard_type = ?")
        params.append(hazard_type)
    if unsynced_only:
        clauses.append("synced = 0")

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    sql = f"SELECT * FROM hazards {where} ORDER BY timestamp DESC LIMIT ?"
    params.append(int(limit))

    with _lock:
        conn = _connect()
        try:
            rows = conn.execute(sql, params).fetchall()
        finally:
            conn.close()

    return [
        HazardLogRecord(
            id=r["id"],
            hazard_type=r["hazard_type"],
            label=r["label"],
            severity=r["severity"],
            risk_score=r["risk_score"],
            distance_m=r["distance_m"],
            ttc_sec=r["ttc_sec"],
            lat=r["lat"],
            lng=r["lng"],
            corridor=r["corridor"],
            mode=r["mode"],
            source=r["source"],
            confidence=r["confidence"],
            recommended_action=r["recommended_action"],
            trip_id=r["trip_id"],
            timestamp=r["timestamp"],
            synced=bool(r["synced"]),
        )
        for r in rows
    ]


def mark_hazards_synced(hazard_ids: Optional[list[str]] = None) -> int:
    with _lock:
        conn = _connect()
        try:
            if hazard_ids:
                placeholders = ",".join("?" for _ in hazard_ids)
                cur = conn.execute(
                    f"UPDATE hazards SET synced = 1 WHERE id IN ({placeholders})",
                    hazard_ids,
                )
            else:
                cur = conn.execute("UPDATE hazards SET synced = 1 WHERE synced = 0")
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()


def clear_live_hazards() -> int:
    """Remove only live/session hazards, keeping crowd_seed records intact."""
    with _lock:
        conn = _connect()
        try:
            cur = conn.execute("DELETE FROM hazards WHERE source != 'crowd_seed'")
            conn.commit()
            return cur.rowcount
        finally:
            conn.close()


def create_trip(mode: str, corridor: str, source_name: str) -> TripSummary:
    tid = f"trip-{uuid.uuid4().hex[:8]}"
    started = datetime.now(timezone.utc).isoformat()
    with _lock:
        conn = _connect()
        try:
            conn.execute(
                """
                INSERT INTO trips (id, started_at, mode, corridor, source_name)
                VALUES (?, ?, ?, ?, ?)
                """,
                (tid, started, mode, corridor, source_name),
            )
            conn.commit()
        finally:
            conn.close()
    return TripSummary(
        id=tid,
        started_at=started,
        mode=mode,  # type: ignore[arg-type]
        corridor=corridor,
        source_name=source_name,
    )


def update_trip_stats(
    trip_id: str,
    frames_processed: int,
    avg_risk: float,
    max_risk: int,
    hazards_detected: int,
    critical_alerts: int,
    ended: bool = False,
) -> Optional[TripSummary]:
    safety_score = max(18, min(100, int(round(100 - (avg_risk * 0.55) - (critical_alerts * 2.2)))))
    hazards_avoided = max(0, hazards_detected - (1 if critical_alerts > 4 else 0))
    ended_at = datetime.now(timezone.utc).isoformat() if ended else None
    with _lock:
        conn = _connect()
        try:
            if ended:
                conn.execute(
                    """
                    UPDATE trips SET
                        frames_processed=?, avg_risk=?, max_risk=?, safety_score=?,
                        hazards_detected=?, hazards_avoided=?, critical_alerts=?, ended_at=?
                    WHERE id=?
                    """,
                    (
                        frames_processed,
                        round(avg_risk, 1),
                        max_risk,
                        safety_score,
                        hazards_detected,
                        hazards_avoided,
                        critical_alerts,
                        ended_at,
                        trip_id,
                    ),
                )
            else:
                conn.execute(
                    """
                    UPDATE trips SET
                        frames_processed=?, avg_risk=?, max_risk=?, safety_score=?,
                        hazards_detected=?, hazards_avoided=?, critical_alerts=?
                    WHERE id=?
                    """,
                    (
                        frames_processed,
                        round(avg_risk, 1),
                        max_risk,
                        safety_score,
                        hazards_detected,
                        hazards_avoided,
                        critical_alerts,
                        trip_id,
                    ),
                )
            conn.commit()
            row = conn.execute("SELECT * FROM trips WHERE id=?", (trip_id,)).fetchone()
        finally:
            conn.close()
    if not row:
        return None
    return TripSummary(**dict(row))


def list_trips(limit: int = 12) -> list[TripSummary]:
    with _lock:
        conn = _connect()
        try:
            rows = conn.execute(
                "SELECT * FROM trips ORDER BY started_at DESC LIMIT ?", (int(limit),)
            ).fetchall()
        finally:
            conn.close()
    return [TripSummary(**dict(r)) for r in rows]


def compute_analytics(engine_status: dict) -> dict:
    hazards = list_hazards(limit=500)
    trips = list_trips(limit=12)

    by_type: dict[str, int] = {}
    sev_counts = {"critical": 0, "high": 0, "moderate": 0, "low": 0}
    corridor_scores: dict[str, dict[str, Any]] = {}
    total_risk = 0
    unsynced = 0

    for h in hazards:
        by_type[h.hazard_type] = by_type.get(h.hazard_type, 0) + 1
        sev_counts[h.severity] = sev_counts.get(h.severity, 0) + 1
        total_risk += h.risk_score
        if not h.synced:
            unsynced += 1
        c = corridor_scores.setdefault(
            h.corridor,
            {"corridor": h.corridor, "count": 0, "max_risk": 0, "sum_risk": 0, "critical": 0},
        )
        c["count"] += 1
        c["sum_risk"] += h.risk_score
        c["max_risk"] = max(c["max_risk"], h.risk_score)
        if h.severity == "critical":
            c["critical"] += 1

    avg_risk = round(total_risk / len(hazards), 1) if hazards else 0.0
    top_corridors = sorted(
        [
            {
                "corridor": v["corridor"],
                "hazards": v["count"],
                "avg_risk": round(v["sum_risk"] / v["count"], 1),
                "max_risk": v["max_risk"],
                "critical": v["critical"],
            }
            for v in corridor_scores.values()
        ],
        key=lambda x: (x["avg_risk"], x["hazards"]),
        reverse=True,
    )[:6]

    latest_trip_score = trips[0].safety_score if trips else max(45, int(100 - avg_risk * 0.45))
    avoided = sum(t.hazards_avoided for t in trips) or max(0, len(hazards) - sev_counts["critical"] // 2)

    return {
        "trip_safety_score": latest_trip_score,
        "total_hazards": len(hazards),
        "unsynced_hazards": unsynced,
        "hazards_avoided_estimate": avoided,
        "critical_count": sev_counts["critical"],
        "high_count": sev_counts["high"],
        "moderate_count": sev_counts["moderate"],
        "low_count": sev_counts["low"],
        "avg_risk_score": avg_risk,
        "by_type": by_type,
        "top_corridors": top_corridors,
        "recent_trips": [t.model_dump() for t in trips],
        "engine_status": engine_status,
    }


def load_gps_traces() -> dict[str, list[dict]]:
    """Load sample GPS corridor traces from sample_data."""
    traces: dict[str, list[dict]] = {}
    for p in sorted(SAMPLE_DATA_DIR.glob("*_gps_trace.json")):
        try:
            traces[p.stem] = json.loads(p.read_text(encoding="utf-8"))
        except Exception:
            continue
    return traces
