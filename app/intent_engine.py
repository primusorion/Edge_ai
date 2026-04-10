from dataclasses import dataclass, field
import re
from typing import Dict


@dataclass(frozen=True)
class Intent:
    name: str
    slots: Dict[str, str] = field(default_factory=dict)


class IntentEngine:
    _reminder_patterns = [
        re.compile(
            r"^(?:can you\s+|could you\s+|please\s+)?(?:remind me to|remember to)\s+(?P<text>.+)$"
        ),
        re.compile(r"^(?:set|add|create)\s+(?:a\s+)?reminder(?:\s+to)?\s+(?P<text>.+)$"),
    ]

    _exit_phrases = {
        "exit",
        "quit",
        "bye",
        "goodbye",
        "stop assistant",
        "shutdown assistant",
    }

    _on_words = {"on", "enable", "start", "activate"}
    _off_words = {"off", "disable", "stop", "deactivate"}
    _general_question_patterns = (
        re.compile(r"^(?:what is|what are|who is|who are|how to|how do i|how can i)\s+.+$"),
        re.compile(r"^(?:tell me about|explain|define|describe)\s+.+$"),
        re.compile(r"^(?:can you tell me|could you tell me|can you explain|could you explain)\s+.+$"),
        re.compile(r"^(?:why|how|where|when|which)\s+.+$"),
    )
    _help_phrases = {
        "help",
        "show help",
        "show commands",
        "commands",
        "what can you do",
        "what are your features",
    }

    def classify(self, text: str) -> Intent:
        normalized = self._normalize(text)
        if not normalized:
            return Intent(name="empty")

        tokens = set(normalized.split())

        for pattern in self._reminder_patterns:
            match = pattern.match(normalized)
            if match:
                return Intent(name="reminder_add", slots={"text": match.group("text")})

        if self._is_reminder_list_query(normalized, tokens):
            return Intent(name="reminder_list")

        if self._is_identity_query(normalized):
            return Intent(name="identity_query")

        if self._is_status_query(normalized):
            return Intent(name="status_query")

        if self._is_internet_query(normalized, tokens):
            return Intent(name="internet_capability_query")

        if self._contains_any(normalized, ("thanks", "thank you", "thx")):
            return Intent(name="gratitude")

        if self._is_help_query(normalized):
            return Intent(name="help")

        if self._is_time_query(tokens):
            return Intent(name="time_query")

        if self._is_date_query(tokens):
            return Intent(name="date_query")

        if self._is_greeting(tokens, normalized):
            return Intent(name="greeting")

        if self._contains_any(normalized, ("led", "light", "lights")):
            if self._contains_tokens(tokens, self._on_words):
                return Intent(name="led_on")
            if self._contains_tokens(tokens, self._off_words):
                return Intent(name="led_off")

        if self._contains_any(normalized, ("fan", "cooler")):
            if self._contains_tokens(tokens, self._on_words):
                return Intent(name="fan_on")
            if self._contains_tokens(tokens, self._off_words):
                return Intent(name="fan_off")

        if normalized in self._exit_phrases:
            return Intent(name="stop_assistant")

        if self._is_general_query(normalized):
            return Intent(name="general_query", slots={"question": normalized})

        return Intent(name="unknown")

    def _is_reminder_list_query(self, normalized: str, tokens: set) -> bool:
        if self._contains_any(
            normalized,
            (
                "show reminders",
                "list reminders",
                "what are my reminders",
                "read reminders",
                "do i have reminders",
                "any reminders",
            ),
        ):
            return True
        return "reminder" in tokens and self._contains_tokens(
            tokens, {"list", "show", "read", "my", "have", "any"}
        )

    def _is_time_query(self, tokens: set) -> bool:
        return bool(tokens.intersection({"time", "clock"}))

    def _is_date_query(self, tokens: set) -> bool:
        return bool(tokens.intersection({"date", "day", "today"}))

    def _is_identity_query(self, normalized: str) -> bool:
        return self._contains_any(
            normalized,
            (
                "who are you",
                "what are you",
                "what is your name",
                "your name",
            ),
        )

    def _is_status_query(self, normalized: str) -> bool:
        return self._contains_any(
            normalized,
            ("how are you", "how r you", "how are you doing"),
        )

    def _is_internet_query(self, normalized: str, tokens: set) -> bool:
        if not tokens.intersection({"internet", "online", "wifi", "web", "cloud"}):
            return False
        return self._contains_any(
            normalized,
            (
                "can you access",
                "do you have",
                "are you connected",
                "can you browse",
                "can you use",
            ),
        )

    def _is_general_query(self, normalized: str) -> bool:
        for pattern in self._general_question_patterns:
            if pattern.match(normalized):
                return True

        if " how to " in f" {normalized} ":
            return True

        return (
            len(normalized.split()) >= 4
            and normalized.startswith(("can you", "could you", "would you"))
        )

    def _is_help_query(self, normalized: str) -> bool:
        if normalized in self._help_phrases:
            return True
        return normalized.startswith("help ") or normalized.endswith(" help")

    def _is_greeting(self, tokens: set, normalized: str) -> bool:
        if tokens.intersection({"hello", "hi", "hey"}):
            return True
        return self._contains_any(
            normalized,
            (
                "good morning",
                "good afternoon",
                "good evening",
                "hey assistant",
            ),
        )

    @staticmethod
    def _normalize(text: str) -> str:
        lowered = text.lower().strip()
        cleaned = re.sub(r"[^a-z0-9\s]", " ", lowered)
        return " ".join(cleaned.split())

    @staticmethod
    def _contains_any(text: str, keywords: tuple) -> bool:
        return any(keyword in text for keyword in keywords)

    @staticmethod
    def _contains_tokens(tokens: set, words: set) -> bool:
        return bool(tokens.intersection(words))
