import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import Mock, patch

from core.parking_flow import ParkingFlow
from core.ticket_registry import TicketRegistry


class ParkingFlowTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.registry = TicketRegistry(Path(self.temp_dir.name) / "tickets.sqlite3")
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
            registry=self.registry,
            detector=self.detector,
            ocr=self.ocr,
            entry_camera=self.entry_camera,
            exit_camera=self.exit_camera,
            publish=self.publish,
            entry_topic="parking/entry",
            exit_topic="parking/exit",
            select_ticket_type=lambda: "month",
            image_encoder=lambda _image: "data:image/jpeg;base64,dGVzdA==",
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_entry_publishes_plate_and_rfid_and_records_ticket_type(self):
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
        ticket = self.registry.find_by_rfid("04A1B2C3")
        self.assertEqual(ticket.ticket_type, "month")

    def test_month_exit_publishes_plate_and_closes_ticket(self):
        self.registry.register("04A1B2C3", "30A12345", "month")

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
        self.assertIsNone(self.registry.find_by_rfid("04A1B2C3"))

    def test_day_exit_publishes_rfid_and_cropped_plate_image(self):
        self.registry.register("04A1B2C3", "30A12345", "day")

        payload = self.flow.process_exit("04A1B2C3")

        self.assertEqual(
            payload,
            {
                "rfid": "04A1B2C3",
                "plate_image": "data:image/jpeg;base64,dGVzdA==",
            },
        )
        self.publish.assert_called_once_with(
            "parking/exit",
            '{"rfid": "04A1B2C3", "plate_image": "data:image/jpeg;base64,dGVzdA=="}',
        )
        self.exit_camera.read.assert_called_once_with()
        self.detector.detect.assert_called_once_with("exit-frame")
        self.ocr.read.assert_not_called()

    def test_unrecognized_plate_does_not_publish_entry(self):
        self.ocr.read.return_value = SimpleNamespace(
            plate="",
            format_valid=False,
        )

        with self.assertRaisesRegex(LookupError, "Không nhận diện"):
            self.flow.process_entry("04A1B2C3")

        self.publish.assert_not_called()
        self.assertIsNone(self.registry.find_by_rfid("04A1B2C3"))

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

    def test_failed_entry_publish_does_not_create_active_ticket(self):
        self.publish.side_effect = TimeoutError("broker unavailable")

        with self.assertRaisesRegex(TimeoutError, "broker unavailable"):
            self.flow.process_entry("04A1B2C3")

        self.assertIsNone(self.registry.find_by_rfid("04A1B2C3"))

    def test_duplicate_entry_is_rejected_before_ticket_selection(self):
        self.registry.register("04A1B2C3", "30A12345", "day")
        select_ticket_type = Mock(return_value="month")
        self.flow.select_ticket_type = select_ticket_type

        with self.assertRaisesRegex(ValueError, "đã có vé"):
            self.flow.process_entry("04A1B2C3")

        select_ticket_type.assert_not_called()
        self.publish.assert_not_called()


if __name__ == "__main__":
    unittest.main()
