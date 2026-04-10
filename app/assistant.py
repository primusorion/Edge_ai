from dataclasses import asdict
import re
from typing import Dict, List, Optional

from app.actions import ActionResult, AssistantActions
from app.config import Settings, load_settings
from app.gpio import GPIOController
from app.intent_engine import Intent, IntentEngine
from app.interaction_logger import InteractionLogger
from app.knowledge import QuickKnowledgeBase
from app.llm import OllamaLocalResponder
from app.storage import ReminderStore
from app.stt import VoskListener
from app.tts import EspeakSpeaker


class OfflineVoiceAssistant:
    def __init__(
        self,
        settings: Optional[Settings] = None,
        enable_stt: bool = True,
        enable_tts: bool = True,
    ):
        self.settings = settings or load_settings()

        self.settings.reminders_path.parent.mkdir(parents=True, exist_ok=True)
        self.settings.logs_path.parent.mkdir(parents=True, exist_ok=True)

        self.reminder_store = ReminderStore(self.settings.reminders_path)
        self.logger = InteractionLogger(self.settings.logs_path)
        self.intent_engine = IntentEngine()
        self.gpio = GPIOController(
            enabled=self.settings.gpio_enabled,
            led_pin=self.settings.led_pin,
            fan_pin=self.settings.fan_pin,
        )
        self.actions = AssistantActions(self.reminder_store, self.gpio)
        self.chat_history: List[Dict[str, str]] = []
        self.pending_file_creation: Optional[Dict[str, str]] = None
        self.pending_app_open_confirmation: Optional[Dict[str, str]] = None
        self.last_file_list_drive: Optional[str] = None
        self.knowledge_base = QuickKnowledgeBase()

        self.speaker: Optional[EspeakSpeaker] = None
        if enable_tts:
            self.speaker = EspeakSpeaker(
                voice=self.settings.tts_voice,
                speed=self.settings.tts_speed,
            )

        self.llm: Optional[OllamaLocalResponder] = None
        if self.settings.enable_llm_fallback:
            self.llm = OllamaLocalResponder(
                host=self.settings.ollama_host,
                model=self.settings.ollama_model,
                timeout_seconds=self.settings.llm_timeout_seconds,
            )

        self.listener: Optional[VoskListener] = None
        if enable_stt:
            self.listener = VoskListener(
                model_path=self.settings.vosk_model_path,
                sample_rate=self.settings.sample_rate,
                chunk_size=self.settings.chunk_size,
            )

    def handle_text(self, text: str, speak: Optional[bool] = None) -> ActionResult:
        normalized = text.strip()
        self._append_history("user", normalized)

        result = self._handle_pending_file_creation(normalized)
        if result is None:
            result = self._handle_pending_app_open_confirmation(normalized)

        if result is None:
            intent = self.intent_engine.classify(normalized)

            if intent.name == "file_list_query":
                drive_hint = intent.slots.get("drive", "").strip().upper().replace(":", "")
                if drive_hint:
                    self.last_file_list_drive = drive_hint
                elif self.last_file_list_drive:
                    intent.slots["drive"] = self.last_file_list_drive

            result = self.actions.run(intent)

            if result.intent in {"file_create_need_drive", "file_create_invalid_drive"}:
                self.pending_file_creation = {
                    "filename": result.context.get("filename", intent.slots.get("filename", "")),
                    "available_drives": result.context.get("available_drives", ""),
                }
            elif intent.name == "file_create_request":
                self.pending_file_creation = None

            if result.intent == "file_list_query":
                resolved_drive = intent.slots.get("drive", "").strip().upper().replace(":", "")
                if resolved_drive:
                    self.last_file_list_drive = resolved_drive

            if result.intent == "app_open_suggestion":
                suggested_app = result.context.get("suggested_app", "").strip()
                if suggested_app:
                    self.pending_app_open_confirmation = {"app": suggested_app}
                    result = ActionResult(
                        intent="app_open_confirmation",
                        response=(
                            f"I could not open the requested app directly. "
                            f"Do you want me to open {suggested_app}? Say yes or no."
                        ),
                        context={
                            "awaiting_confirmation": "app_open",
                            "candidate_app": suggested_app,
                        },
                    )

            if result.allow_llm_fallback:
                app_candidate = self._detect_short_app_candidate(
                    text=normalized,
                    intent_name=intent.name,
                )
                if app_candidate:
                    self.pending_app_open_confirmation = {"app": app_candidate}
                    result = ActionResult(
                        intent="app_open_confirmation",
                        response=f"Do you want me to open {app_candidate}? Say yes or no.",
                        allow_llm_fallback=False,
                        context={
                            "awaiting_confirmation": "app_open",
                            "candidate_app": app_candidate,
                        },
                    )

        if result.allow_llm_fallback and self._looks_like_system_automation_request(normalized):
            result = ActionResult(
                intent="system_automation_hint",
                response=(
                    "I can do this with local system actions. Try one of these: "
                    "list available drives, create file named notes in C drive, "
                    "open notepad, or show network info."
                ),
                should_exit=result.should_exit,
                allow_llm_fallback=False,
            )

        llm_attempted = False

        if result.allow_llm_fallback and self.llm is not None and normalized:
            llm_attempted = True
            llm_reply = self.llm.generate_reply(normalized, self.chat_history)
            if llm_reply:
                result = ActionResult(
                    intent="llm_fallback",
                    response=llm_reply,
                    should_exit=result.should_exit,
                    allow_llm_fallback=False,
                )

        if result.allow_llm_fallback and normalized:
            local_answer = self.knowledge_base.answer(normalized)
            if local_answer:
                result = ActionResult(
                    intent="local_knowledge",
                    response=local_answer,
                    should_exit=result.should_exit,
                    allow_llm_fallback=False,
                )

        if result.allow_llm_fallback and llm_attempted:
            result = ActionResult(
                intent="llm_unavailable",
                response=(
                    "I could not reach the local LLM right now. "
                    "Please start Ollama and make sure the model "
                    f"{self.settings.ollama_model} is available."
                ),
                should_exit=result.should_exit,
                allow_llm_fallback=False,
            )

        self._append_history("assistant", result.response)
        self.logger.log(normalized, result.intent, result.response)

        should_speak = self.speaker is not None if speak is None else bool(speak)
        if should_speak and self.speaker is not None:
            self.speaker.speak(result.response)

        return result

    def _handle_pending_file_creation(self, user_text: str) -> Optional[ActionResult]:
        if self.pending_file_creation is None:
            return None

        lowered = user_text.strip().lower()
        if lowered in {"cancel", "cancel it", "never mind", "stop"}:
            self.pending_file_creation = None
            return ActionResult(
                intent="workflow_cancelled",
                response="Okay, I cancelled the file creation request.",
            )

        drive_letter = self._extract_drive_letter(user_text)
        if not drive_letter:
            preview_intent = self.intent_engine.classify(user_text)
            if preview_intent.name not in {"unknown", "general_query", "file_create_request"}:
                self.pending_file_creation = None
                return None

            available = self.pending_file_creation.get("available_drives", "")
            available_text = available.replace(",", ", ") if available else "unknown"
            return ActionResult(
                intent="file_create_need_drive",
                response=(
                    "I am waiting for the drive letter. "
                    f"Available drives: {available_text}. "
                    "Please say a drive like D drive."
                ),
                context=self.pending_file_creation.copy(),
            )

        filename = self.pending_file_creation.get("filename", "")
        result = self.actions.run(
            Intent(
                name="file_create_request",
                slots={"filename": filename, "drive": drive_letter},
            )
        )

        if result.intent in {"file_create_need_drive", "file_create_invalid_drive"}:
            self.pending_file_creation = {
                "filename": result.context.get("filename", filename),
                "available_drives": result.context.get(
                    "available_drives", self.pending_file_creation.get("available_drives", "")
                ),
            }
        else:
            self.pending_file_creation = None

        return result

    def _handle_pending_app_open_confirmation(self, user_text: str) -> Optional[ActionResult]:
        if self.pending_app_open_confirmation is None:
            return None

        app_name = self.pending_app_open_confirmation.get("app", "").strip()
        if not app_name:
            self.pending_app_open_confirmation = None
            return None

        normalized = self._normalize_confirmation_text(user_text)
        yes_phrases = {
            "yes",
            "y",
            "yeah",
            "yep",
            "sure",
            "ok",
            "okay",
            "do it",
            "go ahead",
            "open",
        }
        no_phrases = {
            "no",
            "n",
            "nope",
            "nah",
            "cancel",
            "stop",
            "not now",
            "dont",
            "don t",
            "do not",
        }

        if normalized in yes_phrases:
            self.pending_app_open_confirmation = None
            return self.actions.run(
                Intent(name="app_open_request", slots={"app": app_name})
            )

        if normalized in no_phrases:
            self.pending_app_open_confirmation = None
            return ActionResult(
                intent="workflow_cancelled",
                response=f"Okay, I will not open {app_name}.",
            )

        preview_intent = self.intent_engine.classify(user_text)
        if preview_intent.name not in {"unknown", "general_query"}:
            self.pending_app_open_confirmation = None
            return None

        return ActionResult(
            intent="app_open_confirmation",
            response=f"Please say yes or no. Do you want me to open {app_name}?",
            context={
                "awaiting_confirmation": "app_open",
                "candidate_app": app_name,
            },
        )

    @staticmethod
    def _extract_drive_letter(text: str) -> str:
        lowered = text.lower().strip()
        if re.fullmatch(r"[a-z]", lowered):
            return lowered.upper()

        patterns = (
            r"\b([a-z])\s*drive\b",
            r"\bdrive\s+([a-z])\b",
            r"\b([a-z]):\b",
        )
        for pattern in patterns:
            match = re.search(pattern, lowered)
            if match:
                return match.group(1).upper()
        return ""

    def _detect_short_app_candidate(self, text: str, intent_name: str) -> str:
        if intent_name not in {"unknown", "general_query"}:
            return ""

        normalized = self._normalize_confirmation_text(text)
        if not normalized:
            return ""

        tokens = normalized.split()
        if len(tokens) > 3:
            return ""

        blocked = {
            "file",
            "files",
            "drive",
            "drives",
            "network",
            "folder",
            "reminder",
            "time",
            "date",
            "help",
            "rename",
            "delete",
            "create",
            "list",
            "show",
            "open",
            "launch",
            "run",
            "start",
        }
        if any(token in blocked for token in tokens):
            return ""

        return self.actions.automation.suggest_app_candidate(normalized)

    @staticmethod
    def _normalize_confirmation_text(text: str) -> str:
        lowered = text.lower().strip()
        cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
        return " ".join(cleaned.split())

    @staticmethod
    def _looks_like_system_automation_request(text: str) -> bool:
        lowered = text.lower()
        return any(
            keyword in lowered
            for keyword in (
                "drive",
                "drives",
                "file",
                "folder",
                "open",
                "launch",
                "start app",
                "network",
                "device",
                "rename",
                "delete",
                "create",
            )
        )

    @property
    def llm_enabled(self) -> bool:
        return self.llm is not None

    def _append_history(self, role: str, text: str) -> None:
        cleaned = text.strip()
        if not cleaned:
            return
        self.chat_history.append({"role": role, "text": cleaned})
        max_messages = max(2, self.settings.max_chat_history * 2)
        if len(self.chat_history) > max_messages:
            self.chat_history = self.chat_history[-max_messages:]

    def run_voice_loop(self) -> None:
        if self.listener is None:
            raise RuntimeError("Voice loop requested without STT initialization")

        if self.speaker is not None:
            self.speaker.speak(self.settings.boot_message)

        while True:
            phrase = self.listener.listen_once()
            result = self.handle_text(phrase)
            if result.should_exit:
                break

    def get_reminders(self) -> List[dict]:
        return [asdict(item) for item in self.reminder_store.list()]

    def get_logs(self, limit: int = 20) -> List[dict]:
        return self.logger.tail(limit=limit)

    def close(self) -> None:
        if self.listener is not None:
            self.listener.close()
        self.gpio.cleanup()
