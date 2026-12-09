# ĐẶC TẢ HỆ THỐNG QUẢN LÝ, GIÁM SÁT PHƯƠNG TIỆN IoT (Wi-Fi + MQTT)

> Phiên bản 3 — đối chiếu hợp đồng tích hợp với repo **SmartParking** (Python) và sketch ESP32 hiện có.
>
> Tài liệu gồm hai lớp thông tin cần phân biệt: (1) nguyên lý/thiết kế dự kiến cho Node 1 và Node 2; (2) những gì repo Python và sketch ESP32 mẫu thực sự đang triển khai. Các nguyên lý và sơ đồ chân ESP32 ở những mục riêng được giữ nguyên; trạng thái tích hợp với repo được ghi rõ tại mục 15.
>
> Quy ước đánh dấu:
> - **[ĐỀ XUẤT]**: chi tiết thiết kế dự kiến, chưa có trong sketch ESP32 mẫu.
> - **[ĐÃ CÓ TRONG REPO]**: hành vi hiện được triển khai trong repo Python hoặc sketch mẫu.
> - **[CHƯA CÓ TRONG REPO]**: giao diện/hành vi được mô tả cho thiết kế tổng thể nhưng chưa được triển khai trong repo.
> - **[CẦN SỬA REPO]**: thay đổi cần làm trong app Python để hiện thực hợp đồng đã thống nhất; không đồng nghĩa với thay đổi được thực hiện trong tài liệu này.
> - **[CHỜ NHÓM WEB]**: trách nhiệm của website/backend; tài liệu chỉ quy định hợp đồng MQTT.

---

## Mục lục

