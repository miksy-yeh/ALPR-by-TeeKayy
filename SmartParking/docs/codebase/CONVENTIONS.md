# Coding Conventions

## 1) Naming Rules

| Item | Rule | Example | Evidence |
|---|---|---|---|
| Files | Lowercase `snake_case` | `parking_flow.py`, `mqtt_client.py` | `SmartParking/core/`, `SmartParking/communication/` |
| Functions/methods | `snake_case`; private helpers begin with `_` | `process_entry`, `_capture_plate` | `SmartParking/core/parking_flow.py` |
| Types/classes | `PascalCase` | `ParkingFlow`, `TicketRegistry`, `PlateDetection` | `SmartParking/core/`, `SmartParking/vision/` |
| Constants/env vars | Constants and environment keys use uppercase with underscores | `MQTT_TLS`, `WIFI_RETRY_INTERVAL_MS` | `SmartParking/config.py`, `SmartParking/.env.example`, firmware sketch |

## 2) Formatting and Linting

- Formatter: [TODO] No formatter configuration is present in the project root.
- Linter: [TODO] No linter configuration is present in the project root.
- Python code uses type annotations on public and internal interfaces in the core modules; formatting is consistent with four-space indentation and standard Python naming.
- Run the existing test command: `python -m unittest discover -s tests -v` from `SmartParking/`.

## 3) Import and Module Conventions

- Standard-library imports precede third-party imports, followed by project-local imports in the inspected modules.
- Modules use direct absolute imports from the project package root, e.g. `from core.ticket_registry import TicketRegistry`.
- No wildcard imports or alias/barrel-export policy is evident in the runtime modules.

## 4) Error and Logging Conventions

- Invalid configuration and input raise `ValueError`; missing records use `LookupError`; device, publish, and dependency failures are surfaced as `RuntimeError` or `TimeoutError`.
- MQTT decoding/topic issues and worker failures are logged. `main.py` configures timestamp, level, logger name, and message.
- `.env` is ignored by Git; `.env.example` contains configuration placeholders/defaults. Do not put real credentials in source or tracked configuration.

## 5) Testing Conventions

- Tests are in `tests/test_*.py`, grouped by subsystem and implemented with standard-library `unittest`.
- Use `unittest.mock`, fake frames, fake MQTT clients, and constructor-injected dependencies to isolate hardware/network/model integrations.
- Coverage threshold and coverage reporting tool: [TODO] None is configured in the inspected project files.

## 6) Evidence

- `SmartParking/main.py`
- `SmartParking/config.py`
- `SmartParking/core/parking_flow.py`
- `SmartParking/communication/mqtt_client.py`
- `SmartParking/tests/`
- `SmartParking/.gitignore`
