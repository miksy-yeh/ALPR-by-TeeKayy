# External Integrations

## 1) Integration Inventory

| System | Type | Purpose | Auth model | Criticality | Evidence |
|---|---|---|---|---|---|
| MQTT broker | Message transport | Receive ESP RFID UIDs and publish JSON parking events | Optional username/password and TLS settings; example defaults to no credentials and TLS off | High | `SmartParking/communication/mqtt_client.py`, `SmartParking/.env.example` |
| ESP32 + RC522 | Hardware/MQTT publisher | Read card UID and publish text to the gate-specific topic | Wi-Fi credentials and optional MQTT credentials in firmware sketch | High | `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino` |
| SQLite | Embedded database | Track currently active RFID, plate, and ticket type | Local file access; no network authentication | High | `SmartParking/core/ticket_registry.py` |
| Cameras/video sources | Hardware/media input | Supply frames for preview and plate detection | Configured as device index, file path, or URL; access controls are external | High | `SmartParking/vision/camera.py`, `SmartParking/config.py` |
| YOLOv3-tiny Darknet/OpenCV DNN | Local inference | Detect and crop plate regions | Local model/config files | High | `SmartParking/vision/license_plate.py`, `SmartParking/models/README.md` |
| EasyOCR | Local OCR library | Read and normalize text in plate crops | No remote service integration shown | High | `SmartParking/vision/ocr.py`, `SmartParking/requirements.txt` |
| Backend/website | MQTT consumer in current code; intended decision publisher in the trial specification | Current app publishes `parking/entry` and `parking/exit` JSON events. The trial specification also expects backend allow/deny decisions and ticket classification | Backend-side authentication/authorization is not defined in this project | High | `SmartParking/README.md`, `SmartParking/.env.example`, `SmartParking/Dac ta he thong bai do xe IoT.md` |

## 2) Data Stores

| Store | Role | Access layer | Key risk | Evidence |
|---|---|---|---|---|
| SQLite at `data/tickets.sqlite3` by default | Active tickets only | `TicketRegistry` | Exit removes rows after publish; this is not a historical ledger | `SmartParking/config.py`, `SmartParking/core/ticket_registry.py` |
| Model/sample files | Local inference assets and test inputs | `LicensePlateDetector`, `vision.run_image` | Recognition quality requires real model/image validation; format validity is not truth verification | `SmartParking/vision/license_plate.py`, `SmartParking/vision/ocr.py`, `SmartParking/README.md` |

## 3) Secrets and Credentials Handling

- Runtime configuration is loaded from environment variables and `.env`.
- `.env` is listed in `.gitignore`; `.env.example` uses empty credential placeholders and documented local defaults.
- Firmware includes `CHANGE_ME` Wi-Fi placeholders; replace them only in local deployment configuration and do not commit real credentials.
- Credential rotation/lifecycle procedures: [TODO] Not specified in the repository.

## 4) Reliability and Failure Behavior

- MQTT publish uses QoS 1, waits up to 10 seconds, and raises on failure/timeout. The ticket is inserted on entry or removed on exit only after `publish()` returns successfully.
- MQTT connection and subscription failures are logged; no application-level retry/backoff policy is defined in `MqttBridge`.
- The current bridge subscribes only to device RFID topics. It does not receive backend allow/deny results or ticket classifications, despite the trial specification describing backend-to-ESP control topics.
- Camera open/read failures, missing plate detections, and invalid OCR results are surfaced as exceptions rather than success-shaped fallbacks.
- Circuit breaker/failover behavior: [TODO] None is shown in the inspected integration code.

## 5) Observability for Integrations

- Logging is used for MQTT connection, subscription, publish processing, and worker errors.
- Metrics and distributed tracing: [TODO] No implementation/configuration was found.
- Payloads include a Base64 JPEG data URI for the detected plate crop, so event size depends on image crop size.

## 6) Evidence

- `SmartParking/communication/mqtt_client.py`
- `SmartParking/core/parking_flow.py`
- `SmartParking/core/ticket_registry.py`
- `SmartParking/config.py`
- `SmartParking/.env.example`
- `SmartParking/.gitignore`
- `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino`
