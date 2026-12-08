"""Chạy thử phát hiện biển số và OCR trên một ảnh tĩnh."""

import argparse
import json
from pathlib import Path

from config import load_config
from vision.license_plate import LicensePlateDetector
from vision.ocr import PlateOCR


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Detect license plates and run OCR on a still image."
    )
    parser.add_argument("--image", required=True, help="Input image path.")
    parser.add_argument(
        "--model",
        help="Path to model weights (defaults to YOLO_MODEL_PATH in .env).",
    )
    parser.add_argument(
        "--config",
        help="Path to Darknet .cfg (defaults to YOLO_CONFIG_PATH in .env).",
    )
    parser.add_argument(
        "--confidence",
        type=float,
        default=None,
        help="YOLO confidence threshold from 0 to 1 (defaults to .env or 0.25).",
    )
    parser.add_argument(
        "--languages",
        nargs="+",
        default=["en"],
        help="EasyOCR language codes (default: en).",
    )
    args = parser.parse_args()

    settings = load_config()
    model_path = args.model or settings.yolo_model_path
    if model_path is None:
        parser.error("Pass --model or set YOLO_MODEL_PATH in .env.")
    config_path = args.config or settings.yolo_config_path
    confidence = (
        args.confidence
        if args.confidence is not None
        else settings.yolo_confidence
        if settings.yolo_confidence is not None
        else 0.25
    )
    detector = LicensePlateDetector(
        model_path,
        confidence=confidence,
        config_path=config_path,
    )
    detections = detector.detect_file(args.image)
    if not detections:
        print("[]")
        return 0

    ocr = PlateOCR(languages=args.languages)
    output = []
    for detection in detections:
        result = ocr.read(detection.crop)
        output.append(
            {
                "bbox": detection.bbox,
                "detection_confidence": detection.confidence,
                "plate": result.plate,
                "raw_ocr": result.raw_text,
                "plate_format_valid": result.format_valid,
                "ocr_confidence": result.confidence,
            }
        )
    print(json.dumps(output, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
