"""
YOLO Road Damage Predictor Module
RoadSafe: AI-Powered Road Damage Detection & Accident Risk Assessment

Integrates Ultralytics YOLO inference for RDD2022 road defect detection.
Draws actual bounding boxes, returns confidence scores, and avoids mock/fake predictions.
"""

import os
import sys
from typing import Dict, List, Any, Optional, Tuple
from pathlib import Path

# Add project root to sys.path
PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.src.extract_features import extract_damage_features

# Color palette for classes (BGR for OpenCV, RGB for PIL)
CLASS_COLORS = {
    0: (59, 130, 246),   # D00 Longitudinal Crack - Blue
    1: (168, 85, 247),  # D10 Transverse Crack - Purple
    2: (234, 88, 12),   # D20 Alligator Crack - Orange
    3: (220, 38, 38)    # D40 Pothole - Red
}

CLASS_NAMES = {
    0: "D00 - Longitudinal Crack",
    1: "D10 - Transverse Crack",
    2: "D20 - Alligator Crack",
    3: "D40 - Pothole"
}


def box_iou(b1: List[float], b2: List[float]) -> float:
    """Calculates Intersection-over-Union for two [x1, y1, x2, y2] bounding boxes."""
    x1 = max(b1[0], b2[0])
    y1 = max(b1[1], b2[1])
    x2 = min(b1[2], b2[2])
    y2 = min(b1[3], b2[3])
    inter_w = max(0.0, x2 - x1)
    inter_h = max(0.0, y2 - y1)
    inter = inter_w * inter_h
    area1 = max(0.0, b1[2] - b1[0]) * max(0.0, b1[3] - b1[1])
    area2 = max(0.0, b2[2] - b2[0]) * max(0.0, b2[3] - b2[1])
    union = area1 + area2 - inter
    return inter / union if union > 0 else 0.0


def apply_nms(detections: List[Dict[str, Any]], iou_thresh: float = 0.40) -> List[Dict[str, Any]]:
    """Deduplicates overlapping bounding boxes across ensemble models."""
    if not detections:
        return []
    sorted_dets = sorted(detections, key=lambda d: d.get("confidence", 0.0), reverse=True)
    keep = []
    while sorted_dets:
        best = sorted_dets.pop(0)
        keep.append(best)
        sorted_dets = [
            d for d in sorted_dets
            if box_iou(best["bbox"], d["bbox"]) < iou_thresh
        ]
    return keep


