import unittest

from app.intent_engine import IntentEngine


class IntentEngineTests(unittest.TestCase):
    def setUp(self) -> None:
        self.engine = IntentEngine()

    def test_time_query(self) -> None:
        intent = self.engine.classify("what time is it")
        self.assertEqual(intent.name, "time_query")

    def test_time_query_natural_phrase(self) -> None:
        intent = self.engine.classify("what is the time right now?")
        self.assertEqual(intent.name, "time_query")

    def test_reminder_add(self) -> None:
        intent = self.engine.classify("remind me to submit project")
        self.assertEqual(intent.name, "reminder_add")
        self.assertEqual(intent.slots["text"], "submit project")

    def test_reminder_add_polite_phrase(self) -> None:
        intent = self.engine.classify("can you remind me to submit project")
        self.assertEqual(intent.name, "reminder_add")
        self.assertEqual(intent.slots["text"], "submit project")

    def test_led_on(self) -> None:
        intent = self.engine.classify("turn on the led")
        self.assertEqual(intent.name, "led_on")

    def test_fan_off(self) -> None:
        intent = self.engine.classify("stop fan")
        self.assertEqual(intent.name, "fan_off")

    def test_unknown(self) -> None:
        intent = self.engine.classify("compose a poem")
        self.assertEqual(intent.name, "unknown")

    def test_identity_query(self) -> None:
        intent = self.engine.classify("who are you")
        self.assertEqual(intent.name, "identity_query")

    def test_status_query(self) -> None:
        intent = self.engine.classify("how are you")
        self.assertEqual(intent.name, "status_query")

    def test_internet_capability_query(self) -> None:
        intent = self.engine.classify("can you access the internet?")
        self.assertEqual(intent.name, "internet_capability_query")

    def test_general_query(self) -> None:
        intent = self.engine.classify("what is space")
        self.assertEqual(intent.name, "general_query")

    def test_general_query_how_to_phrase(self) -> None:
        intent = self.engine.classify("how to bake a cookie")
        self.assertEqual(intent.name, "general_query")

    def test_general_query_help_in_sentence(self) -> None:
        intent = self.engine.classify("can you help me how to make a cookie")
        self.assertEqual(intent.name, "general_query")

    def test_drive_list_query(self) -> None:
        intent = self.engine.classify("list available drives")
        self.assertEqual(intent.name, "drive_list_query")

    def test_drive_list_query_how_many_phrase(self) -> None:
        intent = self.engine.classify("can you tell me how many drives are there in this pc")
        self.assertEqual(intent.name, "drive_list_query")

    def test_file_create_query_with_slots(self) -> None:
        intent = self.engine.classify("create file named report.txt in d drive")
        self.assertEqual(intent.name, "file_create_request")
        self.assertEqual(intent.slots.get("filename"), "report.txt")
        self.assertEqual(intent.slots.get("drive"), "D")

    def test_file_create_query_with_spaced_filename(self) -> None:
        intent = self.engine.classify("make a file in c drive and name it test 1")
        self.assertEqual(intent.name, "file_create_request")
        self.assertEqual(intent.slots.get("filename"), "test 1")
        self.assertEqual(intent.slots.get("drive"), "C")

    def test_open_app_query(self) -> None:
        intent = self.engine.classify("open notepad")
        self.assertEqual(intent.name, "app_open_request")
        self.assertEqual(intent.slots.get("app"), "notepad")

    def test_network_info_query(self) -> None:
        intent = self.engine.classify("show network info")
        self.assertEqual(intent.name, "network_info_query")

    def test_file_list_query_with_drive(self) -> None:
        intent = self.engine.classify("what are the files in z")
        self.assertEqual(intent.name, "file_list_query")
        self.assertEqual(intent.slots.get("drive"), "Z")

    def test_file_list_query_without_drive(self) -> None:
        intent = self.engine.classify("show files")
        self.assertEqual(intent.name, "file_list_query")

    def test_file_list_query_with_folder_path(self) -> None:
        intent = self.engine.classify("can you list the files in val/")
        self.assertEqual(intent.name, "file_list_query")
        self.assertEqual(intent.slots.get("path"), "val")


if __name__ == "__main__":
    unittest.main()
