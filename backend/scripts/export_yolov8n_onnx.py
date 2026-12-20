"""Helper script to download/export Ultralytics YOLOv8n to ONNX (<3GB VRAM edge target).

Usage:
    pip install ultralytics
    python backend/scripts/export_yolov8n_onnx.py
"""
from __future__ import annotations

from pathlib import Path


def main() -> None:
    try:
        from ultralytics import YOLO
    except ImportError as exc:
        raise SystemExit(
            "Install ultralytics first: pip install ultralytics onnx"
        ) from exc

    models_dir = Path(__file__).resolve().parent.parent / "models"
    models_dir.mkdir(parents=True, exist_ok=True)
    pt_path = models_dir / "yolov8n.pt"
    model = YOLO(str(pt_path))
    exported = model.export(format="onnx", imgsz=640, simplify=True, opset=12)
    print(f"Exported YOLOv8n ONNX model to: {exported}")


if __name__ == "__main__":
    main()
