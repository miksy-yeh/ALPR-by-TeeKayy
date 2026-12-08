"""Đọc frame từ webcam, video hoặc camera IP."""

from collections.abc import Callable
from threading import RLock
from typing import Any


class Camera:
    def __init__(
        self,
        source: str | int,
        capture_factory: Callable[[str | int], Any] | None = None,
    ) -> None:
        self.source = self._normalize_source(source)
        self._capture_factory = capture_factory
        self._capture: Any | None = None
        self._lock = RLock()

    @staticmethod
    def _normalize_source(source: str | int) -> str | int:
        if isinstance(source, bool):
            raise ValueError("Nguồn camera không hợp lệ.")
        if isinstance(source, int):
            if source < 0:
                raise ValueError("Chỉ số webcam không được âm.")
            return source
        value = source.strip()
        if not value:
            raise ValueError("Nguồn camera không được để trống.")
        if value.isdecimal():
            return int(value)
        return value

    def open(self) -> None:
        with self._lock:
            if self._capture is not None and self._capture.isOpened():
                return

            factory = self._capture_factory
            if factory is None:
                try:
                    import cv2
                except ImportError as exc:
                    raise RuntimeError(
                        "Thiếu OpenCV. Cài đặt bằng: pip install opencv-python"
                    ) from exc
                factory = cv2.VideoCapture

            self._capture = factory(self.source)
            if not self._capture.isOpened():
                self.release()
                raise RuntimeError(
                    f"Không mở được nguồn camera/video: {self.source!r}. "
                    "Hãy kiểm tra chỉ số webcam, đường dẫn file hoặc URL camera."
                )

    def read(self) -> Any | None:
        with self._lock:
            if self._capture is None or not self._capture.isOpened():
                raise RuntimeError("Camera chưa được mở. Hãy gọi open() trước.")
            success, frame = self._capture.read()
            return frame if success else None

    def release(self) -> None:
        with self._lock:
            if self._capture is not None:
                self._capture.release()
                self._capture = None

    def __enter__(self) -> "Camera":
        self.open()
        return self

    def __exit__(self, exc_type: Any, exc_value: Any, traceback: Any) -> None:
        self.release()
