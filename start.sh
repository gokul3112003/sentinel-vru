#!/usr/bin/env bash
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT"

echo "========================================================"
echo "  SENTINEL-VRU | Vulnerable Road User Shield (IITM 2027)"
echo "========================================================"

if [ ! -x ".venv/bin/python" ]; then
  echo "[1/4] Creating Python virtual environment..."
  if command -v uv >/dev/null 2>&1; then
    uv venv .venv --python 3.11
    uv pip install --python .venv/bin/python -r backend/requirements.txt
  else
    python3 -m venv .venv
    .venv/bin/pip install -r backend/requirements.txt
  fi
fi

if [ ! -d "frontend/node_modules" ]; then
  echo "[2/4] Installing frontend dependencies..."
  (cd frontend && npm install)
fi

echo "[3/4] Starting FastAPI Edge-Vision Backend on http://localhost:8000 ..."
PYTHONPATH="$ROOT/backend" .venv/bin/python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!

cleanup() {
  echo "Stopping Sentinel-VRU services..."
  kill "$BACKEND_PID" 2>/dev/null || true
}
trap cleanup EXIT

sleep 2

echo "[4/4] Starting React HUD Frontend on http://localhost:5173 ..."
(cd frontend && npm run dev)
