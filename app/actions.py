from dataclasses import dataclass
from datetime import datetime

from app.gpio import GPIOController
from app.intent_engine import Intent
from app.storage import ReminderStore


@dataclass(frozen=True)
class ActionResult:
    intent: str
    response: str
    should_exit: bool = False
    allow_llm_fallback: bool = False


class AssistantActions:
    def __init__(self, reminder_store: ReminderStore, gpio: GPIOController):
        self.reminder_store = reminder_store
        self.gpio = gpio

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
                    "You can ask time, date, control led or fan, add reminders, "
                    "or list reminders."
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
                "I did not fully understand that. You can ask me about time or date, "
                "control led or fan, manage reminders, or say help."
            ),
            allow_llm_fallback=True,
        )
