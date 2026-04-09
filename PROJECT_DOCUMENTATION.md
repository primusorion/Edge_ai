# Offline Voice Assistant using Edge AI - Project Documentation

## 1. Problem Statement
Cloud-based voice assistants require internet access, send voice data to external servers, and often add latency due to network round trips. In privacy-sensitive and low-connectivity environments, this becomes a major limitation.

This project builds a fully offline voice assistant that runs on edge hardware and keeps all speech processing local.

## 2. Abstract
The Offline Voice Assistant uses on-device AI components for speech recognition, command understanding, and speech generation. It uses Vosk for offline STT, rule-based intent classification for deterministic command execution, and eSpeak-NG for TTS. The system supports time/date responses, GPIO control (LED/Fan), reminder storage, and local interaction logging. The complete system is containerized with Docker for reproducible deployment on edge hardware.

## 3. Objectives
- Build a voice assistant that works without internet.
- Ensure privacy by keeping all voice data on device.
- Achieve low-latency response using lightweight local models.
- Containerize deployment using Docker.
- Provide modular architecture for future intent expansion.

## 4. Methodology
### Phase 1: Hardware and OS Preparation
- Target edge hardware: Raspberry Pi / Jetson Nano.
- Configure microphone and speaker interfaces.

### Phase 2: Containerization
- Build image with Python 3.9 slim.
- Install PortAudio, ALSA, eSpeak-NG and Python dependencies.
- Configure device and volume mapping via Docker Compose.

### Phase 3: Speech-to-Text
- Use Vosk model at 16 kHz sample rate.
- Capture live mic audio with PyAudio in chunked frames.
- Convert recognized speech to text commands.

### Phase 4: Intent and Action
- Perform lowercase normalization and keyword matching.
- Map text to intents (time/date, LED/Fan, reminder add/list).
- Execute corresponding actions locally.

### Phase 5: Text-to-Speech
- Convert response text to speech using eSpeak-NG.
- Speak response and return to listening loop.
- Persist interaction logs and reminders locally.

## 5. System Architecture
1. Audio Input (Microphone)
2. Offline STT (Vosk)
3. Intent Classification (Rule-based)
4. Action Engine (GPIO, Time, Reminder)
5. Offline TTS (eSpeak-NG)
6. Audio Output (Speaker)
7. Local Storage (Logs + Reminders)

## 6. Implementation Summary
- Modular source code inside app/ package.
- Main runtime: app/main.py
- Core orchestrator: app/assistant.py
- Internal local API: app/api.py
- Persistent local files in data/.
- Unit tests in tests/.

## 7. Output Behavior
Example interactions:
- User: "what time is it" -> Assistant responds with current time.
- User: "turn on the led" -> GPIO LED pin is set high.
- User: "remind me to check sensor" -> Reminder stored in data/reminders.json.
- User: "list reminders" -> Assistant reads saved reminders.

## 8. Applications
- Privacy-sensitive healthcare/government environments
- Industrial sites with poor internet
- Offline smart homes
- Disaster-response and remote operations
- Education and edge-AI demonstrations

## 9. Conclusion
The project demonstrates that an effective voice assistant can run completely offline on edge hardware while maintaining privacy, low latency, and modularity. The Dockerized architecture improves portability and reproducibility.

## 10. Future Scope
- Replace rule-based classifier with TensorFlow Lite model.
- Add wake-word detection.
- Add multilingual support.
- Integrate MQTT and Home Assistant.
- Optimize with Edge TPU acceleration.
