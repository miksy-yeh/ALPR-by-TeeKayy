# Technology Stack

## 1) Runtime Summary

| Area | Value | Evidence |
|---|---|---|
| Primary language | Python | `SmartParking/main.py`, `SmartParking/requirements.txt` |
| Runtime + version | Python 3.13 is the documented requirement | `SmartParking/README.md` |
| Package manager | pip with a `requirements.txt` manifest | `SmartParking/README.md`, `SmartParking/requirements.txt` |
| Module/build system | Python packages with direct module imports; no separate build step is documented | `SmartParking/main.py`, `SmartParking/vision/run_image.py` |

## 2) Production Frameworks and Dependencies

| Dependency | Version | Role in system | Evidence |
|---|---|---|---|
| OpenCV headless | `>=4.8,<5` | Camera frames, Darknet DNN inference, image operations and JPEG encoding | `SmartParking/requirements.txt`, `SmartParking/vision/license_plate.py` |
| EasyOCR | Unpinned | OCR on detected plate crops | `SmartParking/requirements.txt`, `SmartParking/vision/ocr.py` |
| Paho MQTT | Unpinned | Subscribe to ESP RFID topics and publish backend events | `SmartParking/requirements.txt`, `SmartParking/communication/mqtt_client.py` |
| python-dotenv | Unpinned | Load `.env` configuration | `SmartParking/requirements.txt`, `SmartParking/config.py` |
| Pillow | Unpinned | Render camera preview frames in Tkinter | `SmartParking/requirements.txt`, `SmartParking/vision/camera_preview.py` |
| pyserial | Unpinned | Listed as a dependency; the active `main.py` flow does not use a serial RFID reader | `SmartParking/requirements.txt`, `SmartParking/main.py`, `SmartParking/.env.example` |
| SQLite | Python standard library | Store active parking tickets | `SmartParking/core/ticket_registry.py` |
| Darknet YOLOv3-tiny | Model files are stored in the repository; Python package version not applicable | Detect and crop license-plate regions through OpenCV DNN | `SmartParking/models/README.md`, `SmartParking/vision/license_plate.py` |

## 3) Development Toolchain

| Tool | Purpose | Evidence |
|---|---|---|
| `unittest` and `unittest.mock` | Unit tests and fakes/mocks | `SmartParking/tests/`, `SmartParking/README.md` |
| No configured linter or formatter found | No project-level lint/format configuration was found by the repository scan | Scan result; no matching config in `SmartParking/` |
| No CI or container configuration found | No pipeline/container config was found by the repository scan | Scan result; no matching config in `SmartParking/` |

## 4) Key Commands

Run from `SmartParking/` in PowerShell:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python main.py
python -m vision.run_image --image "samples/0207_07240_b.jpg"
```

## 5) Environment and Config

- Configuration is loaded from process environment variables and `.env` by `config.load_config()`.
- `.env.example` documents the camera sources, YOLO model/config paths, MQTT broker/topics, and SQLite path.
- `main.py` requires distinct entry/exit camera sources, a YOLO model, and configured MQTT topics. The Darknet `.weights` model also requires its `.cfg`.
- The default broker is `192.168.1.13:1883`; MQTT TLS defaults to disabled. These are configuration defaults, not proof of deployment settings.
- `.env` is listed in `.gitignore`; use `.env.example` as the non-secret configuration template.

## 6) Evidence

- `SmartParking/README.md`
- `SmartParking/requirements.txt`
- `SmartParking/.env.example`
- `SmartParking/config.py`
- `SmartParking/main.py`
- `SmartParking/models/README.md`
- `SmartParking/tests/`
