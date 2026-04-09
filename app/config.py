from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

load_dotenv()

_TRUE_VALUES = {"1", "true", "yes", "on"}


def _as_bool(value: str, default: bool) -> bool:
    if value is None:
        return default
    return value.strip().lower() in _TRUE_VALUES


@dataclass(frozen=True)
class Settings:
    sample_rate: int
    chunk_size: int
    vosk_model_path: Path
    reminders_path: Path
    logs_path: Path
    tts_voice: str
    tts_speed: int
    gpio_enabled: bool
    led_pin: int
    fan_pin: int
    boot_message: str
    enable_llm_fallback: bool
    ollama_host: str
    ollama_model: str
    llm_timeout_seconds: int
    max_chat_history: int


def load_settings() -> Settings:
    return Settings(
        sample_rate=int(os.getenv("SAMPLE_RATE", "16000")),
        chunk_size=int(os.getenv("CHUNK_SIZE", "4000")),
        vosk_model_path=Path(
            os.getenv("VOSK_MODEL_PATH", "models/vosk-model-small-en-us-0.15")
        ),
        reminders_path=Path(os.getenv("REMINDERS_FILE", "data/reminders.json")),
        logs_path=Path(os.getenv("INTERACTIONS_LOG_FILE", "data/interactions.log")),
        tts_voice=os.getenv("TTS_VOICE", "en"),
        tts_speed=int(os.getenv("TTS_SPEED", "160")),
        gpio_enabled=_as_bool(os.getenv("GPIO_ENABLED"), True),
        led_pin=int(os.getenv("LED_PIN", "17")),
        fan_pin=int(os.getenv("FAN_PIN", "27")),
        boot_message=os.getenv(
            "BOOT_MESSAGE", "Offline voice assistant is ready for your command."
        ),
        enable_llm_fallback=_as_bool(os.getenv("ENABLE_LLM_FALLBACK"), False),
        ollama_host=os.getenv("OLLAMA_HOST", "http://127.0.0.1:11434"),
        ollama_model=os.getenv("OLLAMA_MODEL", "llama3.2:3b"),
        llm_timeout_seconds=int(os.getenv("LLM_TIMEOUT_SECONDS", "20")),
        max_chat_history=int(os.getenv("MAX_CHAT_HISTORY", "12")),
    )
