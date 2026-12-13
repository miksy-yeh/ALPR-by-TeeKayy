"""Nhận UID từ hai ESP và publish sự kiện JSON cho website/backend."""

from collections.abc import Callable
import logging
from queue import Queue
from typing import Any


logger = logging.getLogger(__name__)


class MqttBridge:
    def __init__(
        self,
        host: str,
        port: int,
        username: str | None,
        password: str | None,
        tls: bool,
        entry_device_topic: str,
        exit_device_topic: str,
        events: Queue[tuple[str, str]],
        client_factory: Callable[[], Any] | None = None,
    ) -> None:
        self.host = host
        self.port = port
        self.username = username
        self.password = password
        self.tls = tls
        self.entry_device_topic = entry_device_topic
        self.exit_device_topic = exit_device_topic
        self.events = events
        self._client_factory = client_factory
        self._client: Any | None = None

    def start(self) -> None:
        if self._client_factory is None:
            try:
                import paho.mqtt.client as mqtt
            except ImportError as exc:
                raise RuntimeError(
                    "Thiếu paho-mqtt. Cài đặt bằng: pip install paho-mqtt"
                ) from exc
            if hasattr(mqtt, "CallbackAPIVersion"):
                client = mqtt.Client(
                    callback_api_version=mqtt.CallbackAPIVersion.VERSION2
                )
            else:
                client = mqtt.Client()
        else:
            client = self._client_factory()

        if self.username:
            client.username_pw_set(self.username, self.password)
        if self.tls:
            client.tls_set()
        client.on_connect = self._on_connect
        client.on_message = self._on_message
        client.connect(self.host, self.port, keepalive=60)
        client.loop_start()
        self._client = client

    def stop(self) -> None:
        if self._client is not None:
            client = self._client
            self._client = None
            try:
                client.disconnect()
            finally:
                client.loop_stop()

    def publish(self, topic: str, payload: str) -> None:
        if self._client is None:
            raise RuntimeError("MQTT chưa kết nối.")
        result = self._client.publish(topic, payload, qos=1, retain=False)
        if result.rc != 0:
            raise RuntimeError(
                f"Không publish được MQTT tới {topic!r} (mã lỗi {result.rc})."
            )
        result.wait_for_publish(timeout=10)
        if not result.is_published():
            raise TimeoutError(f"Hết thời gian chờ publish MQTT tới {topic!r}.")

    def _on_connect(
        self,
        client: Any,
        _userdata: Any,
        _flags: Any,
        reason_code: Any,
        _properties: Any = None,
    ) -> None:
        if getattr(reason_code, "value", reason_code) != 0:
            logger.error("MQTT kết nối thất bại: %s", reason_code)
            return
        logger.info("Đã kết nối MQTT broker %s:%s", self.host, self.port)
        result_code, _message_id = client.subscribe(
            [
                (self.entry_device_topic, 1),
                (self.exit_device_topic, 1),
            ]
        )
        if result_code != 0:
            logger.error("Không subscribe được MQTT topics (mã lỗi %s).", result_code)

    def _on_message(self, _client: Any, _userdata: Any, message: Any) -> None:
        role_by_topic = {
            self.entry_device_topic: "entry",
            self.exit_device_topic: "exit",
        }
        role = role_by_topic.get(message.topic)
        if role is None:
            logger.warning("Bỏ qua MQTT topic không được cấu hình: %s", message.topic)
            return
        try:
            rfid = message.payload.decode("utf-8").strip().upper()
        except UnicodeDecodeError:
            logger.error("UID trên topic %s không phải UTF-8.", message.topic)
            return
        if not rfid:
            logger.error("Nhận UID rỗng trên topic %s.", message.topic)
            return
        self.events.put((role, rfid))
        logger.info("Đã nhận UID %s từ ESP32 tại cổng %s.", rfid, role)
