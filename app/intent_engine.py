from dataclasses import dataclass, field
import re
from typing import Dict, Optional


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
    _open_app_pattern = re.compile(
        r"^(?:can you\s+|could you\s+|please\s+)?(?:open|launch|run|start)\s+(?:the\s+)?(?:app\s+)?(?P<app>[a-z0-9][a-z0-9\s._-]*)$"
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

        file_slots = self._extract_file_create_slots(normalized, tokens)
        if file_slots is not None:
            return Intent(name="file_create_request", slots=file_slots)

        file_list_slots = self._extract_file_list_slots(normalized, tokens)
        if file_list_slots is not None:
            return Intent(name="file_list_query", slots=file_list_slots)

        if self._is_drive_list_query(normalized, tokens):
            return Intent(name="drive_list_query")

        app_name = self._extract_app_name(normalized)
        if app_name:
            return Intent(name="app_open_request", slots={"app": app_name})
        if self._is_app_open_query(normalized):
            return Intent(name="app_open_request")

        if self._is_network_info_query(normalized, tokens):
            return Intent(name="network_info_query")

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

    def _extract_file_create_slots(
        self, normalized: str, tokens: set
    ) -> Optional[Dict[str, str]]:
        if "file" not in tokens:
            return None

        if not tokens.intersection({"create", "make", "new"}) and not self._contains_any(
            normalized,
            ("create file", "make file", "new file"),
        ):
            return None

        slots: Dict[str, str] = {}

        filename = self._extract_filename(normalized)
        if filename:
            slots["filename"] = filename

        drive = self._extract_drive_letter(normalized)
        if drive:
            slots["drive"] = drive

        return slots

    def _extract_file_list_slots(
        self, normalized: str, tokens: set
    ) -> Optional[Dict[str, str]]:
        if not tokens.intersection({"file", "files", "folder", "folders", "items"}):
            return None

        if not self._contains_any(
            normalized,
            (
                "list",
                "show",
                "what are",
                "what is",
                "which",
                "display",
            ),
        ):
            return None

        slots: Dict[str, str] = {}
        drive = self._extract_drive_letter(normalized)
        if drive:
            slots["drive"] = drive

        path_hint = self._extract_file_list_path(normalized, drive)
        if path_hint:
            slots["path"] = path_hint

        return slots

    def _extract_file_list_path(self, normalized: str, drive: str) -> str:
        match = re.search(
            r"\b(?:in|inside|from|on)\s+(?P<path>[a-z0-9._/\\ -]+)$",
            normalized,
        )
        if not match:
            return ""

        candidate = match.group("path").strip()
        candidate = re.sub(r"\s+drive\b", "", candidate).strip()

        if drive:
            drive_lower = drive.lower()
            if candidate in {drive_lower, f"{drive_lower}:", f"{drive_lower}:/", f"{drive_lower}:\\"}:
                return ""
            candidate = re.sub(rf"^{drive_lower}\s+", "", candidate).strip()

        candidate = candidate.strip("/\\ ")
        if not candidate:
            return ""

        if candidate in {"file", "files", "folder", "folders", "drive", "drives"}:
            return ""

        return candidate

    def _extract_filename(self, normalized: str) -> str:
        named_match = re.search(
            r"(?:named|called|name it|name)\s+(?:as\s+)?(?P<filename>[a-z0-9][a-z0-9._ -]*)",
            normalized,
        )
        if named_match:
            candidate = named_match.group("filename").strip()
            return self._strip_trailing_location_phrase(candidate)

        direct_match = re.search(
            r"(?:create|make|new)\s+(?:a\s+)?file\s+(?P<filename>[a-z0-9][a-z0-9._ -]*)",
            normalized,
        )
        if direct_match:
            candidate = self._strip_trailing_location_phrase(
                direct_match.group("filename").strip()
            )
            if candidate not in {"in", "on", "into", "inside", "named", "called"}:
                return candidate

        return ""

    def _strip_trailing_location_phrase(self, filename_text: str) -> str:
        trimmed = re.sub(
            r"\s+(?:in|on|at|inside|into)\s+[a-z]:?(?:\s+drive)?\b.*$",
            "",
            filename_text,
        )
        return trimmed.strip()

    def _extract_drive_letter(self, normalized: str) -> str:
        drive_patterns = (
            r"\b([a-z])\s*drive\b",
            r"\bdrive\s+([a-z])\b",
            r"\b([a-z]):\b",
            r"\b(?:in|on|from)\s+([a-z])\b",
        )
        for pattern in drive_patterns:
            match = re.search(pattern, normalized)
            if match:
                return match.group(1).upper()
        return ""

    def _is_drive_list_query(self, normalized: str, tokens: set) -> bool:
        if not tokens.intersection({"drive", "drives", "disk", "disks"}):
            return False
        if self._contains_any(
            normalized,
            (
                "list drives",
                "show drives",
                "available drives",
                "scan drives",
                "which drives",
                "what drives",
                "how many drives",
                "number of drives",
                "drives are there",
            ),
        ):
            return True

        return bool(tokens.intersection({"how", "many", "count", "number"}))

    def _extract_app_name(self, normalized: str) -> str:
        match = self._open_app_pattern.match(normalized)
        if not match:
            return ""
        app_name = match.group("app").strip()
        if app_name in {"app", "application", "this app"}:
            return ""
        return app_name

    def _is_app_open_query(self, normalized: str) -> bool:
        return bool(
            re.match(
                r"^(?:can you\s+|could you\s+|please\s+)?(?:open|launch|run)\s+(?:an?\s+)?(?:app|application)\b",
                normalized,
            )
        )

    def _is_network_info_query(self, normalized: str, tokens: set) -> bool:
        if not tokens.intersection(
            {"network", "wifi", "lan", "ip", "device", "devices", "private"}
        ):
            return False
        return self._contains_any(
            normalized,
            (
                "network info",
                "network status",
                "scan network",
                "private network",
                "local network",
                "show network",
                "connected devices",
                "list devices",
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
        cleaned = re.sub(r"[^a-z0-9\s._:/\\-]", " ", lowered)
        return " ".join(cleaned.split())

    @staticmethod
    def _contains_any(text: str, keywords: tuple) -> bool:
        return any(keyword in text for keyword in keywords)

    @staticmethod
    def _contains_tokens(tokens: set, words: set) -> bool:
        return bool(tokens.intersection(words))
