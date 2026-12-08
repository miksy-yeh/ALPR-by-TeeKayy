import unittest
from types import SimpleNamespace
from unittest.mock import Mock

from vision.camera import Camera
from vision.license_plate import LicensePlateDetector
from vision.ocr import PlateOCR


class FakeFrame:
    def __init__(self, height=10, width=12):
        self.shape = (height, width, 3)
        self.size = height * width * 3

    def __getitem__(self, key):
        return key


class FakeBoxes:
    def __init__(self, coordinates, scores):
        self.xyxy = Mock()
        self.xyxy.tolist.return_value = coordinates
        self.conf = Mock()
        self.conf.tolist.return_value = scores


class FakeDarknet:
    def __init__(self):
        self.input = None

    def setInput(self, blob):
        self.input = blob

    def getLayerNames(self):
        return ["hidden", "output"]

    def getUnconnectedOutLayers(self):
        return [2]

    def forward(self, output_names):
        self.output_names = output_names
        return [[[0.5, 0.5, 0.5, 0.3, 0.9, 0.8]]]


class VisionModuleTests(unittest.TestCase):
    def test_detector_returns_multiple_clipped_crops(self):
        frame = FakeFrame()
        model = Mock()
        model.predict.return_value = [
            Mock(
                boxes=FakeBoxes(
                    coordinates=[[-2, 1, 5, 8], [6, 2, 20, 12]],
                    scores=[0.8, 0.9],
                )
            )
        ]
        detector = LicensePlateDetector(
            model_path=None,
            confidence=0.5,
            model=model,
        )

        found = detector.detect(frame)

        self.assertEqual(len(found), 2)
        self.assertEqual(found[0].bbox, (0, 1, 5, 8))
        self.assertEqual(found[0].crop, (slice(1, 8), slice(0, 5)))
        self.assertEqual(found[1].bbox, (6, 2, 12, 10))
        model.predict.assert_called_once_with(
            source=frame,
            conf=0.5,
            verbose=False,
        )

    def test_darknet_detector_returns_plate_region_and_combined_confidence(self):
        frame = FakeFrame()
        model = FakeDarknet()
        dnn = SimpleNamespace(
            blobFromImage=Mock(return_value="blob"),
            NMSBoxes=Mock(return_value=[0]),
        )
        detector = LicensePlateDetector(
            model_path="plate.weights",
            confidence=0.25,
            model=model,
        )
        detector._cv2 = SimpleNamespace(dnn=dnn)

        found = detector.detect(frame)

        self.assertEqual(len(found), 1)
        self.assertEqual(found[0].bbox, (3, 4, 9, 7))
        self.assertAlmostEqual(found[0].confidence, 0.72)
        self.assertEqual(found[0].crop, (slice(4, 7), slice(3, 9)))
        self.assertEqual(model.input, "blob")
        self.assertEqual(model.output_names, ["output"])
        dnn.blobFromImage.assert_called_once()

    def test_detector_requires_real_model_path(self):
        with self.assertRaisesRegex(ValueError, "YOLO_MODEL_PATH"):
            LicensePlateDetector(model_path=None)
        with self.assertRaises(FileNotFoundError):
            LicensePlateDetector(model_path="missing-plate-model.pt")

    def test_ocr_normalizes_text_and_averages_confidence(self):
        reader = Mock()
        reader.readtext.return_value = [
            (None, "99 A-123.45", 0.8),
            (None, " ", 0.1),
            (None, "6", 1.0),
        ]
        ocr = PlateOCR(reader=reader)
        frame = FakeFrame()

        result = ocr.read(frame)

        self.assertEqual(result.plate, "99A123456")
        self.assertEqual(result.raw_text, "99A123456")
        self.assertTrue(result.format_valid)
        self.assertAlmostEqual(result.confidence, 0.9)
        self.assertEqual(ocr.normalize("  ab-01 đ "), "AB01")
        reader.readtext.assert_called_once_with(
            frame,
            detail=1,
            paragraph=False,
        )

    def test_ocr_returns_empty_result_without_claiming_validity(self):
        reader = Mock()
        reader.readtext.return_value = [(None, "---", 0.99)]
        result = PlateOCR(reader=reader).read(FakeFrame())
        self.assertEqual(result.plate, "")
        self.assertEqual(result.confidence, 0.0)

    def test_ocr_corrects_format_confusions_without_losing_raw_text(self):
        reader = Mock()
        reader.readtext.return_value = [
            (None, "594T1", 0.4),
            (None, "46101", 0.9),
        ]

        result = PlateOCR(reader=reader).read(FakeFrame())

        self.assertEqual(result.raw_text, "594T146101")
        self.assertEqual(result.plate, "59T146101")
        self.assertTrue(result.format_valid)
        self.assertAlmostEqual(result.confidence, 0.65)

    def test_ocr_uses_plate_format_to_remove_spurious_letter_and_limit_digits(self):
        corrected, is_valid = PlateOCR.apply_vietnamese_format(
            ["29PE1", "45678"]
        )
        self.assertEqual(corrected, "29E145678")
        self.assertTrue(is_valid)

        unchanged, is_valid = PlateOCR.apply_vietnamese_format(
            ["59T1234567"]
        )
        self.assertEqual(unchanged, "")
        self.assertFalse(is_valid)

    def test_ocr_marks_unmatched_text_as_unverified(self):
        reader = Mock()
        reader.readtext.return_value = [(None, "IMERCOOLER", 0.9)]

        result = PlateOCR(reader=reader).read(FakeFrame())

        self.assertEqual(result.plate, "")
        self.assertEqual(result.raw_text, "IMERCOOLER")
        self.assertFalse(result.format_valid)

    def test_camera_opens_reads_and_releases(self):
        capture = Mock()
        capture.isOpened.return_value = True
        capture.read.return_value = (True, "frame")
        factory = Mock(return_value=capture)
        camera = Camera("0", capture_factory=factory)

        camera.open()
        self.assertEqual(camera.source, 0)
        self.assertEqual(camera.read(), "frame")
        camera.release()

        factory.assert_called_once_with(0)
        capture.release.assert_called_once_with()

    def test_camera_reports_open_failure_and_invalid_sources(self):
        capture = Mock()
        capture.isOpened.return_value = False
        camera = Camera("video.mp4", capture_factory=Mock(return_value=capture))
        with self.assertRaisesRegex(RuntimeError, "Không mở được"):
            camera.open()
        capture.release.assert_called_once_with()

        with self.assertRaises(ValueError):
            Camera(" ")
        with self.assertRaises(ValueError):
            Camera(-1)


if __name__ == "__main__":
    unittest.main()
