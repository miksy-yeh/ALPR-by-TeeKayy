import unittest
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.parking_flow import ParkingFlow


class ParkingFlowTests(unittest.TestCase):
    def setUp(self):
        self.entry_camera = Mock()
        self.entry_camera.read.return_value = "entry-frame"
        self.exit_camera = Mock()
        self.exit_camera.read.return_value = "exit-frame"
        self.detector = Mock()
        self.detector.detect.return_value = [
            SimpleNamespace(confidence=0.9, crop="plate-crop")
        ]
        self.ocr = Mock()
        self.ocr.read.return_value = SimpleNamespace(
            plate="30A12345",
            format_valid=True,
        )
        self.publish = Mock()
        self.flow = ParkingFlow(
            detector=self.detector,
            ocr=self.ocr,
            entry_camera=self.entry_camera,
            exit_camera=self.exit_camera,
            publish=self.publish,
            entry_topic="parking/entry",
            exit_topic="parking/exit",
            image_encoder=lambda _image: "data:image/jpeg;base64,dGVzdA==",
        )

    def test_entry_publishes_plate_and_rfid_without_prompting_for_ticket_type(self):
        with self.assertLogs("core.parking_flow", level="INFO") as logs:
            payload = self.flow.process_entry("04a1b2c3")

        self.assertEqual(
            payload,
            {
                "plate": "30A12345",
                "rfid": "04A1B2C3",
                "plate_image": "data:image/jpeg;base64,dGVzdA==",
            },
        )
        self.entry_camera.read.assert_called_once_with()
        self.exit_camera.read.assert_not_called()
        self.detector.detect.assert_called_once_with("entry-frame")
        self.publish.assert_called_once_with(
            "parking/entry",
            '{"plate": "30A12345", "rfid": "04A1B2C3", "plate_image": "data:image/jpeg;base64,dGVzdA=="}',
        )
        self.assertTrue(
            any("Đã chụp ảnh và nhận diện được biển số: 30A12345" in line
                for line in logs.output)
        )
        self.assertTrue(
            any(
                "Đã gửi gói MQTT lên broker" in line
                and "UID=04A1B2C3" in line
                and "biển số=30A12345" in line
                for line in logs.output
            )
        )

    def test_exit_publishes_plate_and_rfid_without_local_ticket_state(self):
        payload = self.flow.process_exit("04A1B2C3")

        self.assertEqual(
            payload,
            {
                "plate": "30A12345",
                "rfid": "04A1B2C3",
                "plate_image": "data:image/jpeg;base64,dGVzdA==",
            },
        )
        self.entry_camera.read.assert_not_called()
        self.exit_camera.read.assert_called_once_with()
        self.detector.detect.assert_called_once_with("exit-frame")
        self.publish.assert_called_once_with(
            "parking/exit",
            '{"plate": "30A12345", "rfid": "04A1B2C3", "plate_image": "data:image/jpeg;base64,dGVzdA=="}',
        )
        self.ocr.read.assert_called_once_with("plate-crop")

    def test_repeated_rfid_is_forwarded_to_backend(self):
        self.flow.process_entry("04A1B2C3")
        self.flow.process_entry("04A1B2C3")

        self.assertEqual(self.publish.call_count, 2)

    def test_unrecognized_plate_does_not_publish_entry(self):
        self.ocr.read.return_value = SimpleNamespace(
            plate="",
            format_valid=False,
        )

        with self.assertRaisesRegex(LookupError, "Không nhận diện"):
            self.flow.process_entry("04A1B2C3")

        self.publish.assert_not_called()

    def test_jpeg_crop_is_encoded_as_a_data_uri(self):
        image_buffer = Mock()
        image_buffer.tobytes.return_value = b"jpeg"
        cv2_module = SimpleNamespace(
            imencode=Mock(return_value=(True, image_buffer))
        )

        with patch.dict("sys.modules", {"cv2": cv2_module}):
            image_data = ParkingFlow._encode_plate_image("cropped-plate")

        self.assertEqual(image_data, "data:image/jpeg;base64,anBlZw==")
        cv2_module.imencode.assert_called_once_with(".jpg", "cropped-plate")

    def test_failed_entry_publish_raises_error(self):
        self.publish.side_effect = TimeoutError("broker unavailable")

        with self.assertRaisesRegex(TimeoutError, "broker unavailable"):
            self.flow.process_entry("04A1B2C3")

        self.publish.assert_called_once()


if __name__ == "__main__":
    unittest.main()
