import shutil
import subprocess


class EspeakSpeaker:
    def __init__(self, voice: str = "en", speed: int = 160):
        self.voice = voice
        self.speed = speed

    def speak(self, text: str) -> None:
        cleaned = text.strip()
        if not cleaned:
            return

        executable = shutil.which("espeak-ng")
        if executable is None:
            print(f"[TTS disabled] {cleaned}")
            return

        command = [
            executable,
            "-v",
            self.voice,
            "-s",
            str(self.speed),
            cleaned,
        ]

        try:
            subprocess.run(
                command,
                check=False,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
        except OSError:
            print(f"[TTS failed] {cleaned}")
