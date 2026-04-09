import json
from pathlib import Path
from typing import Optional


class VoskListener:
    def __init__(self, model_path: Path, sample_rate: int, chunk_size: int):
        try:
            import pyaudio  # type: ignore
            from vosk import KaldiRecognizer, Model  # type: ignore
        except ImportError as exc:
            raise RuntimeError(
                "Missing speech dependencies. Install vosk and pyaudio first."
            ) from exc

        if not model_path.exists():
            raise FileNotFoundError(
                f"Vosk model path does not exist: {model_path}. "
                "Download and extract the model before running voice mode."
            )

        self._pyaudio = pyaudio
        self._audio = pyaudio.PyAudio()
        self._stream = self._audio.open(
            format=pyaudio.paInt16,
            channels=1,
            rate=sample_rate,
            input=True,
            frames_per_buffer=chunk_size,
        )
        self._stream.start_stream()

        self._model = Model(str(model_path))
        self._recognizer = KaldiRecognizer(self._model, sample_rate)
        self.chunk_size = chunk_size

    def listen_once(self) -> str:
        while True:
            data = self._stream.read(self.chunk_size, exception_on_overflow=False)
            accepted = self._recognizer.AcceptWaveform(data)
            if not accepted:
                continue

            result_json = self._recognizer.Result()
            text = self._extract_text(result_json)
            if text:
                return text

    @staticmethod
    def _extract_text(result_json: str) -> str:
        try:
            payload = json.loads(result_json)
        except json.JSONDecodeError:
            return ""
        return payload.get("text", "").strip()

    def close(self) -> None:
        stream: Optional[object] = self._stream
        audio: Optional[object] = self._audio
        if stream is not None:
            try:
                stream.stop_stream()
                stream.close()
            except Exception:
                pass
            self._stream = None
        if audio is not None:
            try:
                audio.terminate()
            except Exception:
                pass
            self._audio = None

    def __enter__(self) -> "VoskListener":
        return self

    def __exit__(self, _exc_type, _exc, _tb) -> None:
        self.close()
