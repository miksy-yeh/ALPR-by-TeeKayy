# Testing Patterns

## 1) Test Stack and Commands

- Primary test framework: Python standard-library `unittest`.
- Assertion/mocking tools: `unittest.TestCase`, `unittest.mock`, temporary directories, and local fake classes.

```powershell
# Run from SmartParking/
python -m unittest discover -s tests -v
python -m unittest tests.test_parking_flow.ParkingFlowTests.test_entry_publishes_plate_and_rfid_and_records_ticket -v
```

- Separate integration/e2e command: [TODO] No live-service integration or end-to-end test command is configured.
- Coverage command/tool: [TODO] None is configured.

## 2) Test Layout

- Tests live under `tests/` and are named `test_*.py`.
- Files cover configuration, application startup validation, MQTT bridge, parking flow, SQLite registry, and vision modules.
- Test dependencies are initialized in `setUp()` and cleaned in `tearDown()` where temporary databases are used.

## 3) Test Scope Matrix

| Scope | Covered? | Typical target | Notes |
|---|---|---|---|
| Unit | Yes | Config, MQTT callbacks, flow behavior, registry, camera/detector/OCR wrappers | Uses fakes/mocks; no physical devices required |
| Integration | Partial/local | SQLite registry behavior and compositions of mocked flow components | Does not contact a real broker or require real camera/model inference |
| E2E | No evidence found | Full ESP-to-camera-to-backend journey | Requires hardware, broker, model, and external backend; no automated suite is shown |

## 4) Mocking and Isolation Strategy

- Dependencies are injectable: MQTT client factory, camera capture factory, detector model, OCR reader, publish callable, and image encoder.
- Tests replace those dependencies with `Mock`, `SimpleNamespace`, and fake helper classes.
- Ticket registry tests use a `TemporaryDirectory` and SQLite file, then remove the directory in teardown.
- No shared live hardware/network state is used by the inspected unit tests.

## 5) Coverage and Quality Signals

- Coverage tool + threshold: [TODO] Not configured.
- Current reported coverage: [TODO] Not measured in repository configuration.
- Known boundary: unit tests verify data flow and failure handling, not the real-world accuracy of the YOLO/OCR pipeline or ESP/broker behavior.

## 6) Evidence

- `SmartParking/README.md`
- `SmartParking/tests/test_config.py`
- `SmartParking/tests/test_main.py`
- `SmartParking/tests/test_mqtt_client.py`
- `SmartParking/tests/test_parking_flow.py`
- `SmartParking/tests/test_ticket_registry.py`
- `SmartParking/tests/test_vision_modules.py`
