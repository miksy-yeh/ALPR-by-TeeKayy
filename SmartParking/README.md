# SmartParking

Module Python nhận dạng phương tiện và chuyển tiếp sự kiện đến backend, thuộc
đề tài hệ thống quản lý và giám sát phương tiện thông minh.

## Trạng thái triển khai

- Đã có cấu hình môi trường, module camera, detector YOLO, OCR EasyOCR, lệnh
  chạy thử ảnh tĩnh và kiểm thử đơn vị độc lập phần cứng. Model YOLOv3-tiny
  Darknet đã được nạp và phát hiện biển số trên ảnh mẫu.
- OCR đã chạy end-to-end, nhưng kết quả trên ảnh mẫu CCTV có confidence thấp và
  cần kiểm tra thủ công. OCR dùng quy tắc vị trí biển số để sửa một số nhầm lẫn
  ký tự phổ biến, thử cả ảnh crop gốc và ảnh phóng đại, và giới hạn tối đa 6 chữ
  số sau chữ cái. Việc khớp định dạng không xác nhận biển số đúng thực tế.
- Đã tích hợp MQTT cho hai ESP đọc RFID, chụp ảnh/nhận diện biển số theo sự
  kiện, lưu vé đang hoạt động bằng SQLite và publish payload JSON cho website.
- Khi chạy `main.py`, hai cửa sổ camera vào/ra hiển thị trực tiếp; sự kiện RFID
  gửi ảnh crop biển số dạng JPEG data URI trong trường `plate_image`.

## Yêu cầu môi trường

- Python 3.13.
- Cài các gói Python trong `requirements.txt` trong môi trường ảo của dự án:

  ```powershell
  cd D:\datn\SmartParking
  py -3.13 -m venv .venv
  .\.venv\Scripts\Activate.ps1
  python -m pip install --upgrade pip
  pip install -r requirements.txt
  ```

Model EasyOCR sẽ tải dữ liệu nhận dạng vào cache người dùng trong lần chạy đầu.
OpenCV được cài ở bản headless để tương thích với EasyOCR; cửa sổ xem camera
dùng Tkinter/Pillow thay vì cửa sổ GUI của OpenCV.

## Cấu hình

1. Sao chép `.env.example` thành `.env`.
2. Gán `CAMERA_ENTRY_SOURCE` cho camera ở cổng vào và `CAMERA_EXIT_SOURCE`
   cho camera ở cổng ra. ESP cổng vào publish lên `MQTT_DEVICE_ENTRY_TOPIC`,
   ESP cổng ra publish lên `MQTT_DEVICE_EXIT_TOPIC`; hai nguồn camera phải khác
   nhau.    Broker mặc định là
   `192.168.1.13:1883`, MQTT TCP không TLS và không cần tài khoản.
3. Để trống các giá trị chưa biết. Không đưa mật khẩu hoặc thông tin nhạy cảm
   vào mã nguồn hay kho Git.

`config.py` đọc giá trị từ môi trường hoặc tệp `.env`. Camera và model cần được
cấu hình trước khi chạy ứng dụng. Broker/topic có giá trị mặc định từ
`.env.example`; thông tin đăng nhập và TLS chỉ bật khi được cấu hình.

Detector hiện dùng model YOLOv3-tiny Darknet đã được cung cấp trong `models/`:
`YOLO_MODEL_PATH` trỏ tới file `.weights`, `YOLO_CONFIG_PATH` tới file `.cfg`.
Không đổi sang một model YOLO chung chưa được huấn luyện phát hiện biển số.

## Thử nhận dạng ảnh

Đặt ảnh cần kiểm tra (`.jpg`, `.jpeg` hoặc `.png`) trong thư mục `samples/`.
Các đường dẫn model mặc định được đọc từ `.env`; chạy:

```powershell
.\.venv\Scripts\python.exe -m vision.run_image --image "D:\datn\SmartParking\samples\0207_07240_b.jpg"
```

