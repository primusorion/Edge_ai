from pathlib import Path

from fastapi import FastAPI, Query
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.assistant import OfflineVoiceAssistant

app = FastAPI(
    title="Offline Edge Voice Assistant API",
    description="Local-only API for reminders, interaction logs, and text command execution.",
    version="1.0.0",
)

assistant = OfflineVoiceAssistant(enable_stt=False, enable_tts=False)
static_dir = Path(__file__).resolve().parent / "static"

app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")


class CommandRequest(BaseModel):
    text: str = Field(min_length=1, max_length=300)


@app.get("/")
def web_ui() -> FileResponse:
    return FileResponse(static_dir / "index.html")


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "offline": True}


@app.get("/capabilities")
def capabilities() -> dict:
    return {
        "offline": True,
        "web_ui": True,
        "voice_input": "browser_speech_api",
        "voice_output": "browser_speech_synthesis",
        "system_automation": [
            "drive_listing",
            "file_creation",
            "app_launch",
            "network_snapshot",
        ],
        "llm_fallback_enabled": assistant.llm_enabled,
        "ollama_model": assistant.settings.ollama_model if assistant.llm_enabled else None,
    }


@app.post("/command")
def run_command(payload: CommandRequest) -> dict:
    result = assistant.handle_text(payload.text, speak=False)
    return {
        "intent": result.intent,
        "response": result.response,
        "should_exit": result.should_exit,
        "context": result.context,
    }


@app.get("/reminders")
def reminders() -> dict:
    return {"items": assistant.get_reminders()}


@app.get("/logs")
def logs(limit: int = Query(20, ge=1, le=200)) -> dict:
    return {"items": assistant.get_logs(limit=limit)}


@app.on_event("shutdown")
def on_shutdown() -> None:
    assistant.close()
