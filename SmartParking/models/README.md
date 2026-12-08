# License-plate detection model

Model YOLOv3-tiny Darknet được lấy từ repository mà người dùng xác nhận có
quyền sử dụng:

- `yolov3-tiny_15000.weights`: trọng số phát hiện biển số.
- `yolov3-tiny.cfg`: cấu hình mạng Darknet.
- `yolo.names`: tên lớp `NUMBER PLATE`.

Nguồn: https://github.com/buiquangmanhhp1999/License-Plate-Recognition
(revision `a96e8adab2e50e9ad8395e1c31d76400187b4c18`).

Trong SmartParking, OpenCV DNN dùng model để phát hiện/cắt vùng biển số; EasyOCR
tiếp tục đảm nhiệm nhận dạng ký tự. Bộ CNN `.h5` của repo không được nạp trong
pipeline này, nhằm tránh thêm TensorFlow và các phụ thuộc huấn luyện cũ.
