# Architecture

## 1) Architectural Style

- Primary style: layered, event-driven application.
- `main.py` composes configuration, cameras, recognition, MQTT, a queue, and a worker thread. MQTT callbacks enqueue events; the worker invokes the core workflow.
- Core constraints: device input is plain UTF-8 RFID text; backend events are JSON containing UID, recognized plate, and cropped image; hardware/model/MQTT dependencies can be substituted in tests.

## 2) System Flow

```text
ESP32 RFID
  -> MQTT device topic (plain UID)
  -> MqttBridge callback normalizes UID and enqueues (role, UID)
  -> main.py worker dispatches to ParkingFlow
  -> camera frame -> YOLO plate crop -> OCR
  -> publish JSON (UID + plate + image) to backend topic
```

1. `main.py` reads settings, validates camera/model/MQTT requirements, opens two distinct cameras, and constructs the detector, OCR reader, and MQTT bridge.
2. `MqttBridge` subscribes to the entry/exit device topics. Its callback decodes UTF-8, uppercases the UID, determines the gate role, and places the event on a `Queue`.
3. A single `rfid-event-consumer` worker dispatches each event to `ParkingFlow.process_entry()` or `process_exit()`.
4. On either gate, the flow captures and detects a plate, accepts only OCR results matching the configured format, then publishes JSON with the normalized UID, recognized plate, and cropped plate image to the corresponding backend topic.
5. Ticket classification, duplicate checks, and ticket persistence belong to the website/backend; the Python app does not maintain local ticket state.
6. Tkinter previews update both cameras while the worker handles RFID. Shutdown signals and joins the worker, stops MQTT, and releases both cameras.

## 3) Layer/Module Responsibilities

| Layer or module | Owns | Must not own | Evidence |
|---|---|---|---|
| `main.py` | Startup validation, dependency construction, queue worker, graceful cleanup | OCR/SQL implementation details | `SmartParking/main.py` |
| `config.py` | Immutable `Settings` and `.env`/environment parsing | Runtime connections or business rules | `SmartParking/config.py` |
| `communication/mqtt_client.py` | MQTT connect/subscribe/publish and device UID adaptation | Ticket decisions and plate recognition | `SmartParking/communication/mqtt_client.py` |
| `core/parking_flow.py` | Capture/recognize plate and publish UID/plate events for entry and exit | Ticket classification, ticket persistence, transport client lifecycle | `SmartParking/core/parking_flow.py` |
| `vision/` | Camera capture/preview, YOLO detection/crops, OCR normalization | Ticket policy or persistence | `SmartParking/vision/camera.py`, `SmartParking/vision/license_plate.py`, `SmartParking/vision/ocr.py` |

## 4) Reused Patterns

| Pattern | Where found | Why it exists |
|---|---|---|
| Composition root / explicit dependency construction | `main.py` | Keeps startup, validation, wiring, and cleanup in one place |
| Adapter boundary | `MqttBridge`, `Camera`, `LicensePlateDetector`, `PlateOCR` | Wrap external libraries behind application-facing methods |
| Queue-based event handoff | `MqttBridge` to `_process_rfid_events` | Keep MQTT callbacks separate from blocking recognition/ticket work |
| Dependency injection for tests | Constructors accept client/model/reader/capture factories or publisher/encoder callables | Allows unit tests to use fakes without hardware or live services |

## 5) Known Architectural Risks

- The project specification describes web-authorized barrier control, emergency handling, and occupancy sensors. The current Python flow publishes results but does not subscribe to web control commands; the bundled firmware only publishes RFID UIDs.
- The Python app does not receive backend results or publish allow/deny decisions to ESP32; this remains a separate integration task.
- A single worker processes all RFID events synchronously. Recognition and publishing can delay later queued scans.

## 6) Evidence

- `SmartParking/main.py`
- `SmartParking/communication/mqtt_client.py`
- `SmartParking/core/parking_flow.py`
- `SmartParking/vision/`
- `SmartParking/Dac ta he thong bai do xe IoT.md`
- `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino`