1. [Mục đích sử dụng](#1-mục-đích-sử-dụng)
2. [Tổng quan kiến trúc](#2-tổng-quan-kiến-trúc)
3. [Luồng xử lý end-to-end](#3-luồng-xử-lý-end-to-end)
4. [Mặt bằng sa bàn và vị trí thiết bị](#4-mặt-bằng-sa-bàn-và-vị-trí-thiết-bị)
5. [Danh sách thiết bị](#5-danh-sách-thiết-bị)
6. [Phân bổ chân GPIO](#6-phân-bổ-chân-gpio)
7. [Đặc tính tín hiệu của từng cảm biến/cơ cấu](#7-đặc-tính-tín-hiệu-của-từng-cảm-biếncơ-cấu)
8. [Các chế độ hoạt động](#8-các-chế-độ-hoạt-động)
9. [Nguyên lý hoạt động Node 1 — Làn vào](#9-nguyên-lý-hoạt-động-node-1--làn-vào)
10. [Nguyên lý hoạt động Node 2 — Làn ra và an toàn](#10-nguyên-lý-hoạt-động-node-2--làn-ra-và-an-toàn)
11. [Giao tiếp MQTT (topic + payload)](#11-giao-tiếp-mqtt-topic--payload)
12. [Đường tín hiệu khẩn cấp GPIO-to-GPIO](#12-đường-tín-hiệu-khẩn-cấp-gpio-to-gpio)
13. [Nội dung hiển thị LCD 16x2](#13-nội-dung-hiển-thị-lcd-16x2)
14. [Hằng số cấu hình và thời gian](#14-hằng-số-cấu-hình-và-thời-gian)
15. [Đối chiếu phạm vi tích hợp với repo SmartParking](#15-đối-chiếu-phạm-vi-tích-hợp-với-repo-smartparking)

---

## 1. Mục đích sử dụng

Thiết kế tổng thể hướng tới tự động hóa việc kiểm soát xe ra/vào một bãi đỗ nhỏ và giám sát an toàn cháy nổ trong bãi. Trạng thái giữa thiết kế và repo hiện tại:

- **RFID, camera và nhận diện biển số — [ĐÃ CÓ TRONG REPO]**: app nhận UID từ MQTT, đọc camera theo làn, phát hiện/OCR biển số và gửi sự kiện JSON lên backend. ESP32 mẫu hiện chỉ publish UID.
- **Quyết định loại vé — [CHỜ NHÓM WEB]**: trách nhiệm nghiệp vụ thuộc website/backend. Repo hiện tại vẫn hỏi nhân viên `day/month` để ghi loại vé vào SQLite cục bộ; giá trị này không được gửi trong payload. Đây là hành vi tạm thời của repo, chưa phải luồng phân loại của website.
- **Trùng RFID/biển số — một phần [ĐÃ CÓ TRONG REPO]**: app từ chối RFID hoặc biển số đã có vé đang hoạt động khi xe vào và tra vé theo RFID khi xe ra. App chưa so sánh biển số nhận diện lúc ra với biển số đã lưu.
- **Giám sát 5 ô đỗ và cảnh báo gas/lửa — [CHƯA CÓ TRONG REPO]**: đây là chức năng dự kiến của ESP32 trong các mục nguyên lý hoạt động; sketch đi kèm repo chưa triển khai các cảm biến/barrier này.
- **Lưu dữ liệu — một phần [ĐÃ CÓ TRONG REPO]**: SQLite hiện lưu vé đang hoạt động, không phải lịch sử đầy đủ. App gửi biển số, RFID và ảnh crop lên backend.

---

## 2. Tổng quan kiến trúc

Sơ đồ dưới đây thể hiện kiến trúc tích hợp mục tiêu; không phải tất cả các nhánh đều đã có trong code hiện tại.

```
                          Wi-Fi 2,4 GHz (cùng mạng LAN)
                       MQTT broker 192.168.1.13:1883 (TCP, không TLS)
 ┌──────────────────────────┐                       ┌──────────────────────────────┐
 │ NODE 1 – LÀN VÀO (ESP32) │ ── UID (text) ──────► │ APP PYTHON SmartParking      │
 │ RC522#1, LCD1, Servo1    │  parking/entry/rfid   │ - 2 camera (vào/ra)          │
 │ IR1..IR5 ô đỗ, IR6 làn   │                       │ - YOLOv3-tiny + EasyOCR      │
 └──────────▲───────▲───────┘                       │ - SQLite vé đang hoạt động   │
            │       │ lệnh điều khiển (JSON)        └──────────────┬───────────────┘
            │       │ parking/node1/control                         │ JSON {plate, rfid,
            │       │                                               │ plate_image,...}
            │ GPIO  │                                               ▼ parking/entry, parking/exit
            │ khẩn  │                               ┌──────────────────────────────┐
            │ cấp   └────────────────────────────── │ WEBSITE / BACKEND [CHỜ NHÓM WEB]
            │                                       │ - Quyết định cho phép/từ chối │
 ┌──────────┴───────────────┐ ◄─────────────────── │ - Hiển thị, tính phí (tuỳ)    │
 │ NODE 2 – LÀN RA (ESP32)  │  parking/node2/control└──────────────────────────────┘
 │ RC522#2, LCD2, Servo2    │
 │ IR7 làn ra               │ ── UID (text) ──► parking/exit/rfid ──► APP PYTHON
 │ MQ-6, cảm biến lửa       │
 └──────────────────────────┘
```

**Phân chia trách nhiệm:**

| Thành phần | Quyết định | Thực thi |
|---|---|---|
| **Node 1** | Có xe ở cổng chưa, bãi còn chỗ không (IR1–IR5), xe đã qua barrier chưa, có tín hiệu khẩn cấp không | Đọc thẻ, gửi UID, chờ lệnh, đóng/mở Servo1, LCD1, báo trạng thái ô đỗ |
| **Node 2** | Có xe ở cổng chưa, **có cháy/rò gas không (tự quyết, không cần mạng)** | Đọc thẻ, gửi UID, chờ lệnh, Servo2, LCD2, phát tín hiệu khẩn cấp |
| **App Python SmartParking** | Kiểm tra trùng RFID/biển lúc vào; tra vé theo RFID lúc ra | Chụp ảnh, nhận diện biển số, publish JSON và duy trì danh sách vé đang hoạt động cục bộ. Hiện tại còn hỏi nhân viên `day/month` như giải pháp tạm; chưa đối chiếu biển số lúc ra |
| **Website/backend** | **Phân loại vé và ra quyết định nghiệp vụ** cho phép/từ chối, phí gửi xe (nếu có) | Nhận JSON từ app; theo thiết kế, publish lệnh điều khiển xuống ESP32 và hiển thị cho quản lý |

> **Trạng thái tích hợp:** app hiện chưa subscribe topic điều khiển và chưa nhận kết quả `allow/deny`; sketch ESP32 trong repo cũng chưa subscribe lệnh. Vì vậy nhánh website → ESP32 trong sơ đồ chưa chạy end-to-end với code hiện có. Xem mục 15.

Nguyên tắc:
- **ESP32 không tự mở barrier cho xe thường** — chỉ mở khi nhận lệnh `allow` từ website (hoặc khi khẩn cấp, hoặc lệnh thủ công `open`).
- **ESP32 tự quyết mọi việc về an toàn**: chống đóng barrier vào xe, khẩn cấp cháy/gas.
- Giữ quy ước của repo: **ESP gửi UID dạng text thuần**; ESP nhận lệnh từ website dạng **JSON**.

---

## 3. Luồng xử lý end-to-end

### 3.1. Xe vào (tiêu chuẩn)

```
Xe   Node1(ESP32)          Broker         App Python               Website
 │  IR6 phát hiện xe
 │  LCD "MOI QUET THE"
 ├─quẹt thẻ─►
 │  kiểm tra còn chỗ
 │  publish "04A1B2C3" ──► parking/entry/rfid ──► nhận UID
 │  LCD "DANG KIEM TRA"                          chụp camera vào
 │                                                YOLO + OCR → "30A12345"
 │                                                kiểm tra trùng RFID/biển
 │                                                hỏi nhân viên day/month (tạm thời)
 │                                                publish JSON ──► parking/entry ──► nhận sự kiện
 │                                                ghi vé SQLite sau publish thành công
 │                          parking/node1/control ◄─────────────────────────── theo thiết kế mục tiêu
 │  so khớp rfid đang chờ
 │  mở Servo1, LCD "MOI XE VAO"
 ├─xe chạy qua─►
 │  IR6 trống 2 s → đóng
 │  publish event PASSED ──► parking/node1/event
```

> Trong repo hiện tại, app publish sự kiện vào `parking/entry` nhưng không chờ website trả lệnh. Sketch ESP32 mẫu chưa subscribe `parking/node1/control`; do đó đoạn chờ `allow/deny`, mở barrier theo kết quả website và publish event là luồng dự kiến cho firmware, chưa phải tích hợp đang chạy.

### 3.2. Xe ra (tiêu chuẩn)
Theo thiết kế ESP, dùng IR7 và topic `parking/exit/rfid`. Trong repo hiện tại, app tra vé theo RFID; vé ngày chỉ phát hiện/cắt vùng biển số để đính kèm ảnh, vé tháng chạy OCR và gửi biển số nhận diện. App **chưa so sánh** biển số lúc ra với biển số đã lưu. App publish sự kiện lên `parking/exit`, sau đó xóa vé đang hoạt động nếu publish thành công; app chưa chờ `allow/deny` từ website. Website phân loại vé/quyết định nghiệp vụ theo phạm vi đã thống nhất; giao tiếp điều khiển ngược xuống ESP là phần tích hợp dự kiến.

### 3.3. Từ chối
Trong repo hiện tại, lỗi camera/nhận diện, RFID hoặc vé được raise và ghi log ở worker; app **không publish mã lỗi** lên website và chưa nhận lệnh `deny`. Danh sách `reason` ở mục 11 là hợp đồng dự kiến cho lệnh website gửi ESP, không phải payload lỗi mà app đang phát. Nếu cần website quyết định từ chối dựa trên lỗi của app, phải bổ sung thông điệp lỗi riêng trong một thay đổi repo sau này **[CẦN SỬA REPO]**.

Theo nguyên lý ESP dự kiến, nếu không có lệnh nào về trong `RESULT_TIMEOUT_MS` (mặc định 10 s) → ESP hiển thị `LOI HE THONG`, giữ barrier đóng, chờ nhân viên mở thủ công. Với repo/sketch hiện tại, không có lệnh phản hồi nên nhánh này sẽ timeout nếu dùng firmware theo state machine trước khi bổ sung tích hợp backend.

### 3.4. Khẩn cấp
Node 2 phát hiện lửa/gas → mở Servo2, kéo GPIO16 lên HIGH → Node 1 mở Servo1 và từ chối mọi thẻ. Không cần app Python hay website. Chi tiết ở mục 10.2 và 12.

---

## 4. Mặt bằng sa bàn và vị trí thiết bị

```
 ┌──────────────────────────────────────────────────────────────┐
 │   KHU VỰC ĐỖ XE                                               │
 │   ┌────┐ ┌────┐ ┌────┐ ┌────┐ ┌────┐        ┌──────────────┐   │
 │   │ S1 │ │ S2 │ │ S3 │ │ S4 │ │ S5 │        │ KHU VỰC AN   │   │
 │   │IR1 │ │IR2 │ │IR3 │ │IR4 │ │IR5 │        │ TOÀN: MQ-6,  │   │
 │   └────┘ └────┘ └────┘ └────┘ └────┘        │ cảm biến lửa │   │
 │                                              └──────────────┘   │
 │        ─────────── đường nội bộ ───────────                     │
 │                                                                 │
 │  LÀN VÀO  ──►  [IR6][RFID1][LCD1][Camera vào] ══Servo1══        │
 │  LÀN RA   ◄──  ══Servo2══ [IR7][RFID2][LCD2][Camera ra]         │
 └──────────────────────────────────────────────────────────────┘
```

- **IR6 / IR7** đặt ngay trước/dưới thanh barrier: vừa phát hiện "xe đang chờ", vừa là cảm biến **chống đóng barrier vào xe**.
- **IR1–IR5** đặt tại mỗi ô đỗ: có xe → ô bị chiếm.
- **Camera vào/ra** nối với máy chạy app Python (USB), hướng vào biển số xe đang đứng tại IR6/IR7. Vị trí xe dừng để quẹt thẻ phải nằm trong khung hình camera — đây là điều kiện để nhận diện biển số thành công.

---

## 5. Danh sách thiết bị

| STT | Thiết bị | SL | Node | Giao tiếp | Ghi chú |
|---|---|---|---|---|---|
| 1 | ESP32 DevKit (ESP32-WROOM-32) | 2 | 1, 2 | Wi-Fi 2,4 GHz, MQTT | |
| 2 | Cảm biến hồng ngoại LM393 | 7 | N1: IR1–IR6, N2: IR7 | GPIO số | LOW khi có vật cản |
| 3 | RFID RC522 | 2 | 1, 2 | SPI | Nguồn **3,3 V** |
| 4 | LCD 1602 + I2C (PCF8574) | 2 | 1, 2 | I2C | Địa chỉ 0x27 hoặc 0x3F |
| 5 | Servo SG90 | 2 | 1, 2 | PWM 50 Hz | Nguồn 5 V riêng, tụ lọc, chung GND |
| 6 | MQ-6 | 1 | 2 | ADC (qua chia áp) | Cần làm nóng |
| 7 | Cảm biến lửa (DO + AO) | 1 | 2 | GPIO số + ADC | |
| 8 | Camera USB | 2 | Máy chạy app Python | USB | Không nối ESP32 |

---

## 6. Phân bổ chân GPIO

> ⚠️ **Sketch mẫu `hardware/esp32_rfid_mqtt` trong repo dùng RST của RC522 = GPIO22.** Trong hệ thống này GPIO22 là **SCL của LCD**. Firmware mới phải dùng **RST = GPIO27** theo bảng dưới; không nạp nguyên sketch mẫu.

### 6.1. Node 1 — Làn vào

| Thiết bị | Chân thiết bị | GPIO | Chế độ | Ghi chú |
|---|---|---|---|---|
| RC522 #1 | SCK / MISO / MOSI | 18 / 19 / 23 | SPI | VSPI mặc định |
| | SDA(SS) | 5 | OUTPUT | |
| | RST | 27 | OUTPUT | |
| LCD1 | SDA / SCL | 21 / 22 | I2C | |
| Servo1 | Tín hiệu | 13 | PWM | |
| IR1–IR5 (ô S1–S5) | OUT | 25, 26, 32, 33, 4 | INPUT | |
| IR6 (làn vào) | OUT | 34 | INPUT | Chân chỉ vào, không có trở kéo nội |
| **[ĐỀ XUẤT]** Khẩn cấp từ Node 2 | — | 16 | INPUT_PULLDOWN | Mục 12 |

### 6.2. Node 2 — Làn ra và an toàn

| Thiết bị | Chân thiết bị | GPIO | Chế độ | Ghi chú |
|---|---|---|---|---|
| RC522 #2 | SCK / MISO / MOSI / SS / RST | 18 / 19 / 23 / 5 / 27 | SPI | |
| LCD2 | SDA / SCL | 21 / 22 | I2C | |
| Servo2 | Tín hiệu | 13 | PWM | |
| IR7 (làn ra) | OUT | 34 | INPUT | |
| MQ-6 | AO (qua chia áp) | 35 | ADC1_CH7 | |
| Cảm biến lửa | AO | 32 | ADC1_CH4 | |
| Cảm biến lửa | DO | 33 | INPUT | LOW khi có lửa (đa số module) |
| **[ĐỀ XUẤT]** Khẩn cấp sang Node 1 | — | 16 | OUTPUT | Mục 12 |

> Chân đọc analog đều thuộc **ADC1** nên đọc được khi Wi-Fi bật. GPIO4/25/26 (ADC2) chỉ đọc số nên không bị ảnh hưởng.

---

## 7. Đặc tính tín hiệu của từng cảm biến/cơ cấu

### 7.1. Cảm biến IR LM393
- `LOW` = **có xe**, `HIGH` = trống. LED trên module sáng khi có vật.
- Debounce: `IR_DEBOUNCE_MS` (300 ms) cho IR làn; `SLOT_DEBOUNCE_MS` (1000 ms) cho IR ô đỗ.

### 7.2. RFID RC522
- UID chuyển thành chuỗi **HEX in hoa, không dấu cách**, ví dụ `04A1B2C3` — **đúng định dạng app Python đang nhận** (Python cũng tự chuẩn hóa chữ hoa).
- Sau khi đọc: `PICC_HaltA()` và `PCD_StopCrypto1()`.
- Bỏ qua cùng UID quét lại trong `CARD_REPEAT_MS` (3 s), và **không gửi UID mới khi đang chờ kết quả** — tránh app Python báo trùng RFID.
- Khi khởi động đọc `VersionReg`: `0x91`/`0x92` là hợp lệ; `0x00`/`0xFF` → lỗi đấu dây.

### 7.3. Servo SG90 (barrier)
- `SERVO_CLOSED_DEG = 0`, `SERVO_OPEN_DEG = 90` (đảo nếu lắp ngược).
- Quay từng bước (2°/15 ms) để có thể **dừng và mở lại** khi IR làn phát hiện xe trong lúc đóng.

### 7.4. MQ-6
- AO 0–5 V → cầu chia áp (ví dụ 10 kΩ / 20 kΩ → tối đa ≈ 3,33 V) → GPIO35, ADC 12 bit, suy hao 11 dB.
- Làm nóng `GAS_WARMUP_MS` (60 s): không xét cảnh báo gas.
- Trung bình 10 mẫu; cảnh báo khi > `GAS_THRESHOLD` liên tục `ALARM_CONFIRM_MS` (1 s). **Ngưỡng phải hiệu chỉnh thực tế.**

### 7.5. Cảm biến lửa
- DO (GPIO33): LOW = có lửa — **tín hiệu chính**.
- AO (GPIO32): càng nhỏ khi lửa càng gần (kiểm chứng thực tế); dự phòng khi < `FLAME_AO_THRESHOLD`.
- Cảnh báo khi (DO = LOW **hoặc** AO < ngưỡng) liên tục 1 s.

### 7.6. LCD 1602 I2C
- 2 × 16 ký tự, không dấu. Hàm hiển thị tự cắt/đệm khoảng trắng; chỉ ghi khi nội dung đổi.

---

## 8. Các chế độ hoạt động

| Chế độ | Khi nào | Hành vi |
|---|---|---|
| **TIÊU CHUẨN** | Hệ thống đầy đủ, website trả lệnh | Quẹt thẻ → Python nhận diện → website `allow`/`deny` |
| **NGOẠI LỆ** | Bãi đầy, thẻ/biển đã ở trong bãi, không đọc được biển, không có vé, biển không khớp, quá thời gian chờ, nhân viên điều khiển thủ công | Barrier giữ đóng (trừ lệnh `open`), LCD hiện lý do, gửi event |
| **KHẨN CẤP** | Node 2 phát hiện lửa hoặc gas | Cả hai barrier mở và giữ mở, Node 1 không nhận thẻ. Ưu tiên cao nhất |
| **MẤT KẾT NỐI** | Mất Wi-Fi/MQTT | ESP không gửi được UID → LCD `MAT KET NOI` khi có xe; vẫn giám sát ô đỗ và khẩn cấp đầy đủ; tự kết nối lại |

Thứ tự ưu tiên: **KHẨN CẤP > lệnh thủ công > NGOẠI LỆ/TIÊU CHUẨN**.

> Không dùng chế độ "offline tự mở bằng danh sách thẻ trong code" như bản 1: khi mất mạng thì app Python cũng không nhận diện được biển số, nên cho xe qua sẽ làm sai dữ liệu vé. Nhân viên xử lý thủ công.

---

## 9. Nguyên lý hoạt động Node 1 — Làn vào

### 9.1. Khởi động
1. Serial 115200, LCD `KHOI DONG...`.
2. Cấu hình IR (INPUT), GPIO16 (INPUT_PULLDOWN).
3. Servo1 về `CLOSED`.
4. SPI + RC522, kiểm tra phiên bản (lỗi → LCD `LOI RFID`, các chức năng khác vẫn chạy).
5. Wi-Fi (chờ tối đa 10 s, quá hạn thì thử lại ngầm).
6. MQTT, client ID `esp32-node1`, Last Will `parking/node1/status` = `offline` (retained). Kết nối xong publish `online` (retained), subscribe `parking/node1/control` và `parking/alarm`.
7. Đọc 5 ô đỗ, publish `parking/slots` (retained), vào `IDLE`.

### 9.2. Giám sát ô đỗ (chạy song song)
- Đọc IR1–IR5 (debounce 1 s): chiếm = 1, trống = 0; `free = 5 − số ô chiếm`.
- Ô nào đổi trạng thái → publish ngay `parking/slots`; định kỳ 10 s publish lại.
- `free` hiện ở dòng 2 LCD1 khi chờ.

### 9.3. Máy trạng thái làn vào

```
 [IDLE] ──IR6 có xe──► (free==0?) ──có──► [FULL]
                            │ không
                            ▼
                      [WAIT_CARD] ──quẹt thẻ──► [WAIT_RESULT] ──allow──► [OPENING] ─► [WAIT_PASS] ─► [CLOSING] ─► [IDLE]
                            ▲                        │ deny/timeout                         ▲    │ IR6 có xe
                            └──────── [DENIED] ◄─────┘                                      └────┘ (mở lại)
 Bất kỳ trạng thái ── khẩn cấp ──► [EMERGENCY] ── hết khẩn cấp ──► [CLOSING]
```

| Trạng thái | Việc làm | Điều kiện chuyển |
|---|---|---|
| `IDLE` | LCD `BAI DO XE IOT` / `CON TRONG: x/5`. Thẻ quét khi không có xe → LCD `KHONG CO XE` 2 s, **không gửi UID**. | IR6 có xe → `FULL` nếu `free == 0`, ngược lại `WAIT_CARD` |
| `FULL` | LCD `BAI DA HET CHO` / `XIN CAM ON`. Không nhận thẻ. Event `FULL_REJECT`. | Xe rời IR6 → `IDLE`; có chỗ trống → `WAIT_CARD` |
| `WAIT_CARD` | LCD `MOI QUET THE` / `CON TRONG: x/5`. Nếu MQTT mất kết nối: LCD `MAT KET NOI` / `LIEN HE BAO VE`, không nhận thẻ. | Quẹt thẻ → publish UID lên `parking/entry/rfid`, lưu `pendingUid`, → `WAIT_RESULT`. Xe rời IR6 > 2 s → `IDLE` |
| `WAIT_RESULT` | LCD `DANG KIEM TRA..` / `VUI LONG CHO`. Bỏ qua thẻ mới. | Lệnh `allow` có `rfid == pendingUid` → `OPENING`. `deny` khớp → `DENIED`. Quá `RESULT_TIMEOUT_MS` (10 s) → `DENIED` lý do `TIMEOUT`. Lệnh có `rfid` khác → bỏ qua |
| `OPENING` | LCD `MOI XE VAO` / `BS:30A12345` (lấy `plate` trong lệnh, nếu có). Servo tới `OPEN`. | Tới vị trí mở → `WAIT_PASS` |
| `WAIT_PASS` | Giữ mở, theo dõi IR6. | IR6 trống liên tục 2 s → event `PASSED` → `CLOSING`. Quá 15 s mà IR6 trống suốt → event `PASS_TIMEOUT` → `CLOSING`. IR6 còn bị chắn → **không đóng** |
| `CLOSING` | Servo về `CLOSED` từng bước. **IR6 có xe trong lúc đóng → dừng, event `OBSTACLE_REOPEN`, về `OPENING`.** | Tới vị trí đóng → `IDLE` |
| `DENIED` | LCD lý do (mục 13) trong 3 s, barrier đóng, event `DENIED`. | Hết 3 s → `WAIT_CARD` nếu xe còn ở IR6, ngược lại `IDLE` |
| `EMERGENCY` | Servo mở và giữ. LCD `!! KHAN CAP !!` / `CAM XE VAO`. Không gửi UID. | Hết khẩn cấp (mục 10.2) → `CLOSING` (chỉ đóng khi IR6 trống) |

### 9.4. Điều kiện vào khẩn cấp tại Node 1
Một trong hai: GPIO16 = HIGH ổn định 200 ms, **hoặc** nhận `parking/alarm` có `"active": true`.
Thoát khẩn cấp khi: GPIO16 = LOW **và** (`parking/alarm` có `"active": false` hoặc mất MQTT).

### 9.5. Lệnh thủ công qua `parking/node1/control`
Lệnh không có trường `rfid` là lệnh thủ công, xử lý ở mọi trạng thái (trừ `close` khi khẩn cấp):
- `open`: mở barrier → `WAIT_PASS` (event `MANUAL_OPEN`). Dùng khi nhân viên cho xe qua sau khi bị từ chối/timeout.
- `close`: chỉ đóng nếu IR6 trống.
- `display`: hiện 2 dòng tuỳ ý trong `duration_ms`.
- `reboot`: khởi động lại.

---

## 10. Nguyên lý hoạt động Node 2 — Làn ra và an toàn

Hai khối độc lập trong cùng `loop()`: **khối an toàn** (ưu tiên, chạy mọi trạng thái) và **khối làn ra**.

### 10.1. Khởi động
Như Node 1, thêm: ADC 12 bit, suy hao 11 dB cho GPIO35/32; GPIO33 INPUT; GPIO16 OUTPUT = LOW; ghi thời điểm khởi động (làm nóng MQ-6). Client ID `esp32-node2`, Last Will `parking/node2/status`. Subscribe `parking/node2/control`.

### 10.2. Khối an toàn (mỗi 200 ms)

```
gasRaw  = trung bình 10 mẫu GPIO35
gasDetected   = đã qua làm nóng AND gasRaw > GAS_THRESHOLD          (ổn định 1 s)
flameDetected = flameDO == LOW OR flameAO < FLAME_AO_THRESHOLD      (ổn định 1 s)

nếu (gasDetected OR flameDetected) và chưa khẩn cấp:
    emergency = true; type = FIRE | GAS | FIRE_GAS
    GPIO16 = HIGH
    publish parking/alarm {"active":true,...} (retained)
    làn ra → EMERGENCY (mở Servo2, giữ mở)
```

**Thoát khẩn cấp:**
1. Cảm biến bình thường liên tục `ALARM_CLEAR_MS` (30 s) → tự thoát: `emergency = false`, GPIO16 = LOW, publish `{"active":false}` (retained), cả hai làn về `CLOSING` (đóng khi IR làn trống).
2. **[CHỜ NHÓM WEB]** Nếu website có nút xác nhận: đặt `REQUIRE_MANUAL_RESET = true`, khi đó sau bước 1 chỉ chuyển sang chờ (LCD `CHO XAC NHAN`), thoát khi nhận lệnh `reset_emergency`. Mặc định `false` vì website chưa có.
3. Trong lúc chờ mà cảm biến vượt ngưỡng lại → khẩn cấp đầy đủ.

Telemetry `parking/node2/safety` gửi mỗi 2 s và ngay khi trạng thái cảnh báo đổi.

### 10.3. Máy trạng thái làn ra
Cấu trúc như Node 1, khác ở:

| Điểm khác | Làn ra (Node 2) |
|---|---|
| Cảm biến làn | IR7 (GPIO34) |
| Không có `FULL` | Xe ra không phụ thuộc chỗ trống |
| Gửi UID | Text thuần lên `parking/exit/rfid` |
| Lệnh nhận | `parking/node2/control` |
| `allow` | LCD `TAM BIET!` / `PHI: 5000 VND` nếu lệnh có `fee`, ngược lại `BS:30A12345`; mở barrier |
| `deny` | Theo `reason`, ví dụ `PLATE_MISMATCH` → `BIEN SO KHONG` / `KHOP-CHO XU LY`; giữ barrier đóng chờ nhân viên `open` |
| `EMERGENCY` | Mở và giữ, LCD `CANH BAO CHAY!` / `MOI XE THOAT RA` (hoặc gas). Không cần quẹt thẻ |

---

## 11. Giao tiếp MQTT (topic + payload)

### 11.1. Thông số kết nối
| Mục | Giá trị |
|---|---|
| Broker | Mặc định `192.168.1.13:1883`; `.env.example` đặt TLS tắt và để trống credentials. Có thể cấu hình lại trong `.env` |
| Python client | `MqttBridge` dùng Paho MQTT, `keepalive=60`; code không truyền client ID tường minh |
| ESP32 sample client | PubSubClient; ID được tạo dạng `SmartParking-<MAC>`. Sketch không gọi `setKeepAlive()` hoặc `setBufferSize()` |
| Phân biệt client | Hai ESP cần ID riêng nếu firmware cấu hình ID cố định; sketch mẫu dùng MAC để tạo ID riêng |

> `MQTT_HOST` trong firmware là IP LAN của máy chạy broker, **không dùng `localhost`**. Nếu IP máy đổi (DHCP), cần đặt IP tĩnh hoặc sửa lại cả `.env` lẫn firmware.

### 11.2. Bảng topic

| Topic | Gửi | Nhận | Định dạng | Retained | Trạng thái so với repo |
|---|---|---|---|---|---|
| `parking/entry/rfid` | ESP làn vào | App Python | **Text** UID | Không | **[ĐÃ CÓ TRONG REPO]** App subscribe; sketch có thể cấu hình publish topic này |
| `parking/exit/rfid` | ESP làn ra | App Python | **Text** UID | Không | **[ĐÃ CÓ TRONG REPO]** App subscribe; dùng bản sketch cấu hình topic này cho làn ra |
| `parking/entry` | App Python | Website/backend | JSON | Không | **[ĐÃ CÓ TRONG REPO]** App publish sự kiện vào |
| `parking/exit` | App Python | Website/backend | JSON | Không | **[ĐÃ CÓ TRONG REPO]** App publish sự kiện ra |
| `parking/node1/control` | Website/backend | Node 1 | JSON | Không | **[CHƯA CÓ TRONG REPO]** Chưa có subscriber trong sketch mẫu |
| `parking/node2/control` | Website/backend | Node 2 | JSON | Không | **[CHƯA CÓ TRONG REPO]** Chưa có subscriber trong sketch mẫu |
| `parking/node1/status` | Node 1 | Website | Text | ✔ | **[CHƯA CÓ TRONG REPO]** |
| `parking/node2/status` | Node 2 | Website | Text | ✔ | **[CHƯA CÓ TRONG REPO]** |
| `parking/slots` | Node 1 | Website | JSON | ✔ | **[CHƯA CÓ TRONG REPO]** |
| `parking/node1/telemetry` | Node 1 | Website | JSON | Không | **[CHƯA CÓ TRONG REPO]** |
| `parking/node2/telemetry` | Node 2 | Website | JSON | Không | **[CHƯA CÓ TRONG REPO]** |
| `parking/node2/safety` | Node 2 | Website | JSON | Không | **[CHƯA CÓ TRONG REPO]** |
| `parking/alarm` | Node 2 | Node 1, Website | JSON | ✔ | **[CHƯA CÓ TRONG REPO]** |
| `parking/node1/event` | Node 1 | Website | JSON | Không | **[CHƯA CÓ TRONG REPO]** |
| `parking/node2/event` | Node 2 | Website | JSON | Không | **[CHƯA CÓ TRONG REPO]** |

Theo thiết kế ESP, Node 1 subscribe `parking/node1/control` và `parking/alarm`; Node 2 subscribe `parking/node2/control`. Sketch hiện tại trong repo không cài callback nhận MQTT và không subscribe các topic này. Python `MqttBridge` chỉ subscribe hai topic UID.

> Topic sự kiện/lệnh dự kiến của ESP đặt dưới `parking/node1/...`, `parking/node2/...` (không đặt dưới `parking/entry/...`) để website subscribe `parking/entry` không bị lẫn UID thô hay telemetry. Thiết kế không yêu cầu ESP subscribe `parking/entry`/`parking/exit` vì payload có ảnh Base64 lớn; sketch hiện tại chưa subscribe topic nào.

### 11.3. Payload

**UID từ ESP** (`parking/entry/rfid`, `parking/exit/rfid`) — text UTF-8, không JSON:
```
04A1B2C3
```

**Lệnh từ website** (`parking/node1/control`, `parking/node2/control`):
```json
{"rfid":"04A1B2C3","action":"allow","plate":"30A12345","ticket_type":"month"}
{"rfid":"04A1B2C3","action":"allow","plate":"30A12345","ticket_type":"day","fee":5000}
{"rfid":"04A1B2C3","action":"deny","reason":"PLATE_MISMATCH"}
{"action":"open"}
{"action":"close"}
{"action":"reset_emergency"}
{"action":"display","line1":"BAO TRI HE THONG","line2":"XIN LOI","duration_ms":5000}
{"action":"reboot"}
```
- Có `rfid` → là kết quả cho lượt quẹt; ESP chỉ chấp nhận khi `rfid` trùng `pendingUid` và đang ở `WAIT_RESULT`.
- Không có `rfid` → lệnh thủ công.
- `plate`, `ticket_type`, `fee` là tuỳ chọn (chỉ để hiển thị).
- Các lệnh trên là hợp đồng cho firmware/backend dự kiến; app Python và sketch ESP32 đi kèm hiện chưa trao đổi các lệnh này.
- Việc phân loại `day/month` thuộc website/backend. Payload app hiện có không chứa `ticket_type`; app tạm thời hỏi nhân viên để lưu loại vé nội bộ, chưa chuyển kết quả đó cho backend.

Mã `reason` website có thể gửi cho ESP (ESP dự kiến hiển thị theo mục 13):

| reason | Làn | Ý nghĩa |
|---|---|---|
| `NO_PLATE` | vào/ra | Không phát hiện hoặc không đọc được biển số; app hiện log lỗi, chưa gửi mã này |
| `RFID_INSIDE` | vào | Thẻ đang có vé mở (chưa ra); app hiện từ chối lượt vào và log lỗi |
| `PLATE_INSIDE` | vào | Biển số đang có vé mở; app hiện từ chối lượt vào và log lỗi |
| `NO_TICKET` | ra | Thẻ không có vé đang hoạt động; app hiện log lỗi |
| `PLATE_MISMATCH` | ra | Biển lúc ra khác biển lúc vào; chưa được app kiểm tra |
| `FULL` | vào | Website xác định bãi đầy; chưa có topic/luồng nhận quyết định này trong app |
| `EMERGENCY` | vào | Đang khẩn cấp; xử lý theo thiết kế ESP |
| `SYSTEM_ERROR` | vào/ra | Lỗi camera, publish, CSDL…; app hiện log lỗi, chưa gửi mã này |
| (khác/không có) | | ESP hiển thị `KHONG HOP LE` |

**`parking/slots`**
```json
{"S1":1,"S2":0,"S3":0,"S4":1,"S5":0,"occupied":2,"free":3,"total":5}
```

**`parking/node1/telemetry`**
```json
{"node":"node1","state":"IDLE","mode":"NORMAL","barrier":"CLOSED","lane":0,"free":3,"rssi":-58,"uptime_s":1234}
```

**`parking/node2/safety`**
```json
{"gas_raw":820,"gas_threshold":1800,"gas_ready":true,"flame_ao":3900,"flame_do":1,"alarm":false}
```

**`parking/alarm`**
```json
{"active":true,"type":"FIRE","gas_raw":850,"flame_ao":620,"flame_do":0}
```
Kết thúc: `{"active":false}`.

**`parking/node1/event`, `parking/node2/event`**
```json
{"event":"PASSED","rfid":"04A1B2C3"}
```
`event` ∈ `PASSED`, `PASS_TIMEOUT`, `FULL_REJECT`, `DENIED`, `RESULT_TIMEOUT`, `MANUAL_OPEN`, `OBSTACLE_REOPEN`.

Các payload `parking/slots`, `telemetry`, `safety`, `alarm` và `node*/event` ở trên là mẫu cho thiết kế ESP/backend; sketch hiện có chưa publish chúng.

**Payload app Python đang publish**

Xe vào (`parking/entry`):
```json
{"plate":"30A12345","rfid":"04A1B2C3","plate_image":"data:image/jpeg;base64,..."}
```

Xe ra vé ngày (`parking/exit`):
```json
{"rfid":"04A1B2C3","plate_image":"data:image/jpeg;base64,..."}
```

Xe ra vé tháng (`parking/exit`):
```json
{"plate":"30A12345","rfid":"04A1B2C3","plate_image":"data:image/jpeg;base64,..."}
```

App publish với QoS 1, không retained. Khi publish lượt vào thành công, app ghi vé active vào SQLite; khi publish lượt ra thành công, app xóa vé active. Đây là trạng thái cục bộ hiện tại, không phải phản hồi `allow/deny` từ website.

---

## 12. Đường tín hiệu khẩn cấp GPIO-to-GPIO

[ĐỀ XUẤT]

| Node 2 | Dây | Node 1 |
|---|---|---|
| GPIO16 (OUTPUT) | qua 1 kΩ nối tiếp | GPIO16 (INPUT_PULLDOWN) |
| GND | chung | GND |

- Tích cực mức cao: LOW = bình thường, HIGH = khẩn cấp.
- Node 2 mất nguồn/đứt dây → Node 1 thấy LOW → vẫn chạy bình thường (mất Node 2 được phát hiện qua LWT).
- Node 1 chỉ công nhận HIGH khi ổn định 200 ms.

---

## 13. Nội dung hiển thị LCD 16x2

### LCD1 — Làn vào
| Tình huống | Dòng 1 | Dòng 2 |
|---|---|---|
| Khởi động | `KHOI DONG...` | `NODE 1 - LAN VAO` |
| Lỗi RFID | `LOI RFID` | `KIEM TRA DAY` |
| Chờ | `BAI DO XE IOT` | `CON TRONG: 3/5` |
| Có xe, chờ thẻ | `MOI QUET THE` | `CON TRONG: 3/5` |
| Mất kết nối, có xe | `MAT KET NOI` | `LIEN HE BAO VE` |
| Quét khi không có xe | `KHONG CO XE` | `TAI LAN VAO` |
| Đang kiểm tra | `DANG KIEM TRA..` | `VUI LONG CHO` |
| Cho vào | `MOI XE VAO` | `BS:30A12345` |
| `NO_PLATE` | `KHONG DOC DUOC` | `BIEN SO XE` |
| `RFID_INSIDE` | `THE DA O TRONG` | `LIEN HE BAO VE` |
| `PLATE_INSIDE` | `XE DA O TRONG` | `LIEN HE BAO VE` |
| `FULL` / bãi đầy | `BAI DA HET CHO` | `XIN CAM ON` |
| `SYSTEM_ERROR` / timeout | `LOI HE THONG` | `LIEN HE BAO VE` |
| reason khác | `KHONG HOP LE` | `LIEN HE BAO VE` |
| Khẩn cấp | `!! KHAN CAP !!` | `CAM XE VAO` |

### LCD2 — Làn ra
| Tình huống | Dòng 1 | Dòng 2 |
|---|---|---|
| Khởi động | `KHOI DONG...` | `NODE 2 - LAN RA` |
| Chờ (MQ-6 đang làm nóng) | `BAI DO XE IOT` | `DANG LAM NONG` |
| Chờ | `BAI DO XE IOT` | `LAN RA` |
| Có xe, chờ thẻ | `MOI QUET THE` | `DE RA KHOI BAI` |
| Mất kết nối, có xe | `MAT KET NOI` | `LIEN HE BAO VE` |
| Đang kiểm tra | `DANG KIEM TRA..` | `VUI LONG CHO` |
| Cho ra (có phí) | `TAM BIET!` | `PHI: 5000 VND` |
| Cho ra (không phí) | `TAM BIET!` | `BS:30A12345` |
| `NO_PLATE` | `KHONG DOC DUOC` | `BIEN SO XE` |
| `NO_TICKET` | `THE CHUA VAO` | `LIEN HE BAO VE` |
| `PLATE_MISMATCH` | `BIEN SO KHONG` | `KHOP-CHO XU LY` |
| `SYSTEM_ERROR` / timeout | `LOI HE THONG` | `LIEN HE BAO VE` |
| Cháy | `CANH BAO CHAY!` | `MOI XE THOAT RA` |
| Rò gas | `CANH BAO RO GAS!` | `MOI XE THOAT RA` |
| Cháy + gas | `CHAY + RO GAS!` | `MOI XE THOAT RA` |
| Chờ xác nhận (nếu bật) | `!! KHAN CAP !!` | `CHO XAC NHAN` |

---

## 14. Hằng số cấu hình và thời gian

```cpp
// ---- Mạng (không đưa mật khẩu thật lên Git) ----
const char* WIFI_SSID     = "TEN_WIFI";
const char* WIFI_PASS     = "MAT_KHAU";
const char* MQTT_HOST     = "192.168.1.13";
const uint16_t MQTT_PORT  = 1883;
const char* MQTT_CLIENT   = "esp32-node1";           // node2: "esp32-node2"
const char* TOPIC_RFID    = "parking/entry/rfid";    // node2: "parking/exit/rfid"
const char* TOPIC_CONTROL = "parking/node1/control"; // node2: "parking/node2/control"

// ---- Servo ----
const int SERVO_CLOSED_DEG = 0;
const int SERVO_OPEN_DEG   = 90;
const int SERVO_STEP_DEG   = 2;
const int SERVO_STEP_MS    = 15;

// ---- Thời gian (ms) ----
const uint32_t IR_DEBOUNCE_MS     = 300;
const uint32_t SLOT_DEBOUNCE_MS   = 1000;
const uint32_t CARD_REPEAT_MS     = 3000;
const uint32_t RESULT_TIMEOUT_MS  = 10000;  // camera + YOLO/OCR + website
const uint32_t DENY_SHOW_MS       = 3000;
const uint32_t PASS_CLEAR_MS      = 2000;
const uint32_t PASS_TIMEOUT_MS    = 15000;
const uint32_t LANE_LEAVE_MS      = 2000;
const uint32_t TELEMETRY_MS       = 10000;
const uint32_t WIFI_TIMEOUT_MS    = 10000;
const uint32_t RECONNECT_MS       = 5000;
const uint32_t EMERG_LINE_MS      = 200;

// ---- An toàn (Node 2) ----
const uint32_t GAS_WARMUP_MS        = 60000;
const int      GAS_THRESHOLD        = 1800;   // hiệu chỉnh thực tế
const int      FLAME_AO_THRESHOLD   = 1500;   // hiệu chỉnh thực tế
const uint32_t SAFETY_PERIOD_MS     = 200;
const uint32_t SAFETY_PUBLISH_MS    = 2000;
const uint32_t ALARM_CONFIRM_MS     = 1000;
const uint32_t ALARM_CLEAR_MS       = 30000;
const bool     REQUIRE_MANUAL_RESET = false;  // true khi website có nút xác nhận
```

> `RESULT_TIMEOUT_MS` = 10 s là ước lượng. Sau khi chạy thử, đo thời gian thực tế từ lúc quẹt đến lúc nhận lệnh (YOLO + EasyOCR trên CPU có thể mất vài giây) rồi chỉnh lại.

---

## 15. Đối chiếu phạm vi tích hợp với repo SmartParking

Mục này ghi nhận trạng thái của repository tại thời điểm đối chiếu; không thay đổi nguyên lý hoạt động Node 1/Node 2 hoặc bảng nối chân.

| Hạng mục | Repo hiện có | Hợp đồng/thiết kế trong tài liệu |
|---|---|---|
| Nhận UID từ ESP | `MqttBridge` subscribe `parking/entry/rfid` và `parking/exit/rfid`; decode UTF-8, trim, uppercase rồi đưa `(role, rfid)` vào queue | ESP publish UID text thuần, không JSON |
| Sketch ESP32 đi kèm | `hardware/esp32_rfid_mqtt/esp32_rfid_mqtt.ino` đọc RC522 và publish một topic cấu hình được; client ID tạo từ MAC; chưa subscribe MQTT hay điều khiển barrier/cảm biến | Hai node có thể cấu hình topic UID riêng; các chức năng barrier/sensor/control trong mục 9–10 là thiết kế firmware, chưa có trong sketch mẫu |
| Xử lý xe vào | Camera vào → YOLO crop → OCR theo định dạng → kiểm tra RFID/biển số trùng → hỏi nhân viên `day/month` tạm thời → publish JSON → ghi vé active sau publish thành công | Backend là nơi chịu trách nhiệm phân loại vé. Payload hiện chưa gửi `ticket_type`; việc chuyển phần hỏi loại vé sang backend chưa được thực hiện |
| Xử lý xe ra | Tra vé theo RFID; vé ngày gửi RFID + ảnh crop, vé tháng gửi thêm biển số OCR; xóa vé active sau publish thành công | App chưa so sánh biển số ra với biển số đã lưu; không được mô tả là đã thực hiện đối chiếu biển số |
| Quyết định mở/đóng barrier | App không subscribe topic control và không phát `allow/deny`; sketch mẫu cũng không nhận lệnh | `parking/node1/control` và `parking/node2/control` là giao diện dự kiến để website/backend trả lệnh cho firmware |
| Lưu trữ | SQLite giữ các vé đang hoạt động với RFID/biển số duy nhất; vé bị xóa khi lượt ra publish thành công | Chưa có lịch sử lượt vào/ra riêng trong SQLite |
| Ảnh | App gửi crop biển số JPEG dạng data URI trong `plate_image` | Website/backend nhận ảnh qua JSON trên `parking/entry`/`parking/exit`; ESP không cần nhận payload ảnh |

**Kết luận đối chiếu**

1. Hai topic UID ESP → Python và hai topic JSON Python → website đã khớp với repo.
2. Luồng website → ESP, các topic telemetry/safety/alarm/slots/event, điều khiển barrier và cảm biến mới là thiết kế trong tài liệu; chúng chưa được triển khai trong sketch mẫu.
3. Website/backend chịu trách nhiệm phân loại loại vé. Repo hiện còn prompt tương tác để lưu `ticket_type` cục bộ; đây là khác biệt tạm thời được ghi nhận, không đổi trong lần cập nhật tài liệu này.
4. App hiện không xác minh biển số lúc ra với biển số lúc vào và không lưu lịch sử đầy đủ. Các nội dung trong tài liệu không được hiểu là những khả năng đã có sẵn trong repo.

---

