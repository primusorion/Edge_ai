import re
from typing import List, Optional, Tuple


class QuickKnowledgeBase:
    def __init__(self) -> None:
        self._rules: List[Tuple[re.Pattern, str]] = [
            (
                re.compile(r"\bwhat\s+is\s+space\b|\babout\s+space\b"),
                (
                    "Space is the vast region beyond Earth's atmosphere where planets, stars, "
                    "galaxies, and radiation exist in near-vacuum conditions."
                ),
            ),
            (
                re.compile(r"\bwhat\s+is\s+edge\s+ai\b|\bedge\s+ai\b"),
                (
                    "Edge AI means running AI models directly on local devices like Raspberry Pi or "
                    "Jetson, instead of sending data to cloud servers."
                ),
            ),
            (
                re.compile(r"\bwhat\s+is\s+artificial\s+intelligence\b|\bwhat\s+is\s+ai\b"),
                (
                    "Artificial intelligence is the field of building systems that can perform tasks "
                    "that usually need human intelligence, such as language understanding and prediction."
                ),
            ),
            (
                re.compile(r"\bwhat\s+is\s+machine\s+learning\b"),
                (
                    "Machine learning is a branch of AI where models learn patterns from data and then "
                    "use those patterns to make predictions or decisions."
                ),
            ),
            (
                re.compile(r"\bwhat\s+is\s+docker\b"),
                (
                    "Docker is a platform that packages software and dependencies into containers, "
                    "so apps run consistently across different machines."
                ),
            ),
            (
                re.compile(r"\bwhat\s+is\s+raspberry\s*pi\b"),
                (
                    "Raspberry Pi is a low-cost single-board computer often used for embedded systems, "
                    "automation, and edge AI projects."
                ),
            ),
            (
                re.compile(r"\bwhat\s+is\s+internet\b"),
                (
                    "The internet is a global network that connects computers and services so they can "
                    "exchange information using standard protocols."
                ),
            ),
        ]

    def answer(self, question: str) -> Optional[str]:
        normalized = " ".join(question.lower().split())
        for pattern, answer in self._rules:
            if pattern.search(normalized):
                return answer

        if normalized.startswith(("what is", "who is", "explain", "tell me about")):
            return (
                "I can give deeper answers if you enable local LLM fallback with Ollama. "
                "Right now I can answer device commands and some common offline knowledge topics."
            )

        return None
