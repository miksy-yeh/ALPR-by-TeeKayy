# Architecture

## 1) Architectural Style

- Primary style: layered, event-driven application.
- `main.py` composes configuration, cameras, recognition, SQLite, MQTT, a queue, and a worker thread. MQTT callbacks enqueue events; the worker invokes the core workflow.
- Core constraints: device input is plain UTF-8 RFID text; backend events are JSON; ticket state is local SQLite; hardware/model/MQTT dependencies can be substituted in tests.

## 2) System Flow

```text
ESP32 RFID
  -> MQTT device topic (plain UID)
  -> MqttBridge callback normalizes UID and enqueues (role, UID)
  -> main.py worker dispatches to ParkingFlow
  -> camera frame -> YOLO plate crop -> OCR (entry/month exit)
  -> publish JSON to backend topic -> SQLite active-ticket update
```

1. `main.py` reads settings, validates camera/model/MQTT requirements, opens two distinct cameras, and constructs the detector, OCR reader, registry, and MQTT bridge.
2. `MqttBridge` subscribes to the entry/exit device topics. Its callback decodes UTF-8, uppercases the UID, determines the gate role, and places the event on a `Queue`.
3. A single `rfid-event-consumer` worker dispatches each event to `ParkingFlow.process_entry()` or `process_exit()`.
4. On entry, the flow rejects an already-active RFID, captures and detects a plate, accepts only OCR results matching the configured format, rejects an already-active plate, asks the local operator for `day` or `month`, then publishes JSON. This is the current code behavior; the user clarified that ticket classification belongs to the website/backend.
5. After successful entry publish, `TicketRegistry` records the active ticket with the locally selected type. On exit, the flow looks up the ticket by RFID, captures a crop for a day ticket or runs OCR for a month ticket, publishes, then removes the active ticket. A backend-owned classification flow would need to deliver the classification to the Python app if the local registry is still expected to use it.
6. Tkinter previews update both cameras while the worker handles RFID. Shutdown signals and joins the worker, stops MQTT, and releases both cameras.

## 3) Layer/Module Responsibilities

| Layer or module | Owns | Must not own | Evidence |
|---|---|---|---|
| `main.py` | Startup validation, dependency construction, queue worker, graceful cleanup | OCR/SQL implementation details | `SmartParking/main.py` |
| `config.py` | Immutable `Settings` and `.env`/environment parsing | Runtime connections or business rules | `SmartParking/config.py` |
| `communication/mqtt_client.py` | MQTT connect/subscribe/publish and device UID adaptation | Ticket decisions and plate recognition | `SmartParking/communication/mqtt_client.py` |
| `core/parking_flow.py` | Entry/exit use cases, duplicate checks, publish-versus-registry ordering | Transport client lifecycle or device discovery | `SmartParking/core/parking_flow.py` |
| `core/ticket_registry.py` | SQLite schema and active-ticket CRUD | Camera/recognition behavior | `SmartParking/core/ticket_registry.py` |
| `vision/` | Camera capture/preview, YOLO detection/crops, OCR normalization | Ticket policy or persistence | `SmartParking/vision/camera.py`, `SmartParking/vision/license_plate.py`, `SmartParking/vision/ocr.py` |

## 4) Reused Patterns

| Pattern | Where found | Why it exists |
|---|---|---|
| Composition root / explicit dependency construction | `main.py` | Keeps startup, validation, wiring, and cleanup in one place |
| Adapter boundary | `MqttBridge`, `Camera`, `LicensePlateDetector`, `PlateOCR` | Wrap external libraries behind application-facing methods |
| Queue-based event handoff | `MqttBridge` to `_process_rfid_events` | Keep MQTT callbacks separate from blocking recognition/ticket work |
| Dependency injection for tests | Constructors accept client/model/reader/capture factories or publisher/encoder callables | Allows unit tests to use fakes without hardware or live services |
| Repository-like persistence wrapper | `TicketRegistry` | Centralizes SQLite active-ticket queries and constraints |

## 5) Known Architectural Risks

- The project specification describes web-authorized barrier control, emergency handling, occupancy sensors, and RFID-based ticket classification. The current Python flow publishes results but does not subscribe to web control commands; the bundled firmware only publishes RFID UIDs. Confirm whether the specification or this smaller flow is the current implementation target.
- The trial specification assigns ticket classification to the Python app, while the user clarified that the website/backend owns it. The current app prompts a local operator and persists that selection; it has no backend decision subscription or response handoff.
- On month-ticket exit, the newly recognized plate is published but is not compared with `ticket.plate`. Day-ticket exit does not run OCR. The trial specification describes plate matching for both ticket types, so anti-fraud behavior is not equivalent to that stated intent.
- A single worker processes all RFID events synchronously. Recognition, publishing, and the interactive ticket-type prompt can delay later queued scans.
- The database holds only active tickets; `remove()` deletes a ticket after successful publish, so this table is not an entry/exit history.

## 6) Evidence

- `SmartParking/main.py`
- `SmartParking/communication/mqtt_client.py`
- `SmartParking/core/parking_flow.py`
- `SmartParking/core/ticket_registry.py`
- `SmartParking/vision/`
- `SmartParking/Dac ta he thong bai do xe IoT.md`
- `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino`
