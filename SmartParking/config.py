"""Cấu hình dùng chung cho SmartParking."""

from dataclasses import dataclass
import os
from pathlib import Path

from dotenv import load_dotenv


def _optional_int(name: str) -> int | None:
    value = os.getenv(name, "").strip()
    return int(value) if value else None


def _optional_float(name: str) -> float | None:
    value = os.getenv(name, "").strip()
    return float(value) if value else None


def _optional_bool(name: str) -> bool | None:
    value = os.getenv(name, "").strip().lower()
    if not value:
        return None
    if value in {"true", "1", "yes"}:
        return True
    if value in {"false", "0", "no"}:
        return False
    raise ValueError(f"{name} phải là true/false, yes/no hoặc 1/0.")


def _optional_path(name: str) -> Path | None:
    value = os.getenv(name, "").strip()
    return Path(value).expanduser() if value else None


@dataclass(frozen=True)
class Settings:
    camera_source: str | None
    camera_entry_source: str | None
    camera_exit_source: str | None
    yolo_model_path: Path | None
    yolo_config_path: Path | None
    yolo_confidence: float | None
    rfid_serial_port: str | None
    rfid_baudrate: int | None
    gate_id: str | None
    mqtt_broker_host: str
    mqtt_broker_port: int
    mqtt_username: str | None
    mqtt_password: str | None
    mqtt_tls: bool
    mqtt_entry_topic: str
    mqtt_exit_topic: str
    mqtt_device_entry_topic: str
    mqtt_device_exit_topic: str
    ticket_database_path: Path


def load_config() -> Settings:
    """Đọc cấu hình từ biến môi trường và tệp .env nếu có."""
    load_dotenv()

    legacy_camera_source = os.getenv("CAMERA_SOURCE", "").strip() or None
    camera_entry_source = (
        os.getenv("CAMERA_ENTRY_SOURCE", "").strip() or legacy_camera_source
    )
    camera_exit_source = os.getenv("CAMERA_EXIT_SOURCE", "").strip() or None

    confidence = _optional_float("YOLO_CONFIDENCE")
    if confidence is not None and not 0 <= confidence <= 1:
        raise ValueError("YOLO_CONFIDENCE phải nằm trong khoảng từ 0 đến 1.")
    mqtt_tls = _optional_bool("MQTT_TLS")

    return Settings(
        camera_source=legacy_camera_source,
        camera_entry_source=camera_entry_source,
        camera_exit_source=camera_exit_source,
        yolo_model_path=_optional_path("YOLO_MODEL_PATH"),
        yolo_config_path=_optional_path("YOLO_CONFIG_PATH"),
        yolo_confidence=confidence,
        rfid_serial_port=os.getenv("RFID_SERIAL_PORT", "").strip() or None,
        rfid_baudrate=_optional_int("RFID_BAUDRATE"),
        gate_id=os.getenv("PARKING_GATE_ID", "").strip() or None,
        mqtt_broker_host=(
            os.getenv("MQTT_BROKER_HOST", "").strip() or "192.168.1.13"
        ),
        mqtt_broker_port=_optional_int("MQTT_BROKER_PORT") or 1883,
        mqtt_username=os.getenv("MQTT_USERNAME", "").strip() or None,
        mqtt_password=os.getenv("MQTT_PASSWORD", "") or None,
        mqtt_tls=mqtt_tls if mqtt_tls is not None else False,
        mqtt_entry_topic=(
            os.getenv("MQTT_ENTRY_TOPIC", "").strip() or "parking/entry"
        ),
        mqtt_exit_topic=(
            os.getenv("MQTT_EXIT_TOPIC", "").strip() or "parking/exit"
        ),
        mqtt_device_entry_topic=os.getenv(
            "MQTT_DEVICE_ENTRY_TOPIC",
            "",
        ).strip()
        or "parking/entry/rfid",
        mqtt_device_exit_topic=os.getenv(
            "MQTT_DEVICE_EXIT_TOPIC",
            "",
        ).strip()
        or "parking/exit/rfid",
        ticket_database_path=(
            _optional_path("TICKET_DATABASE_PATH")
            or Path("data/tickets.sqlite3")
        ),
    )