Có thể thêm `--confidence 0.4` hoặc `--languages en`. Nếu cấu hình model qua
lệnh, Darknet cần cả `--model` và `--config`. Chương trình in JSON gồm tọa độ,
confidence phát hiện, `raw_ocr`, biển số sau sửa nhầm ký tự theo vị trí, và
`plate_format_valid`. Ảnh biển số nhỏ được phóng đại trước khi OCR. Trường
`plate_format_valid` chỉ chấp nhận hai số vùng + một chữ cái tại vị trí 3 +
từ 1 đến 6 chữ số; ứng viên sai dạng có `plate` rỗng và vẫn giữ `raw_ocr` để
kiểm tra. Quy tắc này không xác nhận biển số có thật hay OCR đã đọc đúng. Hãy
đối chiếu thủ công, nhất là các chữ số dễ nhầm như 1 và 7.

## Thử camera trên PC

Chưa cần RFID hay HiveMQ. Tạo môi trường ảo (nếu chưa tạo), kích hoạt rồi cài
các gói trong `requirements.txt`:

```powershell
cd D:\datn\SmartParking
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Windows hiện liệt kê hai thiết bị tên `USB Camera`. Lần dò hiện tại cho thấy
OpenCV index `1` đọc được frame 640×480; index `0` mở được nhưng chưa trả frame.
Cấu hình local tạm gán index `1` cho camera vào, còn camera ra để trống. Dò
lại các index OpenCV bằng:

```powershell
.\.venv\Scripts\python.exe -m vision.list_cameras
```

Xem camera vào để xác định đúng hướng hình ảnh:

```powershell
.\.venv\Scripts\python.exe -m vision.run_camera --role entry
```

Với camera ra, thử index `0` sau khi đảm bảo camera không bị ứng dụng khác chiếm:

```powershell
.\.venv\Scripts\python.exe -m vision.run_camera --role exit --source 0
```

Nếu xem được đúng camera ra, lưu `CAMERA_EXIT_SOURCE=0` vào `.env`; nếu không,
dò lại sau khi kiểm tra quyền camera/ứng dụng đang sử dụng thiết bị. Chỉ gán
role theo hình ảnh và vị trí làn xe thực tế. Cửa sổ xem
đóng bằng `q` hoặc `Esc`. Nếu index mở được nhưng không trả frame, đóng ứng dụng
khác đang dùng camera, kiểm tra quyền Camera trong Windows Settings và thử lại.
Với video lưu trên máy, có thể chỉ định nguồn trực tiếp:

```powershell
python -m vision.run_camera --source "D:\duong-dan\video.mp4"
```

Lệnh này chỉ kiểm tra lấy và hiển thị hình ảnh.

## MQTT và RFID

Hai ESP32 kết nối trực tiếp broker MQTT và publish UID dạng text UTF-8 (ví dụ
`04A1B2C3`), không kèm JSON:

| Thiết bị | Topic ESP publish | Topic website/backend nhận |
| --- | --- | --- |
| ESP cổng vào | `parking/entry/rfid` | `parking/entry` |
| ESP cổng ra | `parking/exit/rfid` | `parking/exit` |

Khi xe vào, ứng dụng chụp frame từ camera vào, chạy YOLO/OCR, hỏi nhân viên loại
vé `day` hoặc `month`, ghi RFID/biển số/loại vé vào `TICKET_DATABASE_PATH` (mặc định
`data/tickets.sqlite3`) và gửi:

```json
{"plate":"30A12345","rfid":"04A1B2C3","plate_image":"data:image/jpeg;base64,..."}
```

`plate_image` là ảnh JPEG đã cắt theo vùng biển số do YOLO phát hiện, được mã
hóa Base64 dạng data URI để website giải mã/hiển thị trực tiếp. Khi xe ra, ứng
dụng tra loại vé theo UID đã lưu và gửi:

```json
{"rfid":"04A1B2C3","plate_image":"data:image/jpeg;base64,..."}
```

cho vé ngày (ảnh được phát hiện từ camera ra), hoặc:

```json
{"plate":"30A12345","rfid":"04A1B2C3","plate_image":"data:image/jpeg;base64,..."}
```

cho vé tháng. Với vé tháng, camera ra chụp/nhận diện biển số tại thời điểm quét;
vé ngày cũng cần phát hiện được vùng biển số để đính kèm ảnh. Vé bị đóng sau khi
publish thành công. Nếu không nhận diện được biển số (vé tháng), không phát hiện
được vùng cắt, vé không tồn tại hoặc publish lỗi, ứng dụng ghi lỗi và không giả
lập thành công.

Đặt `CAMERA_ENTRY_SOURCE`, `CAMERA_EXIT_SOURCE`, `YOLO_MODEL_PATH` và
`YOLO_CONFIG_PATH` trong `.env`, sau đó chạy từ thư mục dự án:

```powershell
.\.venv\Scripts\python.exe main.py
```

Website/backend cần subscribe `parking/entry` và `parking/exit`. Khi chạy
`main.py`, hai cửa sổ camera vào/ra sẽ mở; đóng một cửa sổ để dừng ứng dụng.
Có thể đổi topic trong `.env`; `MQTT_DEVICE_ENTRY_TOPIC` và
`MQTT_DEVICE_EXIT_TOPIC` là topic nhận UID từ ESP, tách biệt với topic gửi web.

### Nạp firmware cho ESP32 đọc RFID

Sketch mẫu ở `hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino` giả định dùng
ESP32 Dev Module và đầu đọc RC522. Nối RC522 theo SPI mặc định trong sketch:

| RC522 | ESP32 |
| --- | --- |
| SDA/SS | GPIO 5 |
| SCK | GPIO 18 |
| MISO | GPIO 19 |
| MOSI | GPIO 23 |
| RST | GPIO 22 |
| 3.3V | 3V3 |
| GND | GND |

RC522 dùng nguồn 3.3V. Nếu board ESP32 hoặc chân nối khác, sửa các hằng số
`RFID_*_PIN` trong sketch cho đúng trước khi nạp.

1. Cài Arduino IDE, chọn board ESP32 phù hợp và cài các thư viện
   **MFRC522** và **PubSubClient** từ Library Manager.
2. Điền `WIFI_SSID`, `WIFI_PASSWORD` và `MQTT_HOST` trong sketch. `MQTT_HOST`
   phải là địa chỉ IP LAN của máy chạy broker, không phải `localhost`; máy
   chạy Python và ESP phải truy cập cùng broker.
3. Với ESP ở cổng vào, giữ `MQTT_TOPIC` là `parking/entry/rfid`. Với ESP ở
   cổng ra, đổi thành `parking/exit/rfid`. Hai ESP dùng cùng Wi-Fi và broker,
   nhưng topic khác nhau. Nếu broker có xác thực, điền `MQTT_USERNAME` và
   `MQTT_PASSWORD`; nếu không, để trống.
4. Chọn cổng COM của ESP32 trong Arduino IDE rồi nạp sketch. Mở Serial Monitor
   ở 115200 baud để xem trạng thái Wi-Fi/MQTT và UID đã gửi.

Khi quét thẻ, ESP publish UID dạng text UTF-8, viết hoa và không có dấu phân
cách, ví dụ `04A1B2C3`. Đây là định dạng `MqttBridge` đang nhận; Python cần
được chạy với cấu hình broker/topic tương ứng trong `.env`. Không đưa thông tin
Wi-Fi hoặc mật khẩu broker thật vào mã nguồn công khai.

## Cấu trúc dự án

```text
SmartParking/
├── main.py                         # Điểm chạy MQTT/camera/RFID
├── config.py
├── requirements.txt
├── README.md
├── .env.example
├── hardware/
│   ├── __init__.py
│   └── esp32_rfid_mqtt/
│       └── esp32_rfid_mqtt.ino
├── vision/
│   ├── camera.py
│   ├── list_cameras.py
│   ├── license_plate.py
│   ├── ocr.py
│   ├── run_camera.py
│   └── run_image.py
├── core/
│   ├── parking_flow.py
│   ├── ticket_registry.py
│   └── __init__.py
├── communication/
│   ├── mqtt_client.py
│   └── __init__.py
├── models/
│   └── README.md
├── tests/
└── logs/
```

## Kiểm thử

Chạy các test đơn vị không cần camera, OpenCV, model YOLO hoặc EasyOCR đã cài:

```powershell
python -m unittest discover -s tests -v
```

Các test dùng model/reader giả chỉ kiểm tra luồng dữ liệu, cắt vùng ảnh, chuẩn
hóa OCR, xử lý lỗi, cấu hình, ghép sự kiện MQTT và lưu vé; không đo độ chính xác
nhận dạng thực tế. Kiểm thử nhận dạng cần trọng số YOLO và ảnh mẫu.
