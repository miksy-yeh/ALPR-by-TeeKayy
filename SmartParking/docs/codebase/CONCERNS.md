# Codebase Concerns

## 1) Top Risks (Prioritized)

| Severity | Concern | Evidence | Impact | Suggested action |
|---|---|---|---|---|
| High | Stated end-to-end system includes website authorization, barrier control, emergency sensors, and slot monitoring, but the Python app publishes RFID/plate events and the bundled sketch publishes RFID only | `SmartParking/Dac ta he thong bai do xe IoT.md`, `SmartParking/main.py`, `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino` | The documented system behavior is broader than the executable implementation | Confirm which specification items are current scope before extending features |
| Medium | MQTT defaults in `.env.example` use plain TCP, TLS disabled, and blank credentials | `SmartParking/.env.example`, `SmartParking/communication/mqtt_client.py` | Safety depends on broker isolation and deployment configuration | Require TLS/authentication when broker is not on a trusted isolated network |
| Medium | One synchronous worker handles all queued gate events | `SmartParking/main.py`, `SmartParking/core/parking_flow.py` | Slow OCR or publish can delay subsequent events | Confirm expected event rate and whether asynchronous processing is needed |

## 2) Technical Debt

| Debt item | Why it exists | Where | Risk if ignored | Suggested fix |
|---|---|---|---|---|
| Several configuration fields remain unused by the active flow | Serial RFID and gate ID settings are present in configuration, while the active event path is MQTT | `SmartParking/config.py`, `SmartParking/.env.example`, `SmartParking/main.py` | Configuration can imply capabilities that are not active | Remove/deprecate only after confirming compatibility requirements |
| Dependency versions are mostly unpinned | `requirements.txt` bounds OpenCV only | `SmartParking/requirements.txt` | Reproducing a tested environment may become less predictable | Decide on a lockfile/version policy |

## 3) Security Concerns

| Risk | OWASP category | Evidence | Current mitigation | Gap |
|---|---|---|---|---|
| MQTT example configuration is unauthenticated and non-TLS by default | N/A | `SmartParking/.env.example`, `SmartParking/communication/mqtt_client.py` | Optional credentials and TLS are supported; `.env` is ignored by Git | Deployment must enforce broker access controls and TLS where required |
| Firmware sketch contains explicit placeholder credentials | N/A | `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino` | Placeholders are marked `CHANGE_ME`; README warns not to publish real credentials | Verify deployers replace placeholders without committing actual secrets |

## 4) Performance and Scaling Concerns

| Concern | Evidence | Current symptom | Scaling risk | Suggested improvement |
|---|---|---|---|---|
| Recognition and publish work are synchronous in one queue consumer | `SmartParking/main.py` | Events wait while previous event is processed | Gate event latency increases with slow OCR/broker or multiple queued scans | Measure expected event rate before considering concurrency |
| Preview updates read frames from the same camera objects used by the flow | `SmartParking/vision/camera_preview.py`, `SmartParking/core/parking_flow.py`, `SmartParking/vision/camera.py` | Preview and RFID capture each call `read()` on the camera | The captured event frame can be whichever frame is next after preview reads; frame ownership is not separately buffered | Confirm capture timing expectations; add frame coordination only if required |
| Plate JPEG is embedded in the MQTT JSON payload | `SmartParking/core/parking_flow.py`, `SmartParking/README.md` | Message size scales with crop encoding size | Larger crops increase broker/network payload costs | Validate broker limits and image-size expectations for deployment |

## 5) Fragile/High-Churn Areas

| Area | Why fragile | Churn signal | Safe change strategy |
|---|---|---|---|
| `main.py`, `core/parking_flow.py`, MQTT bridge | They connect configuration, devices, queueing, and ticket lifecycle | Available project history at scan time contains one initial commit; this is insufficient to identify high-churn files | Preserve injected boundaries and add focused tests around behavioral changes |
| Recognition pipeline and model assets | Inference behavior depends on Darknet model/config and OCR/model/image quality | No commit-frequency signal is meaningful from the available history | Use sample-image checks and manual verification in addition to unit tests |

## 6) `[ASK USER]` Questions

1. [ASK USER] Is `Dac ta he thong bai do xe IoT.md` the source of truth for the intended system, including website-controlled barriers, emergency sensors, occupancy monitoring, and historical logs, or is the smaller current Python/MQTT workflow the target?
2. Ticket classification and entry/exit matching belong to the website/backend; the Python app publishes observed UID/plate events.

## 7) Evidence

- `SmartParking/Dac ta he thong bai do xe IoT.md`
- `SmartParking/README.md`
- `SmartParking/main.py`
- `SmartParking/core/parking_flow.py`
- `SmartParking/communication/mqtt_client.py`
- `SmartParking/vision/camera_preview.py`
- `SmartParking/hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino`
- `SmartParking/.env.example`
- `SmartParking/.gitignore`
- `git log --oneline` (one project commit was present when scanned)
