from dataclasses import dataclass, field
from datetime import datetime
import re
from typing import Dict, Optional

from app.gpio import GPIOController
from app.intent_engine import Intent
from app.storage import ReminderStore
from app.system_automation import SystemAutomation


@dataclass(frozen=True)
class ActionResult:
    intent: str
    response: str
    should_exit: bool = False
    allow_llm_fallback: bool = False
    context: Dict[str, str] = field(default_factory=dict)


class AssistantActions:
    def __init__(
        self,
        reminder_store: ReminderStore,
        gpio: GPIOController,
        automation: Optional[SystemAutomation] = None,
    ):
        self.reminder_store = reminder_store
        self.gpio = gpio
        self.automation = automation or SystemAutomation()

    def run(self, intent: Intent) -> ActionResult:
        intent_name = intent.name

        if intent_name == "empty":
            return ActionResult(
                intent=intent_name,
                response="I did not catch that. Please repeat your command.",
            )

        if intent_name == "greeting":
            return ActionResult(
                intent=intent_name,
                response="Hello. I am your offline assistant. How can I help you?",
            )

        if intent_name == "identity_query":
            return ActionResult(
                intent=intent_name,
                response=(
                    "I am your offline edge voice assistant. "
                    "I run fully on this device without cloud access."
                ),
            )

        if intent_name == "status_query":
            return ActionResult(
                intent=intent_name,
                response="I am doing well and ready. What would you like to do?",
            )

        if intent_name == "gratitude":
            return ActionResult(
                intent=intent_name,
                response="You are welcome.",
            )

        if intent_name == "internet_capability_query":
            return ActionResult(
                intent=intent_name,
                response=(
                    "I run fully offline on this device, so I cannot browse the live internet. "
                    "I can still answer many things using local logic, and with optional local LLM mode."
                ),
            )

        if intent_name == "help":
            return ActionResult(
                intent=intent_name,
                response=(
                    "You can ask time/date, control led or fan, add/list reminders, "
                    "list drives, create files on a drive, open apps, or ask for local network info."
                ),
            )

        if intent_name == "time_query":
            current = datetime.now().strftime("%I:%M %p")
            return ActionResult(intent=intent_name, response=f"The time is {current}.")

        if intent_name == "date_query":
            current_date = datetime.now().strftime("%A, %d %B %Y")
            return ActionResult(intent=intent_name, response=f"Today is {current_date}.")

        if intent_name == "led_on":
            self.gpio.set_led(True)
            return ActionResult(intent=intent_name, response="LED has been turned on.")

        if intent_name == "led_off":
            self.gpio.set_led(False)
            return ActionResult(intent=intent_name, response="LED has been turned off.")

        if intent_name == "fan_on":
            self.gpio.set_fan(True)
            return ActionResult(intent=intent_name, response="Fan has been turned on.")

        if intent_name == "fan_off":
            self.gpio.set_fan(False)
            return ActionResult(intent=intent_name, response="Fan has been turned off.")

        if intent_name == "drive_list_query":
            drives = self.automation.list_available_drives()
            if not drives:
                return ActionResult(
                    intent=intent_name,
                    response="I could not detect any drives on this system.",
                )

            drives_text = ", ".join(drives)
            return ActionResult(
                intent=intent_name,
                response=f"I found {len(drives)} drives: {drives_text}.",
            )

        if intent_name == "file_list_query":
            drive = intent.slots.get("drive", "").strip().upper().replace(":", "")
            path_hint = intent.slots.get("path", "").strip()
            available_drives = [
                entry.rstrip(":").upper() for entry in self.automation.list_available_drives()
            ]

            if not available_drives:
                return ActionResult(
                    intent="file_list_failed",
                    response="I could not detect any drives on this system.",
                )

            if not drive:
                joined = ", ".join(available_drives)
                return ActionResult(
                    intent="file_list_need_drive",
                    response=(
                        f"I found {len(available_drives)} drives: {joined}. "
                        "Which drive should I list files from?"
                    ),
                    context={"available_drives": ",".join(available_drives)},
                )

            if drive not in available_drives:
                joined = ", ".join(available_drives)
                return ActionResult(
                    intent="file_list_invalid_drive",
                    response=f"Drive {drive} is not available. Available drives are: {joined}.",
                    context={"available_drives": ",".join(available_drives)},
                )

            success, payload = self.automation.list_files_on_drive(
                drive,
                relative_path=path_hint,
            )
            if not success:
                return ActionResult(intent="file_list_failed", response=payload)

            return ActionResult(intent="file_list_query", response=payload)

        if intent_name == "file_create_request":
            filename = intent.slots.get("filename", "").strip()
            drive = intent.slots.get("drive", "").strip().upper().replace(":", "")

            if not filename:
                return ActionResult(
                    intent="file_create_missing_name",
                    response=(
                        "Please tell me the file name. "
                        "For example: create file named notes in D drive."
                    ),
                )

            available_drives = [
                entry.rstrip(":").upper() for entry in self.automation.list_available_drives()
            ]

            if not available_drives:
                return ActionResult(
                    intent="file_create_failed",
                    response="I could not detect any writable drives on this system.",
                )

            if not drive:
                if len(available_drives) == 1:
                    drive = available_drives[0]
                else:
                    joined = ", ".join(available_drives)
                    return ActionResult(
                        intent="file_create_need_drive",
                        response=(
                            f"I found {len(available_drives)} drives: {joined}. "
                            f"Which drive should I use for {filename}?"
                        ),
                        context={
                            "filename": filename,
                            "available_drives": ",".join(available_drives),
                        },
                    )

            if drive not in available_drives:
                joined = ", ".join(available_drives)
                return ActionResult(
                    intent="file_create_invalid_drive",
                    response=(
                        f"Drive {drive} is not available. "
                        f"Available drives are: {joined}."
                    ),
                    context={
                        "filename": filename,
                        "available_drives": ",".join(available_drives),
                    },
                )

            success, payload = self.automation.create_file_on_drive(drive, filename)
            if success:
                return ActionResult(
                    intent="file_create",
                    response=f"Done. I created the file at {payload}.",
                )

            return ActionResult(intent="file_create_failed", response=payload)

        if intent_name == "app_open_request":
            app_name = intent.slots.get("app", "").strip()
            if not app_name:
                return ActionResult(
                    intent="app_open_missing_name",
                    response="Please tell me which app to open. For example: open notepad.",
                )

            success, payload = self.automation.open_application(app_name)
            if success:
                return ActionResult(intent="app_opened", response=payload)

            suggested = self._extract_suggested_app_name(payload)
            if suggested:
                return ActionResult(
                    intent="app_open_suggestion",
                    response=payload,
                    context={"suggested_app": suggested},
                )

            return ActionResult(intent="app_open_failed", response=payload)

        if intent_name == "network_info_query":
            snapshot = self.automation.get_network_snapshot()
            hostname = str(snapshot.get("hostname", "this device"))
            private_ipv4 = snapshot.get("private_ipv4", [])
            known_hosts = snapshot.get("known_hosts", [])

            if isinstance(private_ipv4, list) and private_ipv4:
                ip_text = ", ".join(private_ipv4)
            else:
                ip_text = "none detected"

            host_count = len(known_hosts) if isinstance(known_hosts, list) else 0
            return ActionResult(
                intent=intent_name,
                response=(
                    f"Hostname: {hostname}. Private IPv4 addresses: {ip_text}. "
                    f"Known local network devices in ARP cache: {host_count}."
                ),
            )

        if intent_name == "reminder_add":
            reminder_text = intent.slots.get("text", "").strip()
            if not reminder_text:
                return ActionResult(
                    intent=intent_name,
                    response="I need reminder text. Try saying remind me to buy milk.",
                )

            reminder = self.reminder_store.add(reminder_text)
            return ActionResult(
                intent=intent_name,
                response=f"Reminder {reminder.id} saved: {reminder.text}.",
            )

        if intent_name == "reminder_list":
            reminders = self.reminder_store.list()
            if not reminders:
                return ActionResult(intent=intent_name, response="No reminders found.")

            merged = "; ".join(
                f"{item.id}. {item.text}" for item in reminders[-5:]
            )
            return ActionResult(intent=intent_name, response=f"Your reminders are: {merged}.")

        if intent_name == "stop_assistant":
            return ActionResult(
                intent=intent_name,
                response="Stopping assistant. Goodbye.",
                should_exit=True,
            )

        if intent_name == "general_query":
            return ActionResult(
                intent=intent_name,
                response="Let me think about that.",
                allow_llm_fallback=True,
            )

        return ActionResult(
            intent=intent_name,
            response=(
                "I did not fully understand that. You can ask time/date, control led or fan, "
                "manage reminders, list drives, create files, open apps, or say help."
            ),
            allow_llm_fallback=True,
        )

    @staticmethod
    def _extract_suggested_app_name(text: str) -> str:
        match = re.search(r"Did you mean\s+([^?]+)\?", text, re.IGNORECASE)
        if not match:
            return ""
        return match.group(1).strip()
