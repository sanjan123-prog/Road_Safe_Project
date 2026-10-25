"""
YOLOv8 Road Damage Detector Training Script
RoadSafe: AI-Powered Road Damage Detection & Accident Risk Assessment

Trains a YOLOv8 object detector on the RDD2022 dataset for D00, D10, D20, and D40 defects.
Saves trained weights to ml/artifacts/weights/best.pt and logs real metrics.
"""

import os
import sys
import json
import shutil
from pathlib import Path
from datetime import datetime, timezone

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))


def train_detector(
    data_yaml: str,
    model_name: str = "yolov8n.pt",
    epochs: int = 50,
    batch_size: int = 16,
    imgsz: int = 640,
    device: str = "cpu",
    project_dir: str = str(PROJECT_ROOT / "ml" / "runs" / "detect"),
    output_weights_dir: str = str(PROJECT_ROOT / "ml" / "artifacts" / "weights"),
    report_path: str = str(PROJECT_ROOT / "ml" / "artifacts" / "reports" / "detector_training_report.json")
):
    try:
        from ultralytics import YOLO
    except ImportError:
        print("Ultralytics library is required. Install via: pip install ultralytics")
        sys.exit(1)

    data_path = Path(data_yaml)
    if not data_path.exists():
        print(f"\n[ERROR] Dataset configuration file not found at: {data_yaml}")
        print("Please follow these steps:")
        print("  1. Download RDD2022: https://www.kaggle.com/datasets/aliabdelmenam/rdd-2022")
        print("  2. Run: python ml/data/prepare_rdd2022.py --source <path_to_raw_rdd2022>")
        print("  3. Verify that the output YAML file exists before launching training.\n")
        return None

    print(f"\n==========================================")
    print(f"      YOLOv8 Road Damage Training         ")
    print(f"==========================================")
    print(f"Base Model:    {model_name}")
    print(f"Dataset YAML:  {data_yaml}")
    print(f"Epochs:        {epochs}")
    print(f"Batch Size:    {batch_size}")
    print(f"Image Size:    {imgsz}")
    print(f"Compute Device:{device}\n")

    # Initialize model
    model = YOLO(model_name)

    # Train model
    start_time = datetime.now(timezone.utc)
    results = model.train(
        data=str(data_path.resolve()),
        epochs=epochs,
        batch=batch_size,
        imgsz=imgsz,
        device=device,
        project=project_dir,
        name="rdd2022_train",
        exist_ok=True,
        verbose=True
    )
    end_time = datetime.now(timezone.utc)

    # Validate model
    print("\nRunning post-training validation on validation split...")
    val_results = model.val()

    # Extract metrics
    metrics = {
        "timestamp": end_time.isoformat(),
        "duration_seconds": (end_time - start_time).total_seconds(),
        "base_model": model_name,
        "epochs": epochs,
        "batch_size": batch_size,
        "imgsz": imgsz,
        "device": device,
        "metrics": {
            "mAP50": float(val_results.box.map50) if hasattr(val_results.box, "map50") else None,
            "mAP50_95": float(val_results.box.map) if hasattr(val_results.box, "map") else None,
            "precision": float(val_results.box.p[0]) if hasattr(val_results.box, "p") and len(val_results.box.p) else None,
            "recall": float(val_results.box.r[0]) if hasattr(val_results.box, "r") and len(val_results.box.r) else None,
        }
    }

    # Save weights to ml/artifacts/weights/best.pt
    run_dir = Path(project_dir) / "rdd2022_train"
    trained_best = run_dir / "weights" / "best.pt"
    dest_weights = Path(output_weights_dir) / "best.pt"
    Path(output_weights_dir).mkdir(parents=True, exist_ok=True)

    if trained_best.exists():
        shutil.copy2(trained_best, dest_weights)
        print(f"\nTrained best weights successfully saved to: {dest_weights}")
        metrics["saved_weights_path"] = str(dest_weights)
    else:
        print(f"Warning: Expected weights at {trained_best} not found.")

    # Save metrics report
    Path(report_path).parent.mkdir(parents=True, exist_ok=True)
    with open(report_path, "w") as f:
        json.dump(metrics, f, indent=2)
    print(f"Training report saved to: {report_path}\n")

    return metrics


def main():
    import argparse
    parser = argparse.ArgumentParser(description="Train YOLOv8 on RDD2022 road damage dataset.")
    parser.add_argument("--data", default=str(PROJECT_ROOT / "data" / "rdd2022_yolo" / "rdd2022.yaml"), help="Path to data YAML.")
    parser.add_argument("--model", default="yolov8n.pt", help="Base model weights (yolov8n.pt, yolov8s.pt).")
    parser.add_argument("--epochs", type=int, default=30, help="Number of training epochs.")
    parser.add_argument("--batch", type=int, default=16, help="Batch size.")
    parser.add_argument("--imgsz", type=int, default=640, help="Image resolution.")
    parser.add_argument("--device", default="cpu", help="Compute device ('cpu' or '0' for CUDA GPU).")
    args = parser.parse_args()

    train_detector(
        data_yaml=args.data,
        model_name=args.model,
        epochs=args.epochs,
        batch_size=args.batch,
        imgsz=args.imgsz,
        device=args.device
    )


if __name__ == "__main__":
    main()
