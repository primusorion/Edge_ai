import json
from dataclasses import asdict, dataclass
from datetime import datetime, timezone
from pathlib import Path
from threading import Lock
from typing import List


@dataclass
class Reminder:
    id: int
    text: str
    created_at: str


class ReminderStore:
    def __init__(self, path: Path):
        self.path = Path(path)
        self._lock = Lock()
        self._ensure_file()

    def _ensure_file(self) -> None:
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if not self.path.exists():
            self.path.write_text("[]", encoding="utf-8")

    def _read_all(self) -> List[Reminder]:
        if not self.path.exists():
            return []

        with self.path.open("r", encoding="utf-8") as file_obj:
            raw = json.load(file_obj)

        reminders: List[Reminder] = []
        for item in raw:
            reminders.append(
                Reminder(
                    id=int(item["id"]),
                    text=str(item["text"]),
                    created_at=str(item["created_at"]),
                )
            )
        return reminders

    def _write_all(self, reminders: List[Reminder]) -> None:
        serialized = [asdict(reminder) for reminder in reminders]
        with self.path.open("w", encoding="utf-8") as file_obj:
            json.dump(serialized, file_obj, indent=2)

    def add(self, text: str) -> Reminder:
        cleaned = text.strip()
        if not cleaned:
            raise ValueError("Reminder text cannot be empty")

        with self._lock:
            reminders = self._read_all()
            next_id = max((item.id for item in reminders), default=0) + 1
            reminder = Reminder(
                id=next_id,
                text=cleaned,
                created_at=datetime.now(timezone.utc).isoformat(),
            )
            reminders.append(reminder)
            self._write_all(reminders)
            return reminder

    def list(self) -> List[Reminder]:
        with self._lock:
            return self._read_all()
