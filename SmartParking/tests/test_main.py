from pathlib import Path
import unittest
from types import SimpleNamespace
from unittest.mock import patch

import main


class MainTests(unittest.TestCase):
    def test_rejects_same_camera_source_for_both_gates(self):
        settings = SimpleNamespace(
            camera_entry_source="1",
            camera_exit_source=1,
            yolo_model_path=Path("model.weights"),
            yolo_config_path=Path("model.cfg"),
            mqtt_broker_port=1883,
            mqtt_entry_topic="parking/entry",
            mqtt_exit_topic="parking/exit",
            mqtt_device_entry_topic="parking/entry/rfid",
            mqtt_device_exit_topic="parking/exit/rfid",
        )

        with patch("main.load_config", return_value=settings):
            with self.assertRaisesRegex(ValueError, "hai camera khác nhau"):
                main.main()


if __name__ == "__main__":
    unittest.main()
