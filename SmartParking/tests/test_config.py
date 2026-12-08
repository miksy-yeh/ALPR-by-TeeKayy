import os
import unittest
from unittest.mock import patch

from config import load_config


class CameraConfigTests(unittest.TestCase):
    def test_entry_and_exit_sources_are_loaded_independently(self):
        with patch.dict(
            os.environ,
            {
                "CAMERA_SOURCE": "",
                "CAMERA_ENTRY_SOURCE": "2",
                "CAMERA_EXIT_SOURCE": "1",
            },
            clear=False,
        ):
            settings = load_config()

        self.assertEqual(settings.camera_entry_source, "2")
        self.assertEqual(settings.camera_exit_source, "1")

    def test_legacy_camera_source_remains_entry_fallback(self):
        with patch.dict(
            os.environ,
            {
                "CAMERA_SOURCE": "0",
                "CAMERA_ENTRY_SOURCE": "",
                "CAMERA_EXIT_SOURCE": "",
            },
            clear=False,
        ):
            settings = load_config()

        self.assertEqual(settings.camera_entry_source, "0")
        self.assertIsNone(settings.camera_exit_source)

    def test_mqtt_defaults_match_the_local_broker_and_topics(self):
        with patch.dict(
            os.environ,
            {
                "MQTT_BROKER_HOST": "",
                "MQTT_BROKER_PORT": "",
                "MQTT_TLS": "",
                "MQTT_ENTRY_TOPIC": "",
                "MQTT_EXIT_TOPIC": "",
                "MQTT_DEVICE_ENTRY_TOPIC": "",
                "MQTT_DEVICE_EXIT_TOPIC": "",
            },
            clear=False,
        ):
            settings = load_config()

        self.assertEqual(settings.mqtt_broker_host, "192.168.1.13")
        self.assertEqual(settings.mqtt_broker_port, 1883)
        self.assertFalse(settings.mqtt_tls)
        self.assertEqual(settings.mqtt_entry_topic, "parking/entry")
        self.assertEqual(settings.mqtt_exit_topic, "parking/exit")
        self.assertEqual(
            settings.mqtt_device_entry_topic,
            "parking/entry/rfid",
        )
        self.assertEqual(
            settings.mqtt_device_exit_topic,
            "parking/exit/rfid",
        )


if __name__ == "__main__":
    unittest.main()
