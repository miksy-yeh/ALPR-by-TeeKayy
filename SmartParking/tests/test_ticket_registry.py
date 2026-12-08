import tempfile
import unittest
from pathlib import Path

from core.ticket_registry import TicketRegistry


class TicketRegistryTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.registry = TicketRegistry(
            Path(self.temp_dir.name) / "data" / "tickets.sqlite3"
        )

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_registered_ticket_is_normalized_and_persistent(self):
        self.registry.register("04a1b2c3", "30a12345", "month")

        reopened = TicketRegistry(self.registry.database_path)
        ticket = reopened.find_by_rfid("04A1B2C3")

        self.assertIsNotNone(ticket)
        self.assertEqual(ticket.plate, "30A12345")
        self.assertEqual(ticket.ticket_type, "month")

    def test_active_identifiers_cannot_be_registered_twice(self):
        self.registry.register("04A1B2C3", "30A12345", "day")

        with self.assertRaisesRegex(ValueError, "đã có vé"):
            self.registry.register("04A1B2C3", "30A54321", "month")

    def test_remove_closes_ticket(self):
        ticket = self.registry.register("04A1B2C3", "30A12345", "day")

        self.registry.remove(ticket.ticket_id)

        self.assertIsNone(self.registry.find_by_rfid("04A1B2C3"))


if __name__ == "__main__":
    unittest.main()
