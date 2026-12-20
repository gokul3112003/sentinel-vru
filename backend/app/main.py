"""Sentinel-VRU FastAPI Application Entrypoint."""
from __future__ import annotations

import logging
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from app.api.routes import router as api_router
from app.config import CORS_ORIGINS, SAMPLE_VIDEOS_DIR
from app.core.database import init_db
from app.services.sample_generator import ensure_sample_assets

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("sentinel.main")


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Initializing Sentinel-VRU sample assets and offline SQLite store...")
    ensure_sample_assets()
    init_db()
    logger.info("Sentinel-VRU ready.")
    yield


app = FastAPI(
    title="Sentinel-VRU API",
    description="Offline-first Edge-AI Safety Co-Pilot & Crowd Hazard Intelligence for Two-Wheeler Riders & Pedestrians (IIT Madras 2027).",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(api_router)
app.mount("/media/samples", StaticFiles(directory=str(SAMPLE_VIDEOS_DIR)), name="samples")


@app.get("/")
def root():
    return {
        "name": "Sentinel-VRU (Vulnerable Road User Shield)",
        "docs": "/docs",
        "health": "/api/health",
    }
