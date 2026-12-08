"""Chạy luồng RFID, camera nhận diện biển số và gửi sự kiện MQTT."""

import logging
from queue import Empty, Queue
from threading import Event, Thread

from communication.mqtt_client import MqttBridge
from config import load_config
from core.parking_flow import ParkingFlow
from core.ticket_registry import TicketRegistry
from vision.camera import Camera
from vision.camera_preview import show_camera_previews
from vision.license_plate import LicensePlateDetector
from vision.ocr import PlateOCR


def _select_ticket_type() -> str:
    while True:
        choice = input("Chọn loại vé [day/month]: ").strip().lower()
        if choice in {"day", "month"}:
            return choice
        print("Loại vé không hợp lệ; nhập day hoặc month.")


def _process_rfid_events(
    events: Queue[tuple[str, str]],
    flow: ParkingFlow,
    stop_event: Event,
) -> None:
    logger = logging.getLogger(__name__)
    while not stop_event.is_set():
        try:
            role, rfid = events.get(timeout=0.1)
        except Empty:
            continue
        try:
            if role == "entry":
                payload = flow.process_entry(rfid)
                logger.info("Đã gửi xe vào: %s", payload)
            elif role == "exit":
                payload = flow.process_exit(rfid)
                logger.info("Đã gửi xe ra: %s", payload)
            else:
                logger.error("Bỏ qua vai trò MQTT không hợp lệ: %s", role)
        except (LookupError, RuntimeError, TimeoutError, ValueError):
            logger.exception("Không xử lý được lượt %s cho RFID %s.", role, rfid)


def main() -> int:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )
    settings = load_config()
    if settings.camera_entry_source is None or settings.camera_exit_source is None:
        raise ValueError(
            "Cần cấu hình CAMERA_ENTRY_SOURCE và CAMERA_EXIT_SOURCE trong .env."
        )
    if settings.yolo_model_path is None:
        raise ValueError("Cần cấu hình YOLO_MODEL_PATH và YOLO_CONFIG_PATH trong .env.")
    if (
        settings.yolo_model_path.suffix.lower() == ".weights"
        and settings.yolo_config_path is None
    ):
        raise ValueError("Model Darknet cần cấu hình YOLO_CONFIG_PATH trong .env.")
    if settings.mqtt_broker_port is None or not 1 <= settings.mqtt_broker_port <= 65535:
        raise ValueError("MQTT_BROKER_PORT phải nằm trong khoảng 1 đến 65535.")
    if not settings.mqtt_entry_topic or not settings.mqtt_exit_topic:
        raise ValueError("MQTT_ENTRY_TOPIC và MQTT_EXIT_TOPIC không được để trống.")
    if not settings.mqtt_device_entry_topic or not settings.mqtt_device_exit_topic:
        raise ValueError(
            "MQTT_DEVICE_ENTRY_TOPIC và MQTT_DEVICE_EXIT_TOPIC không được để trống."
        )
    if settings.mqtt_device_entry_topic == settings.mqtt_device_exit_topic:
        raise ValueError("Topic MQTT của ESP cổng vào và cổng ra phải khác nhau.")

    entry_camera = Camera(settings.camera_entry_source)
    exit_camera = Camera(settings.camera_exit_source)
    if entry_camera.source == exit_camera.source:
        raise ValueError(
            "CAMERA_ENTRY_SOURCE và CAMERA_EXIT_SOURCE phải trỏ tới hai camera khác nhau."
        )
    bridge: MqttBridge | None = None
    event_worker: Thread | None = None
    stop_event = Event()
    try:
        entry_camera.open()
        exit_camera.open()
        detector = LicensePlateDetector(
            model_path=settings.yolo_model_path,
            config_path=settings.yolo_config_path,
            confidence=(
                settings.yolo_confidence
                if settings.yolo_confidence is not None
                else 0.25
            ),
        )
        ocr = PlateOCR()
        events: Queue[tuple[str, str]] = Queue()
        bridge = MqttBridge(
            host=settings.mqtt_broker_host,
            port=settings.mqtt_broker_port,
            username=settings.mqtt_username,
            password=settings.mqtt_password,
            tls=bool(settings.mqtt_tls),
            entry_device_topic=settings.mqtt_device_entry_topic,
            exit_device_topic=settings.mqtt_device_exit_topic,
            events=events,
        )
        flow = ParkingFlow(
            registry=TicketRegistry(settings.ticket_database_path),
            detector=detector,
            ocr=ocr,
            entry_camera=entry_camera,
            exit_camera=exit_camera,
            publish=bridge.publish,
            entry_topic=settings.mqtt_entry_topic,
            exit_topic=settings.mqtt_exit_topic,
            select_ticket_type=_select_ticket_type,
        )
        bridge.start()
        event_worker = Thread(
            target=_process_rfid_events,
            args=(events, flow, stop_event),
            name="rfid-event-consumer",
        )
        event_worker.start()
        logging.getLogger(__name__).info(
            "Đang chờ RFID trên %s và %s. Đóng cửa sổ camera hoặc nhấn Ctrl+C để dừng.",
            settings.mqtt_device_entry_topic,
            settings.mqtt_device_exit_topic,
        )
        show_camera_previews((entry_camera, exit_camera))
    except KeyboardInterrupt:
        logging.getLogger(__name__).info("Đang dừng SmartParking.")
    finally:
        stop_event.set()
        if event_worker is not None:
            event_worker.join()
        if bridge is not None:
            bridge.stop()
        entry_camera.release()
        exit_camera.release()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
