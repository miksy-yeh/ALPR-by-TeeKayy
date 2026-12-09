# Codebase Structure

## 1) Top-Level Map

| Path | Purpose | Evidence |
|---|---|---|
| `main.py` | Application composition root and process lifecycle | `SmartParking/main.py` |
| `config.py` | Load and validate environment-backed settings | `SmartParking/config.py` |
| `core/` | Parking workflow and active-ticket persistence | `SmartParking/core/parking_flow.py`, `SmartParking/core/ticket_registry.py` |
| `communication/` | MQTT adapter between ESP messages, the event queue, and backend publishes | `SmartParking/communication/mqtt_client.py` |
| `vision/` | Camera access, previews, plate detection, OCR, and image/camera CLI tools | `SmartParking/vision/` |
| `hardware/` | ESP32 RFID-to-MQTT sample firmware | `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino` |
| `models/` | Darknet model weights, network config, class names, and model notes | `SmartParking/models/` |
| `tests/` | `unittest` coverage for configuration, flow, MQTT, registry, and vision | `SmartParking/tests/` |
| `samples/` | Input images used for local recognition experiments | `SmartParking/samples/` |
| `data/` | Default location for the SQLite active-ticket database | `SmartParking/config.py`, `SmartParking/core/ticket_registry.py` |
| `logs/` | Runtime/sample log artifacts; the tracked placeholder is `.gitkeep` | `SmartParking/logs/` |
| `docs/codebase/` | Repository onboarding and architecture notes | This documentation set |
| `.agents/`, `.claude/`, `skills-lock.json` | Agent skill/configuration files; not part of the Python runtime | `SmartParking/.agents/`, `SmartParking/.claude/`, `SmartParking/skills-lock.json` |

## 2) Entry Points

- Main runtime entry: `main.py`.
- Still-image recognition CLI: `python -m vision.run_image`.
- Camera inspection utilities: `python -m vision.run_camera` and `python -m vision.list_cameras`.
- Unit tests: `python -m unittest discover -s tests -v`.
- `main.py` is selected directly; no package build or service manager is configured in the project files.

## 3) Module Boundaries

| Boundary | What belongs here | What must not be here |
|---|---|---|
| `vision/` | Acquire frames, detect/crop plate regions, run OCR, preview images | Ticket lifecycle or MQTT topic policy |
| `core/` | Entry/exit use cases and active-ticket persistence | Camera device setup or MQTT client construction |
| `communication/` | MQTT connection, device topic subscription, UID normalization/queueing, JSON publication | OCR or parking ticket rules |
| `config.py` and `main.py` | Parse settings, validate startup requirements, instantiate/connect dependencies, run and stop workers | Recognition and ticket business logic |
| `hardware/` | ESP32 RFID sample that publishes UID text to MQTT | Python service logic |
| `tests/` | Hardware-independent tests with fakes and mocks | Dependence on a live broker, camera, or recognition model for unit checks |

## 4) Naming and Organization Rules

- Python modules use lowercase `snake_case` names, such as `parking_flow.py` and `ticket_registry.py`.
- Python functions and variables use `snake_case`; classes use `PascalCase`; private implementation details use a leading underscore.
- Directories are organized by technical layer (`core`, `communication`, `vision`) rather than by feature.
- Python modules import package paths directly, for example `from core.parking_flow import ParkingFlow`.
- Environment variables use uppercase `SNAKE_CASE`.

## 5) Evidence

- `SmartParking/README.md`
- `SmartParking/main.py`
- `SmartParking/config.py`
- `SmartParking/core/`
- `SmartParking/communication/`
- `SmartParking/vision/`
- `SmartParking/tests/`
