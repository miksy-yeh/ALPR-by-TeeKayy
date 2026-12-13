"""Ghép sự kiện quét RFID với ảnh biển số và gửi sự kiện MQTT."""

import base64
import json
import logging
from collections.abc import Callable
from typing import Any

logger = logging.getLogger(__name__)


class ParkingFlow:
    def __init__(
        self,
        detector: Any,
        ocr: Any,
        entry_camera: Any,
        exit_camera: Any,
        publish: Callable[[str, str], None],
        entry_topic: str,
        exit_topic: str,
        image_encoder: Callable[[Any], str] | None = None,
    ) -> None:
        self.detector = detector
        self.ocr = ocr
        self.entry_camera = entry_camera
        self.exit_camera = exit_camera
        self.publish = publish
        self.entry_topic = entry_topic
        self.exit_topic = exit_topic
        self.image_encoder = (
            image_encoder
            if image_encoder is not None
            else self._encode_plate_image
        )

    def process_entry(self, rfid: str) -> dict[str, str]:
        normalized_rfid = self._normalize_rfid(rfid)
        plate, plate_image = self._capture_plate(self.entry_camera)

        payload = {
            "plate": plate,
            "rfid": normalized_rfid,
            "plate_image": plate_image,
        }
        self.publish(self.entry_topic, json.dumps(payload))
        logger.info(
            "Đã gửi gói MQTT lên broker: UID=%s, biển số=%s",
            normalized_rfid,
            plate,
        )
        return payload

    def process_exit(self, rfid: str) -> dict[str, str]:
        normalized_rfid = self._normalize_rfid(rfid)
        plate, plate_image = self._capture_plate(self.exit_camera)
        payload = {
            "plate": plate,
            "rfid": normalized_rfid,
            "plate_image": plate_image,
        }
        self.publish(self.exit_topic, json.dumps(payload))
        logger.info(
            "Đã gửi gói MQTT lên broker: UID=%s, biển số=%s",
            normalized_rfid,
            plate,
        )
        return payload

    def _capture_plate(self, camera: Any) -> tuple[str, str]:
        for detection in self._detect_plates(camera):
            result = self.ocr.read(detection.crop)
            if result.format_valid and result.plate:
                plate_image = self.image_encoder(detection.crop)
                logger.info(
                    "Đã chụp ảnh và nhận diện được biển số: %s",
                    result.plate,
                )
                return result.plate, plate_image
        raise LookupError("Không nhận diện được biển số hợp lệ từ ảnh vừa chụp.")

    def _detect_plates(self, camera: Any) -> list[Any]:
        frame = camera.read()
        if frame is None:
            raise RuntimeError("Camera không trả về ảnh tại thời điểm quét RFID.")

        detections = sorted(
            self.detector.detect(frame),
            key=lambda detection: detection.confidence,
            reverse=True,
        )
        if not detections:
            raise LookupError("Không phát hiện được vùng biển số trong ảnh vừa chụp.")
        return detections

    @staticmethod
    def _encode_plate_image(image: Any) -> str:
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError(
                "Thiếu OpenCV để mã hóa ảnh biển số. "
                "Cài đặt bằng: pip install opencv-python-headless"
            ) from exc

        encoded, buffer = cv2.imencode(".jpg", image)
        if not encoded:
            raise RuntimeError("Không mã hóa được ảnh biển số thành JPEG.")
        image_data = base64.b64encode(buffer.tobytes()).decode("ascii")
        return f"data:image/jpeg;base64,{image_data}"

    @staticmethod
    def _normalize_rfid(rfid: str) -> str:
        normalized = rfid.strip().upper()
        if not normalized:
            raise ValueError("UID RFID không được để trống.")
        return normalized