class RoadDamageDetector:
    """Manages YOLO road damage detector inference and annotation."""

    def __init__(self, weights_path: Optional[str] = None):
        self.weights_path: Optional[str] = None
        self.model = None
        self.pothole_model = None
        self.rdd_model = None
        self.model_name = "YOLOv8-RDD2022-Ensemble"

        if weights_path is not None:
            self.candidate_paths = [weights_path]
            self._load_explicit(weights_path)
        else:
            self.candidate_paths = [
                os.getenv("ROADSAFE_WEIGHTS_PATH"),
                str(PROJECT_ROOT / "ml" / "artifacts" / "weights" / "best.pt"),
                str(PROJECT_ROOT / "ml" / "artifacts" / "weights" / "rdd2022_yolo.pt"),
                str(PROJECT_ROOT / "best.pt")
            ]
            self._load_default()

    def _load_explicit(self, weights_path: str):
        if not os.path.exists(weights_path):
            return
        try:
            from ultralytics import YOLO
            self.model = YOLO(weights_path)
            self.weights_path = weights_path
            self.model_name = "YOLOv8-Custom"
        except Exception as e:
            print(f"[RoadDamageDetector] Warning: Failed to load YOLO from {weights_path}: {e}")
            self.model = None

    def _load_default(self):
        """Attempts to load specialized pothole & RDD2022 defect detectors, or fallback to best.pt."""
        from ultralytics import YOLO

        pothole_path = PROJECT_ROOT / "ml" / "artifacts" / "weights" / "pothole_detector.pt"
        rdd_path = PROJECT_ROOT / "ml" / "artifacts" / "weights" / "rdd2022_detector.pt"

        # Load specialized pothole detector if available
        if pothole_path.exists():
            try:
                self.pothole_model = YOLO(str(pothole_path))
                self.weights_path = str(pothole_path)
            except Exception as e:
                print(f"[RoadDamageDetector] Warning loading pothole detector: {e}")

        # Load specialized RDD2022 crack detector if available
        if rdd_path.exists():
            try:
                self.rdd_model = YOLO(str(rdd_path))
                if not self.weights_path:
                    self.weights_path = str(rdd_path)
            except Exception as e:
                print(f"[RoadDamageDetector] Warning loading RDD detector: {e}")

        # Fallback to candidate paths if neither specialized model is loaded
        if not self.pothole_model and not self.rdd_model:
            for path in self.candidate_paths:
                if path and os.path.exists(path):
                    try:
                        self.model = YOLO(path)
                        self.weights_path = path
                        break
                    except Exception as e:
                        print(f"[RoadDamageDetector] Warning loading {path}: {e}")

    def is_loaded(self) -> bool:
        """Returns True if at least one real YOLO model is initialized with valid weights."""
        return (self.model is not None) or (self.pothole_model is not None) or (self.rdd_model is not None)

    def get_status(self) -> Dict[str, Any]:
        """Returns detailed status information regarding the detector weights."""
        if self.is_loaded():
            return {
                "loaded": True,
                "weights_path": self.weights_path,
                "model_name": self.model_name,
                "classes": CLASS_NAMES,
                "has_pothole_model": self.pothole_model is not None,
                "has_rdd_model": self.rdd_model is not None,
                "message": "Model weights loaded and operational for damage detection."
            }
        else:
            expected = str(PROJECT_ROOT / "ml" / "artifacts" / "weights" / "best.pt")
            return {
                "loaded": False,
                "weights_path": None,
                "expected_path": expected,
                "model_name": self.model_name,
                "classes": CLASS_NAMES,
                "message": (
                    f"No trained YOLO model weights found at '{expected}'. "
                    "To train a detector on the RDD2022 dataset, run: "
                    "`python ml/src/train_detector.py` or place pre-trained weights in "
                    "`ml/artifacts/weights/best.pt`."
                )
            }

    def _map_rdd_class(self, cls_idx: int, model_names: dict) -> Tuple[int, str]:
        raw = str(model_names.get(cls_idx, "")).lower()
        if "longitudinal" in raw or "d00" in raw:
            return 0, CLASS_NAMES[0]
        elif "transverse" in raw or "d10" in raw:
            return 1, CLASS_NAMES[1]
        elif "alligator" in raw or "d20" in raw:
            return 2, CLASS_NAMES[2]
        elif "pothole" in raw or "d40" in raw:
            return 3, CLASS_NAMES[3]
        return cls_idx, CLASS_NAMES.get(cls_idx, f"Class {cls_idx}")

    def predict(
        self,
        image_path: str,
        conf_threshold: float = 0.25,
        iou_threshold: float = 0.45,
        save_annotated: bool = True,
        output_path: Optional[str] = None
    ) -> Dict[str, Any]:
        """
        Executes YOLO damage detection on an image.
        Raises RuntimeError if model weights are not loaded.
        """
        if not self.is_loaded():
            status = self.get_status()
            raise RuntimeError(status["message"])

        from PIL import Image, ImageDraw, ImageFont

        if not os.path.exists(image_path):
            raise FileNotFoundError(f"Image not found at: {image_path}")

        img = Image.open(image_path).convert("RGB")
        img_width, img_height = img.size

        raw_detections = []

        # 1. Specialized Pothole Model Inference (D40)
        if self.pothole_model:
            try:
                p_results = self.pothole_model.predict(
                    source=image_path,
                    conf=conf_threshold,
                    iou=iou_threshold,
                    save=False,
                    verbose=False
                )
                if p_results and len(p_results) > 0:
                    for box in p_results[0].boxes:
                        raw_detections.append({
                            "class_id": 3,
                            "class_name": CLASS_NAMES[3],
                            "confidence": float(box.conf[0].item()),
                            "bbox": box.xyxy[0].tolist()
                        })
            except Exception as e:
                print(f"[RoadDamageDetector] Pothole inference error: {e}")

        # 2. Specialized RDD2022 Model Inference (D00, D10, D20, D40)
        if self.rdd_model:
            try:
                r_results = self.rdd_model.predict(
                    source=image_path,
                    conf=conf_threshold,
                    iou=iou_threshold,
                    save=False,
                    verbose=False
                )
                if r_results and len(r_results) > 0:
                    for box in r_results[0].boxes:
                        raw_cls = int(box.cls[0].item())
                        cid, cname = self._map_rdd_class(raw_cls, self.rdd_model.names)
                        raw_detections.append({
                            "class_id": cid,
                            "class_name": cname,
                            "confidence": float(box.conf[0].item()),
                            "bbox": box.xyxy[0].tolist()
                        })
            except Exception as e:
                print(f"[RoadDamageDetector] RDD inference error: {e}")

        # 3. Single / Explicit Fallback Model Inference
        if not self.pothole_model and not self.rdd_model and self.model:
            try:
                results = self.model.predict(
                    source=image_path,
                    conf=conf_threshold,
                    iou=iou_threshold,
                    save=False,
                    verbose=False
                )
                if results and len(results) > 0:
                    for box in results[0].boxes:
                        cls_id = int(box.cls[0].item())
                        cls_name = CLASS_NAMES.get(cls_id, f"Class {cls_id}")
                        raw_detections.append({
                            "class_id": cls_id,
                            "class_name": cls_name,
                            "confidence": float(box.conf[0].item()),
                            "bbox": box.xyxy[0].tolist()
                        })
            except Exception as e:
                print(f"[RoadDamageDetector] Model inference error: {e}")

        # Apply Non-Maximum Suppression to deduplicate
        detections = apply_nms(raw_detections, iou_thresh=iou_threshold)

        # Feature extraction
        features = extract_damage_features(detections, img_width, img_height)

        # Annotate image
        annotated_path = None
        if save_annotated:
            draw = ImageDraw.Draw(img)
            try:
                font = ImageFont.load_default()
            except Exception:
                font = None

            for det in detections:
                cls_id = det["class_id"]
                cls_name = det["class_name"]
                conf = det["confidence"]
                x1, y1, x2, y2 = det["bbox"]
                color = CLASS_COLORS.get(cls_id, (220, 38, 38))

                # Draw box
                draw.rectangle([x1, y1, x2, y2], outline=color, width=3)

                # Draw label tag
                tag = f"{cls_name.split(' - ')[0]}: {conf:.2f}"
                text_bbox = draw.textbbox((x1, max(0, y1 - 16)), tag, font=font) if font else [x1, max(0, y1 - 16), x1 + 60, y1]
                draw.rectangle(text_bbox, fill=color)
                draw.text((x1 + 2, max(0, y1 - 16)), tag, fill=(255, 255, 255), font=font)

            if not output_path:
                out_dir = PROJECT_ROOT / "uploads" / "annotated"
                out_dir.mkdir(parents=True, exist_ok=True)
                stem = Path(image_path).stem
                annotated_path = str(out_dir / f"{stem}_annotated.jpg")
            else:
                annotated_path = output_path

            img.save(annotated_path, "JPEG", quality=90)

        return {
            "model_version": self.model_name,
            "weights_used": self.weights_path,
            "conf_threshold": conf_threshold,
            "total_detections": len(detections),
            "detections": detections,
            "features": features,
            "annotated_image_path": annotated_path
        }


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description="Run YOLO road damage detector.")
    parser.add_argument("--image", required=True, help="Path to input road image.")
    parser.add_argument("--weights", default=None, help="Path to YOLO best.pt weights.")
    parser.add_argument("--conf", type=float, default=0.25, help="Confidence threshold.")
    args = parser.parse_args()

    detector = RoadDamageDetector(args.weights)
    print("Detector status:", detector.get_status())
    if detector.is_loaded():
        res = detector.predict(args.image, conf_threshold=args.conf)
        print("Detections found:", res["total_detections"])
        print("Annotated image saved to:", res["annotated_image_path"])
    else:
        print("Cannot run prediction:", detector.get_status()["message"])
