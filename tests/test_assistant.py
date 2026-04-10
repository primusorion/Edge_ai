import tempfile
import unittest
from pathlib import Path

from app.actions import AssistantActions
from app.assistant import OfflineVoiceAssistant
from app.config import Settings


class FakeAutomation:
    def __init__(self) -> None:
        self.opened_apps = []
        self.last_file_list_request = None

    def list_available_drives(self):
        return ["C:", "D:"]

    def create_file_on_drive(self, drive: str, filename: str):
        return True, f"{drive}:/EdgeAssistant/{filename}.txt"

    def open_application(self, app_name: str):
        normalized = " ".join(app_name.lower().split())
        if normalized == "valorent":
            return False, "I could not find an app named valorent. Did you mean valorant?"
        self.opened_apps.append(app_name)
        return True, f"Opening {app_name}."

    def get_network_snapshot(self):
        return {
            "hostname": "edge-box",
            "private_ipv4": ["192.168.1.22"],
            "known_hosts": ["192.168.1.1"],
        }

    def list_files_on_drive(self, drive: str, relative_path: str = "", limit: int = 12):
        self.last_file_list_request = {"drive": drive, "path": relative_path}
        return True, f"I found files in {drive}:/{relative_path or 'root'}."

    def suggest_app_candidate(self, user_text: str) -> str:
        normalized = " ".join(user_text.lower().split())
        if normalized in {"whatsapp", "firefox", "edge", "notepad"}:
            return normalized
        return ""


class AssistantWorkflowTests(unittest.TestCase):
    def test_file_creation_follow_up_drive_selection(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=FakeAutomation(),
            )

            first = assistant.handle_text("create file named homework")
            second = assistant.handle_text("d drive")

            self.assertEqual(first.intent, "file_create_need_drive")
            self.assertEqual(second.intent, "file_create")
            self.assertIn("D:/EdgeAssistant/homework.txt", second.response)

            assistant.close()

    def test_pending_file_creation_can_be_interrupted(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=FakeAutomation(),
            )

            first = assistant.handle_text("create file named homework")
            second = assistant.handle_text("show network info")

            self.assertEqual(first.intent, "file_create_need_drive")
            self.assertEqual(second.intent, "network_info_query")

            assistant.close()

    def test_unknown_system_request_returns_local_guidance(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=FakeAutomation(),
            )

            result = assistant.handle_text("rename demo_notes to test 1")

            self.assertEqual(result.intent, "system_automation_hint")
            self.assertIn("list available drives", result.response)

            assistant.close()

    def test_single_word_app_prompts_confirmation(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            fake_automation = FakeAutomation()
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=fake_automation,
            )

            result = assistant.handle_text("whatsapp")

            self.assertEqual(result.intent, "app_open_confirmation")
            self.assertEqual(result.context.get("awaiting_confirmation"), "app_open")
            self.assertIn("open whatsapp", result.response.lower())

            assistant.close()

    def test_single_word_app_confirmation_yes_opens(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            fake_automation = FakeAutomation()
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=fake_automation,
            )

            first = assistant.handle_text("whatsapp")
            second = assistant.handle_text("yes")

            self.assertEqual(first.intent, "app_open_confirmation")
            self.assertEqual(second.intent, "app_opened")
            self.assertIn("whatsapp", fake_automation.opened_apps)

            assistant.close()

    def test_file_list_uses_last_drive_context(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            fake_automation = FakeAutomation()
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=fake_automation,
            )

            first = assistant.handle_text("what are the files in d")
            second = assistant.handle_text("can you list the files in val/")

            self.assertEqual(first.intent, "file_list_query")
            self.assertEqual(second.intent, "file_list_query")
            self.assertEqual(fake_automation.last_file_list_request["drive"], "D")
            self.assertEqual(fake_automation.last_file_list_request["path"], "val")

            assistant.close()

    def test_app_open_suggestion_yes_opens_suggested(self) -> None:
        with tempfile.TemporaryDirectory() as tmp_dir:
            base = Path(tmp_dir)
            settings = Settings(
                sample_rate=16000,
                chunk_size=4000,
                vosk_model_path=base / "vosk-model",
                reminders_path=base / "reminders.json",
                logs_path=base / "interactions.log",
                tts_voice="en",
                tts_speed=160,
                gpio_enabled=False,
                led_pin=17,
                fan_pin=27,
                boot_message="ready",
                enable_llm_fallback=False,
                ollama_host="http://127.0.0.1:11434",
                ollama_model="llama3.2:3b",
                llm_timeout_seconds=20,
                max_chat_history=12,
            )

            assistant = OfflineVoiceAssistant(
                settings=settings,
                enable_stt=False,
                enable_tts=False,
            )
            fake_automation = FakeAutomation()
            assistant.actions = AssistantActions(
                assistant.reminder_store,
                assistant.gpio,
                automation=fake_automation,
            )

            first = assistant.handle_text("open valorent")
            second = assistant.handle_text("yes")

            self.assertEqual(first.intent, "app_open_confirmation")
            self.assertEqual(second.intent, "app_opened")
            self.assertIn("valorant", fake_automation.opened_apps)

            assistant.close()


if __name__ == "__main__":
    unittest.main()
