"""Phát hiện và cắt các vùng biển số bằng model YOLO được cung cấp."""

from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class PlateDetection:
    bbox: tuple[int, int, int, int]
    confidence: float
    crop: Any


class LicensePlateDetector:
    def __init__(
        self,
        model_path: str | Path | None,
        confidence: float = 0.25,
        model: Any | None = None,
        config_path: str | Path | None = None,
    ) -> None:
        if not 0 <= confidence <= 1:
            raise ValueError("Ngưỡng confidence phải nằm trong khoảng 0 đến 1.")
        self.confidence = confidence
        path = Path(model_path).expanduser() if model_path is not None else None
        self._backend = (
            "darknet"
            if path is not None and path.suffix.lower() == ".weights"
            else "ultralytics"
        )

        if model is not None:
            self._model = model
            return
        if path is None:
            raise ValueError(
                "Chưa cấu hình YOLO_MODEL_PATH. Hãy cung cấp trọng số YOLO "
                "đã huấn luyện phát hiện biển số."
            )
        if not path.is_file():
            raise FileNotFoundError(
                f"Không tìm thấy trọng số YOLO tại {path}."
            )

        if self._backend == "darknet":
            if config_path is None:
                raise ValueError(
                    "Model Darknet .weights cần thêm YOLO_CONFIG_PATH trỏ tới file .cfg."
                )
            config = Path(config_path).expanduser()
            if not config.is_file():
                raise FileNotFoundError(f"Không tìm thấy cấu hình Darknet: {config}")
            try:
                import cv2
            except ImportError as exc:
                raise RuntimeError(
                    "Thiếu OpenCV. Cài đặt bằng: pip install opencv-python-headless"
                ) from exc
            self._cv2 = cv2
            self._model = cv2.dnn.readNetFromDarknet(str(config), str(path))
            return

        try:
            from ultralytics import YOLO
        except ImportError as exc:
            raise RuntimeError(
                "Thiếu Ultralytics. Cài đặt bằng: pip install ultralytics"
            ) from exc
        self._model = YOLO(str(path))

    def detect(self, frame: Any) -> list[PlateDetection]:
        if frame is None or not hasattr(frame, "shape") or len(frame.shape) < 2:
            raise ValueError("Frame đầu vào không hợp lệ hoặc không có dữ liệu ảnh.")

        if self._backend == "darknet":
            return self._detect_darknet(frame)
        return self._detect_ultralytics(frame)

    def _detect_ultralytics(self, frame: Any) -> list[PlateDetection]:
        height, width = frame.shape[:2]
        predictions = self._model.predict(
            source=frame,
            conf=self.confidence,
            verbose=False,
        )
        detections: list[PlateDetection] = []
        for prediction in predictions:
            boxes = getattr(prediction, "boxes", None)
            if boxes is None:
                continue
            coordinates = boxes.xyxy.tolist()
            scores = boxes.conf.tolist()
            for coordinate, score in zip(coordinates, scores):
                x1, y1, x2, y2 = (int(value) for value in coordinate)
                x1 = max(0, min(width, x1))
                x2 = max(0, min(width, x2))
                y1 = max(0, min(height, y1))
                y2 = max(0, min(height, y2))
                confidence = float(score)
                if x2 <= x1 or y2 <= y1 or confidence < self.confidence:
                    continue
                detections.append(self._make_detection(
                    frame,
                    (x1, y1, x2, y2),
                    confidence,
                    width,
                    height,
                ))
        return detections

    def _detect_darknet(self, frame: Any) -> list[PlateDetection]:
        height, width = frame.shape[:2]
        blob = self._cv2.dnn.blobFromImage(
            frame,
            scalefactor=1 / 255.0,
            size=(416, 416),
            swapRB=True,
            crop=False,
        )
        self._model.setInput(blob)
        layer_names = self._model.getLayerNames()
        unconnected_layers = self._model.getUnconnectedOutLayers()
        if hasattr(unconnected_layers, "flatten"):
            unconnected_layers = unconnected_layers.flatten()
        output_names = [layer_names[int(index) - 1] for index in unconnected_layers]
        outputs = self._model.forward(output_names)

        boxes: list[list[int]] = []
        scores: list[float] = []
        for output in outputs:
            for prediction in output:
                class_scores = prediction[5:]
                if len(class_scores) == 0:
                    continue
                confidence = float(prediction[4]) * float(max(class_scores))
                if confidence < self.confidence:
                    continue

                center_x = float(prediction[0]) * width
                center_y = float(prediction[1]) * height
                box_width = float(prediction[2]) * width
                box_height = float(prediction[3]) * height
                x = int(round(center_x - box_width / 2))
                y = int(round(center_y - box_height / 2))
                boxes.append(
                    [x, y, int(round(box_width)), int(round(box_height))]
                )
                scores.append(confidence)

        if not boxes:
            return []
        selected = self._cv2.dnn.NMSBoxes(
            boxes,
            scores,
            self.confidence,
            0.4,
        )
        if selected is None:
            return []
        if hasattr(selected, "flatten"):
            selected = selected.flatten()
        elif isinstance(selected, (int, float)):
            selected = [selected]

        detections = []
        for index in selected:
            x, y, box_width, box_height = boxes[int(index)]
            detections.append(
                self._make_detection(
                    frame,
                    (x, y, x + box_width, y + box_height),
                    scores[int(index)],
                    width,
                    height,
                )
            )
        return detections

    @staticmethod
    def _make_detection(
        frame: Any,
        bbox: tuple[int, int, int, int],
        confidence: float,
        width: int,
        height: int,
    ) -> PlateDetection:
        x1, y1, x2, y2 = bbox
        x1 = max(0, min(width, x1))
        x2 = max(0, min(width, x2))
        y1 = max(0, min(height, y1))
        y2 = max(0, min(height, y2))
        if x2 <= x1 or y2 <= y1:
            raise ValueError("YOLO trả về vùng biển số có kích thước không hợp lệ.")
        return PlateDetection(
            bbox=(x1, y1, x2, y2),
            confidence=confidence,
            crop=frame[y1:y2, x1:x2],
        )

    def detect_file(self, image_path: str | Path) -> list[PlateDetection]:
        path = Path(image_path).expanduser()
        if not path.is_file():
            raise FileNotFoundError(f"Không tìm thấy ảnh đầu vào: {path}")
        try:
            import cv2
        except ImportError as exc:
            raise RuntimeError(
                "Thiếu OpenCV. Cài đặt bằng: pip install opencv-python-headless"
            ) from exc

        frame = cv2.imread(str(path))
        if frame is None:
            raise ValueError(f"OpenCV không đọc được ảnh: {path}")
        return self.detect(frame)
