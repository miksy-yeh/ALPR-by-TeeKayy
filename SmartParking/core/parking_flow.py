"""Ghép sự kiện quét RFID với ảnh biển số và gửi sự kiện MQTT."""

import base64
import json
from collections.abc import Callable
from typing import Any

from core.ticket_registry import TicketRegistry, TicketType


class ParkingFlow:
    def __init__(
        self,
        registry: TicketRegistry,
        detector: Any,
        ocr: Any,
        entry_camera: Any,
        exit_camera: Any,
        publish: Callable[[str, str], None],
        entry_topic: str,
        exit_topic: str,
        select_ticket_type: Callable[[], str],
        image_encoder: Callable[[Any], str] | None = None,
    ) -> None:
        self.registry = registry
        self.detector = detector
        self.ocr = ocr
        self.entry_camera = entry_camera
        self.exit_camera = exit_camera
        self.publish = publish
        self.entry_topic = entry_topic
        self.exit_topic = exit_topic
        self.select_ticket_type = select_ticket_type
        self.image_encoder = (
            image_encoder
            if image_encoder is not None
            else self._encode_plate_image
        )

    def process_entry(self, rfid: str) -> dict[str, str]:
        normalized_rfid = self._normalize_rfid(rfid)
        if self.registry.find_by_rfid(normalized_rfid) is not None:
            raise ValueError(
                f"RFID {normalized_rfid} đã có vé đang hoạt động."
            )
        plate, plate_image = self._capture_plate(self.entry_camera)
        if self.registry.find_by_plate(plate) is not None:
            raise ValueError(f"Biển số {plate} đã có vé đang hoạt động.")
        selected_type = self.select_ticket_type().strip().lower()
        if selected_type == "day":
            ticket_type: TicketType = "day"
        elif selected_type == "month":
            ticket_type = "month"
        else:
            raise ValueError("Loại vé phải là 'day' hoặc 'month'.")

        payload = {
            "plate": plate,
            "rfid": normalized_rfid,
            "plate_image": plate_image,
        }
        self.publish(self.entry_topic, json.dumps(payload))
        self.registry.register(normalized_rfid, plate, ticket_type)
        return payload

    def process_exit(self, rfid: str) -> dict[str, str]:
        normalized_rfid = self._normalize_rfid(rfid)
        ticket = self.registry.find_by_rfid(normalized_rfid)
        if ticket is None:
            raise LookupError(
                f"Không tìm thấy vé đang hoạt động cho RFID {normalized_rfid}."
            )

        if ticket.ticket_type == "day":
            payload = {
                "rfid": normalized_rfid,
                "plate_image": self._capture_plate_image(self.exit_camera),
            }
        else:
            plate, plate_image = self._capture_plate(self.exit_camera)
            payload = {
                "plate": plate,
                "rfid": normalized_rfid,
                "plate_image": plate_image,
            }
        self.publish(self.exit_topic, json.dumps(payload))
        self.registry.remove(ticket.ticket_id)
        return payload

    def _capture_plate(self, camera: Any) -> tuple[str, str]:
        for detection in self._detect_plates(camera):
            result = self.ocr.read(detection.crop)
            if result.format_valid and result.plate:
                return result.plate, self.image_encoder(detection.crop)
        raise LookupError("Không nhận diện được biển số hợp lệ từ ảnh vừa chụp.")

    def _capture_plate_image(self, camera: Any) -> str:
        detections = self._detect_plates(camera)
        return self.image_encoder(detections[0].crop)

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
