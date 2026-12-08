"""Nhận dạng và chuẩn hóa ký tự biển số bằng EasyOCR."""

from dataclasses import dataclass
import re
from collections.abc import Sequence
from typing import Any


@dataclass(frozen=True)
class OCRResult:
    plate: str
    confidence: float
    raw_text: str = ""
    format_valid: bool = False


class PlateOCR:
    _OCR_TO_DIGIT = {
        "O": "0",
        "Q": "0",
        "D": "0",
        "I": "1",
        "L": "1",
        "Z": "2",
        "S": "5",
        "B": "8",
        "G": "6",
        "T": "7",
    }
    _OCR_TO_LETTER = {
        "0": "O",
        "1": "I",
        "2": "Z",
        "3": "E",
        "4": "A",
        "5": "S",
        "6": "G",
        "7": "T",
        "8": "B",
        "9": "G",
    }

    def __init__(
        self,
        languages: Sequence[str] = ("en",),
        gpu: bool = False,
        reader: Any | None = None,
    ) -> None:
        if not languages:
            raise ValueError("Phải cấu hình ít nhất một ngôn ngữ OCR.")
        self.languages = tuple(languages)
        self._uses_default_reader = reader is None
        if reader is not None:
            self._reader = reader
            return
        try:
            import easyocr
        except ImportError as exc:
            raise RuntimeError(
                "Thiếu EasyOCR. Cài đặt bằng: pip install easyocr"
            ) from exc
        self._reader = easyocr.Reader(
            list(self.languages),
            gpu=gpu,
            verbose=False,
        )

    @staticmethod
    def normalize(text: str) -> str:
        """Chỉ giữ chữ và số; không xác nhận biển số hợp lệ về nghiệp vụ."""
        return re.sub(r"[^A-Z0-9]", "", text.upper())

    def read(self, plate_image: Any) -> OCRResult:
        if plate_image is None or getattr(plate_image, "size", 0) == 0:
            raise ValueError("Ảnh biển số đầu vào không hợp lệ hoặc rỗng.")

        images = [plate_image]
        if self._uses_default_reader and hasattr(plate_image, "dtype"):
            import cv2

            height, width = plate_image.shape[:2]
            if height < 180:
                images.append(
                    cv2.resize(
                        plate_image,
                        None,
                        fx=3,
                        fy=3,
                        interpolation=cv2.INTER_CUBIC,
                    )
                )

        results = [
            result
            for image in images
            if (result := self._read_candidate(image)) is not None
        ]
        if not results:
            return OCRResult(plate="", confidence=0.0, raw_text="")

        format_matches = [result for result in results if result.format_valid]
        return max(
            format_matches or results,
            key=lambda result: result.confidence,
        )

    def _read_candidate(self, image: Any) -> OCRResult | None:
        rows = self._reader.readtext(
            image,
            detail=1,
            paragraph=False,
        )
        recognized: list[tuple[str, float]] = []
        for row in rows:
            if len(row) < 3:
                continue
            text = self.normalize(str(row[1]))
            if text:
                recognized.append((text, float(row[2])))
        if not recognized:
            return None

        raw_text = "".join(text for text, _ in recognized)
        plate, format_valid = self.apply_vietnamese_format(
            [text for text, _ in recognized]
        )
        confidence = sum(score for _, score in recognized) / len(recognized)
        return OCRResult(
            plate=plate,
            confidence=confidence,
            raw_text=raw_text,
            format_valid=format_valid,
        )

    @classmethod
    def apply_vietnamese_format(cls, rows: Sequence[str]) -> tuple[str, bool]:
        """Correct common OCR confusions using the configured plate pattern."""
        raw_text = "".join(cls.normalize(row) for row in rows)
        if not raw_text:
            return "", False

        candidate_rows = [cls.normalize(row) for row in rows]
        if candidate_rows and re.fullmatch(r"\d{2}\d[A-Z]\d*", candidate_rows[0]):
            candidate_rows[0] = candidate_rows[0][:2] + candidate_rows[0][3:]
        elif candidate_rows and re.fullmatch(
            r"\d{2}[A-Z]{2}\d{1,2}",
            candidate_rows[0],
        ):
            candidate_rows[0] = candidate_rows[0][:2] + candidate_rows[0][3:]
        characters = list("".join(candidate_rows))
        if len(characters) < 4:
            return raw_text, False

        for index in (0, 1):
            characters[index] = cls._OCR_TO_DIGIT.get(
                characters[index],
                characters[index],
            )
        characters[2] = cls._OCR_TO_LETTER.get(
            characters[2],
            characters[2],
        )
        for index in range(3, len(characters)):
            characters[index] = cls._OCR_TO_DIGIT.get(
                characters[index],
                characters[index],
            )

        candidate = "".join(characters)
        if re.fullmatch(r"\d{2}[A-Z]\d{1,6}", candidate):
            return candidate, True
        return "", False
