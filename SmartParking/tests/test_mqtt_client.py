import unittest
from queue import Queue
from types import SimpleNamespace

from communication.mqtt_client import MqttBridge


class FakeClient:
    def __init__(self):
        self.subscriptions = None
        self.published = []

    def connect(self, host, port, keepalive):
        self.connection = (host, port, keepalive)

    def loop_start(self):
        pass

    def username_pw_set(self, username, password):
        self.credentials = (username, password)

    def tls_set(self):
        self.tls_enabled = True

    def subscribe(self, topics):
        self.subscriptions = topics
        return (0, 1)

    def publish(self, topic, payload, qos, retain):
        self.published.append((topic, payload, qos, retain))
        return SimpleNamespace(
            rc=0,
            wait_for_publish=lambda timeout: None,
            is_published=lambda: True,
        )

    def disconnect(self):
        pass

    def loop_stop(self):
        pass


class MqttBridgeTests(unittest.TestCase):
    def setUp(self):
        self.client = FakeClient()
        self.events = Queue()
        self.bridge = MqttBridge(
            host="192.168.1.7",
            port=1883,
            username=None,
            password=None,
            tls=False,
            entry_device_topic="parking/entry/rfid",
            exit_device_topic="parking/exit/rfid",
            events=self.events,
            client_factory=lambda: self.client,
        )
        self.bridge.start()

    def tearDown(self):
        self.bridge.stop()

    def test_subscribes_to_both_esp_topics_when_connected(self):
        self.client.on_connect(
            self.client,
            None,
            None,
            SimpleNamespace(value=0),
        )

        self.assertEqual(
            self.client.subscriptions,
            [
                ("parking/entry/rfid", 1),
                ("parking/exit/rfid", 1),
            ],
        )

    def test_incoming_uid_is_normalized_and_queued_with_gate_role(self):
        with self.assertLogs("communication.mqtt_client", level="INFO") as logs:
            self.client.on_message(
                self.client,
                None,
                SimpleNamespace(
                    topic="parking/entry/rfid",
                    payload=b" 04a1b2c3\r\n",
                ),
            )

        self.assertEqual(self.events.get_nowait(), ("entry", "04A1B2C3"))
        self.assertIn("Đã nhận UID 04A1B2C3", logs.output[0])

    def test_exit_esp_topic_is_queued_as_exit(self):
        self.client.on_message(
            self.client,
            None,
            SimpleNamespace(
                topic="parking/exit/rfid",
                payload=b"04A1B2C3",
            ),
        )

        self.assertEqual(self.events.get_nowait(), ("exit", "04A1B2C3"))

    def test_empty_uid_is_not_queued(self):
        self.client.on_message(
            self.client,
            None,
            SimpleNamespace(
                topic="parking/exit/rfid",
                payload=b" \r\n",
            ),
        )

        self.assertTrue(self.events.empty())


if __name__ == "__main__":
    unittest.main()
