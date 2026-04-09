import tempfile
import unittest
from pathlib import Path

from app.storage import ReminderStore


class ReminderStoreTests(unittest.TestCase):
    def test_add_and_list_reminders(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            reminder_path = Path(tmp_dir) / "reminders.json"
            store = ReminderStore(reminder_path)

            first = store.add("buy milk")
            second = store.add("call team")
            reminders = store.list()

            self.assertEqual(first.id, 1)
            self.assertEqual(second.id, 2)
            self.assertEqual(len(reminders), 2)
            self.assertEqual(reminders[0].text, "buy milk")

    def test_empty_reminder_raises(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            reminder_path = Path(tmp_dir) / "reminders.json"
            store = ReminderStore(reminder_path)

            with self.assertRaises(ValueError):
                store.add("   ")


if __name__ == "__main__":
    unittest.main()
