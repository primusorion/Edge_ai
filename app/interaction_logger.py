import json
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import Any, Dict, List


class InteractionLogger:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = Lock()
        self.path.parent.mkdir(parents=True, exist_ok=True)

    def log(self, user_text: str, intent_name: str, response_text: str) -> None:
        entry = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "user_text": user_text,
            "intent": intent_name,
            "response": response_text,
        }

        with self._lock:
            with self.path.open("a", encoding="utf-8") as file_obj:
                file_obj.write(json.dumps(entry) + "\n")

    def tail(self, limit: int = 20) -> List[Dict[str, Any]]:
        if limit <= 0:
            return []
        if not self.path.exists():
            return []

        with self._lock:
            with self.path.open("r", encoding="utf-8") as file_obj:
                lines = file_obj.readlines()

        records: List[Dict[str, Any]] = []
        for line in lines[-limit:]:
            stripped = line.strip()
            if not stripped:
                continue
            try:
                records.append(json.loads(stripped))
            except json.JSONDecodeError:
                continue
        return records
