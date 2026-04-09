import argparse

from app.assistant import OfflineVoiceAssistant


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Offline Voice Assistant using Edge AI")
    parser.add_argument(
        "--text-mode",
        action="store_true",
        help="Run in terminal text mode (useful for development without microphone).",
    )
    parser.add_argument(
        "--no-tts",
        action="store_true",
        help="Disable text-to-speech output.",
    )
    return parser


def _run_text_mode(assistant: OfflineVoiceAssistant) -> None:
    print("Text mode started. Type commands. Type 'exit' to stop.")

    while True:
        user_text = input("You: ").strip()
        if not user_text:
            continue

        result = assistant.handle_text(user_text)
        print(f"Assistant: {result.response}")
        if result.should_exit:
            break


def main() -> None:
    args = _build_parser().parse_args()

    assistant = OfflineVoiceAssistant(
        enable_stt=not args.text_mode,
        enable_tts=not args.no_tts,
    )
    try:
        if args.text_mode:
            _run_text_mode(assistant)
        else:
            assistant.run_voice_loop()
    except KeyboardInterrupt:
        print("Interrupted by user. Shutting down.")
    finally:
        assistant.close()


if __name__ == "__main__":
    main()
