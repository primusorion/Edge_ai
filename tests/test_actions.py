import tempfile
import unittest
from pathlib import Path

from app.actions import AssistantActions
from app.gpio import GPIOController
from app.intent_engine import Intent
from app.storage import ReminderStore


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


if __name__ == "__main__":
    unittest.main()
