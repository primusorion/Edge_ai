import tempfile
import unittest
from pathlib import Path

from app.actions import AssistantActions
from app.gpio import GPIOController
from app.intent_engine import Intent
from app.storage import ReminderStore


class FakeAutomation:
    def __init__(self) -> None:
        self.last_open_request = ""
        self.created_files = []

    def list_available_drives(self):
        return ["C:", "D:"]

    def create_file_on_drive(self, drive: str, filename: str):
        file_path = f"{drive}:/EdgeAssistant/{filename}.txt"
        self.created_files.append(file_path)
        return True, file_path

    def open_application(self, app_name: str):
        self.last_open_request = app_name
        return True, f"Opening {app_name}."

    def get_network_snapshot(self):
        return {
            "hostname": "edge-box",
            "private_ipv4": ["192.168.1.22"],
            "known_hosts": ["192.168.1.1", "192.168.1.30"],
        }

    def list_files_on_drive(self, drive: str, relative_path: str = "", limit: int = 12):
        if relative_path:
            return True, (
                f"I found 2 items in {drive}:/{relative_path}. "
                "Showing 2: inside.txt, nested/."
            )
        return True, f"I found 3 items in drive {drive}: root. Showing 3: one.txt, two.txt, data/."


class AssistantActionsTests(unittest.TestCase):
    def test_gpio_action_updates_state(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio)

            result = actions.run(Intent(name="led_on"))

            self.assertEqual(result.intent, "led_on")
            self.assertTrue(gpio.state["led"])

    def test_reminder_add_and_list(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio)

            add_result = actions.run(
                Intent(name="reminder_add", slots={"text": "complete report"})
            )
            list_result = actions.run(Intent(name="reminder_list"))

            self.assertIn("Reminder", add_result.response)
            self.assertIn("complete report", list_result.response)

    def test_identity_and_status_responses(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio)

            identity = actions.run(Intent(name="identity_query"))
            status = actions.run(Intent(name="status_query"))

            self.assertIn("offline edge voice assistant", identity.response.lower())
            self.assertIn("ready", status.response.lower())

    def test_internet_query_and_general_fallback(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio)

            internet = actions.run(Intent(name="internet_capability_query"))
            general = actions.run(Intent(name="general_query"))

            self.assertIn("offline", internet.response.lower())
            self.assertTrue(general.allow_llm_fallback)

    def test_file_create_requests_drive_when_missing(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio, automation=FakeAutomation())

            result = actions.run(Intent(name="file_create_request", slots={"filename": "notes"}))

            self.assertEqual(result.intent, "file_create_need_drive")
            self.assertIn("Which drive", result.response)
            self.assertEqual(result.context.get("filename"), "notes")

    def test_file_create_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            automation = FakeAutomation()
            actions = AssistantActions(store, gpio, automation=automation)

            result = actions.run(
                Intent(name="file_create_request", slots={"filename": "notes", "drive": "D"})
            )

            self.assertEqual(result.intent, "file_create")
            self.assertIn("D:/EdgeAssistant/notes.txt", result.response)

    def test_open_app_request(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            automation = FakeAutomation()
            actions = AssistantActions(store, gpio, automation=automation)

            result = actions.run(Intent(name="app_open_request", slots={"app": "notepad"}))

            self.assertEqual(result.intent, "app_opened")
            self.assertEqual(automation.last_open_request, "notepad")

    def test_network_info_query(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio, automation=FakeAutomation())

            result = actions.run(Intent(name="network_info_query"))

            self.assertEqual(result.intent, "network_info_query")
            self.assertIn("edge-box", result.response)
            self.assertIn("2", result.response)

    def test_file_list_query_success(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio, automation=FakeAutomation())

            result = actions.run(Intent(name="file_list_query", slots={"drive": "C"}))

            self.assertEqual(result.intent, "file_list_query")
            self.assertIn("one.txt", result.response)

    def test_file_list_query_with_path(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio, automation=FakeAutomation())

            result = actions.run(
                Intent(name="file_list_query", slots={"drive": "D", "path": "val"})
            )

            self.assertEqual(result.intent, "file_list_query")
            self.assertIn("inside.txt", result.response)

    def test_file_list_query_missing_drive(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            store = ReminderStore(Path(tmp_dir) / "reminders.json")
            gpio = GPIOController(enabled=False, led_pin=17, fan_pin=27)
            actions = AssistantActions(store, gpio, automation=FakeAutomation())

            result = actions.run(Intent(name="file_list_query"))

            self.assertEqual(result.intent, "file_list_need_drive")
            self.assertIn("Which drive", result.response)


if __name__ == "__main__":
    unittest.main()
