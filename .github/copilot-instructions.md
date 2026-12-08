# Hướng dẫn cho Copilot

Ứng dụng Python nằm trong `SmartParking/`; chạy các lệnh bên dưới từ thư mục này. README tại `SmartParking/README.md` là hướng dẫn vận hành chi tiết, bao gồm cấu hình camera, MQTT và nạp firmware ESP32.

## Môi trường và lệnh

Dự án yêu cầu Python 3.13. Cài dependencies trong môi trường ảo bằng:

```powershell
py -3.13 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

Chạy toàn bộ unit tests:

```powershell
python -m unittest discover -s tests -v
```

Chạy một test cụ thể:

```powershell
python -m unittest tests.test_parking_flow.ParkingFlowTests.test_entry_publishes_plate_and_rfid_and_records_ticket -v
```

Các unit tests dùng mock/fake cho camera, model, OCR và MQTT; chúng không cần thiết bị thật hoặc model YOLO/EasyOCR để kiểm tra luồng dữ liệu. Kiểm tra nhận dạng thực tế cần cấu hình model và ảnh mẫu.

Sau khi cấu hình `.env`, chạy ứng dụng từ `SmartParking/`:

```powershell
python main.py
```

Thử nhận dạng ảnh bằng:

```powershell
python -m vision.run_image --image "samples/0207_07240_b.jpg"
```

## Kiến trúc và luồng dữ liệu

- `main.py` là composition root: đọc `Settings`, kiểm tra cấu hình hai camera và MQTT, khởi tạo các dịch vụ, rồi chạy worker xử lý RFID. `MqttBridge` đưa sự kiện vào/ra vào queue; worker chuyển chúng cho `ParkingFlow`. Cửa sổ preview Tkinter đọc hình từ hai camera; khi dừng, ứng dụng đóng worker, MQTT và camera.
- `vision/` cung cấp camera, phát hiện vùng biển số và OCR. `LicensePlateDetector` trả các vùng cắt kèm tọa độ/confidence; `PlateOCR` chuẩn hóa ký tự và kiểm tra mẫu biển số Việt Nam (2 chữ số + 1 chữ cái + 1–6 chữ số). Mẫu đúng định dạng chỉ là kiểm tra cú pháp, không xác nhận biển số hoặc kết quả OCR là đúng.
- Detector mặc định sử dụng YOLOv3-tiny Darknet trong `models/`: trọng số `.weights` cần file cấu hình `.cfg`. Không thay bằng model YOLO tổng quát chưa được huấn luyện phát hiện biển số.
- `core/parking_flow.py` phối hợp camera, detector, OCR, kho vé và MQTT. Khi vào, kiểm tra RFID/biển số trùng, nhận diện biển số, chọn loại vé, publish JSON rồi ghi vé. Khi ra, tra loại vé; vé tháng cần nhận diện biển số, vé ngày chỉ gửi RFID và ảnh crop. Chỉ đóng vé sau khi publish thành công; giữ thứ tự này để lỗi publish không làm mất vé.
- `core/ticket_registry.py` lưu các vé đang hoạt động trong SQLite; RFID và biển số được chuẩn hóa chữ hoa và phải là duy nhất. Đường dẫn DB mặc định là `data/tickets.sqlite3`.
- `communication/mqtt_client.py` nhận UID ESP dưới dạng text UTF-8 trên topic riêng cho cổng vào/ra, chuẩn hóa rồi xếp vào queue; các topic gửi website/backend nhận payload JSON. Firmware mẫu nằm trong `hardware/esp32_rfid_mqtt/`.
- `config.py` gom cấu hình môi trường/`.env` vào `Settings` bất biến. Dùng `.env.example` làm danh sách biến cấu hình; không đưa thông tin xác thực thật vào mã nguồn hoặc Git. `CAMERA_SOURCE` cũ chỉ là fallback cho camera vào, còn hai camera vào/ra phải là nguồn khác nhau.

## Quy ước riêng của repository

- Giữ ranh giới giữa `vision/` (đọc ảnh/nhận diện), `core/` (nghiệp vụ vé), `communication/` (MQTT), và `main.py` (khởi tạo, điều phối, dọn dẹp).
- Giữ khả năng kiểm thử không cần phần cứng: các module nhận dependency qua constructor (camera factory, model/reader, MQTT client factory, publisher, image encoder); tests thay chúng bằng fake hoặc `unittest.mock`.
- Chỉ đánh dấu biển số hợp lệ theo cùng quy tắc OCR hiện có; giữ `raw_ocr` để chẩn đoán khi ứng viên không khớp định dạng. Không diễn giải `plate_format_valid` thành xác minh biển số thật.
- MQTT của ESP gửi UID text thuần, không phải JSON; JSON chỉ được tạo ở luồng publish tới website/backend. Giữ các topic thiết bị và topic backend là hai nhóm cấu hình tách biệt.
