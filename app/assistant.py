from dataclasses import asdict
from typing import Dict, List, Optional

from app.actions import ActionResult, AssistantActions
from app.config import Settings, load_settings
from app.gpio import GPIOController
from app.intent_engine import IntentEngine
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

        intent = self.intent_engine.classify(normalized)
        result = self.actions.run(intent)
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
