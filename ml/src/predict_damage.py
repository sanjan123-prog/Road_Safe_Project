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


class RoadDamageDetector:
    """Manages YOLO road damage detector inference and annotation."""

    def __init__(self, weights_path: Optional[str] = None):
        if weights_path is not None:
            self.candidate_paths = [weights_path]
        else:
            self.candidate_paths = [
                os.getenv("ROADSAFE_WEIGHTS_PATH"),
                str(PROJECT_ROOT / "ml" / "artifacts" / "weights" / "best.pt"),
                str(PROJECT_ROOT / "ml" / "artifacts" / "weights" / "rdd2022_yolo.pt"),
                str(PROJECT_ROOT / "best.pt")
            ]
        self.weights_path: Optional[str] = None
        self.model = None
        self.model_name = "YOLOv8-RDD2022"
        self._load_model()

    def _load_model(self):
        """Attempts to load model weights if available on disk."""
        for path in self.candidate_paths:
            if path and os.path.exists(path):
                self.weights_path = path
                break

        if not self.weights_path:
            return

        try:
            from ultralytics import YOLO
            self.model = YOLO(self.weights_path)
        except Exception as e:
            print(f"[RoadDamageDetector] Warning: Failed to load YOLO from {self.weights_path}: {e}")
            self.model = None

    def is_loaded(self) -> bool:
        """Returns True if a real YOLO model is initialized with valid weights."""
        return self.model is not None

    def get_status(self) -> Dict[str, Any]:
        """Returns detailed status information regarding the detector weights."""
        if self.is_loaded():
            return {
                "loaded": True,
                "weights_path": self.weights_path,
                "model_name": self.model_name,
                "classes": CLASS_NAMES,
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

        # Run inference
        results = self.model.predict(
            source=image_path,
            conf=conf_threshold,
            iou=iou_threshold,
            save=False,
            verbose=False
        )

        detections = []
        if results and len(results) > 0:
            boxes = results[0].boxes
            for box in boxes:
                xyxy = box.xyxy[0].tolist()
                conf = float(box.conf[0].item())
                cls_id = int(box.cls[0].item())
                cls_name = CLASS_NAMES.get(cls_id, f"Class {cls_id}")

                detections.append({
                    "class_id": cls_id,
                    "class_name": cls_name,
                    "confidence": conf,
                    "bbox": xyxy
                })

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
                color = CLASS_COLORS.get(cls_id, (255, 0, 0))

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
