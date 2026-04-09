import json
from typing import Dict, List, Optional
from urllib import error, request


class OllamaLocalResponder:
    def __init__(self, host: str, model: str, timeout_seconds: int = 20):
        self.host = host.rstrip("/")
        self.model = model
        self.timeout_seconds = timeout_seconds

    def generate_reply(
        self,
        user_text: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> Optional[str]:
        prompt = self._build_prompt(user_text=user_text, history=history or [])
        payload = {
            "model": self.model,
            "prompt": prompt,
            "stream": False,
            "options": {
                "temperature": 0.7,
                "top_p": 0.9,
                "num_predict": 220,
            },
        }

        endpoint = f"{self.host}/api/generate"
        data = json.dumps(payload).encode("utf-8")
        headers = {"Content-Type": "application/json"}
        req = request.Request(endpoint, data=data, headers=headers, method="POST")

        try:
            with request.urlopen(req, timeout=self.timeout_seconds) as resp:
                raw = resp.read().decode("utf-8")
                parsed = json.loads(raw)
                answer = str(parsed.get("response", "")).strip()
                if not answer:
                    return None
                return answer
        except (error.URLError, TimeoutError, json.JSONDecodeError, OSError):
            return None

    def _build_prompt(self, user_text: str, history: List[Dict[str, str]]) -> str:
        history_lines: List[str] = []
        for item in history[-10:]:
            role = item.get("role", "user")
            text = item.get("text", "").strip()
            if not text:
                continue
            history_lines.append(f"{role}: {text}")

        transcript = "\n".join(history_lines)

        return (
            "You are an offline edge voice assistant for a college project. "
            "Be natural, friendly, concise, and practical. "
            "Never claim to browse the internet in real time. "
            "If asked for live internet info, explain you are offline and suggest an offline alternative. "
            "Keep answers mostly under 3 sentences unless asked for detail.\n\n"
            f"Conversation so far:\n{transcript}\n\n"
            f"user: {user_text}\nassistant:"
        )
