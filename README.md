# Offline Voice Assistant using Edge AI

A privacy-focused voice assistant that runs entirely on edge hardware without cloud dependency.

## Problem Statement
Mainstream assistants depend on internet and cloud processing, which introduces:
- Privacy risks (voice data leaves device)
- Latency from network round trips
- Failure in no-connectivity environments

This project solves that by keeping all processing local using offline STT, local intent processing, and local TTS.

## Objectives Covered
- 100% offline operation
- No voice data leaves the device
- Low latency pipeline (target under 1 second on edge hardware)
- Dockerized deployment
- Modular design for easy intent extensions

## Tech Stack
- Python 3.9+
- Vosk (offline speech-to-text)
- Rule-based intent classification (upgrade-ready for TFLite/Rasa)
- Optional local LLM fallback via Ollama (for natural open-ended answers)
- eSpeak-NG (text-to-speech)
- PyAudio (microphone capture)
- RPi.GPIO (with safe fallback when unavailable)
- FastAPI (local internal API)
- Docker + Docker Compose

## Project Structure
- app/config.py: environment-driven runtime settings
- app/stt.py: Vosk + PyAudio speech capture
- app/intent_engine.py: command-to-intent classification
- app/actions.py: intent action handlers (time, GPIO, reminders)
- app/tts.py: eSpeak speech output
- app/assistant.py: orchestrator for listening, handling, speaking, logging
- app/main.py: CLI entrypoint (voice mode / text mode)
- app/api.py: local API for reminders/logs/text command execution
- app/static/index.html: browser chat UI with mic and speech output
- app/llm.py: local Ollama client for optional natural-language fallback
- tests/: unit tests for intents, storage, and actions

## Supported Commands
- "what time is it"
- "what date is today"
- "turn on the led" / "turn off the led"
- "turn on fan" / "stop fan"
- "remind me to submit the report"
- "list reminders"
- "list available drives"
- "create file named notes in d drive"
- "make a file named homework" (assistant asks follow-up for drive)
- "open notepad" / "open calculator"
- "show network info"
- "who are you"
- "how are you"
- "can you access internet"
- "help"
- "exit"

## Setup (Local)
1. Install OS packages (Linux edge device):
   - PortAudio
   - ALSA
   - eSpeak-NG
2. Install Python dependencies:

```bash
pip install -r requirements.txt
```

3. Download Vosk model:

```powershell
./scripts/download_vosk_model.ps1
```

or

```bash
bash ./scripts/download_vosk_model.sh
```

4. Run in text mode (development):

```bash
python -m app.main --text-mode
```

5. Run in voice mode (device with microphone/speaker):

```bash
python -m app.main
```

6. Run web mode (chat UI + browser voice):

```bash
uvicorn app.api:app --host 0.0.0.0 --port 8000
```

Then open http://localhost:8000

## Optional: Make It More Natural (Answer Broad Questions)
For open-ended questions such as "what is space", enable local LLM fallback (still local, no cloud required) using Ollama.

1. Install Ollama and pull a model:

```bash
ollama pull llama3.2:3b
```

2. Set environment variables:

```bash
ENABLE_LLM_FALLBACK=true
OLLAMA_HOST=http://127.0.0.1:11434
OLLAMA_MODEL=llama3.2:3b
```

3. Start API or CLI normally. Unknown/general questions will use the local model fallback.

## Setup (Docker)
1. Download Vosk model into models/ folder on host.
2. Build and run:

```bash
docker compose up --build
```

3. Run only API service:

```bash
docker compose up --build api
```

## Local API Endpoints
- GET /
- GET /health
- GET /capabilities
- POST /command
  - body: { "text": "what time is it" }
- GET /reminders
- GET /logs?limit=20

## Voice Modes
- Terminal voice mode: fully offline STT + TTS on device
- Web voice mode: browser speech recognition and browser speech synthesis

Note: Browser speech recognition behavior depends on browser implementation. For strict offline voice input, use terminal voice mode with Vosk.

## Testing
Run unit tests:

```bash
python -m unittest discover -s tests -v
```

## Notes for Raspberry Pi
- Use GPIO_ENABLED=true (default).
- Ensure container has /dev/gpiomem and /dev/snd access.
- For non-RPi systems, GPIO gracefully degrades to a mock backend.

## Future Scope Integration Points
- Replace rule-based intent engine with TensorFlow Lite classifier
- Add wake-word detection (Porcupine/Snowboy)
- Add multilingual STT/TTS models
- Integrate MQTT / Home Assistant for broader automation
