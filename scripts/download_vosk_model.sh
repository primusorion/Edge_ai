#!/usr/bin/env bash
set -euo pipefail

MODEL_URL="${1:-https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip}"
OUTPUT_DIR="${2:-models}"
ZIP_PATH="${OUTPUT_DIR}/vosk-model-small-en-us-0.15.zip"

mkdir -p "${OUTPUT_DIR}"

echo "Downloading Vosk model..."
curl -L "${MODEL_URL}" -o "${ZIP_PATH}"

echo "Extracting model..."
unzip -o "${ZIP_PATH}" -d "${OUTPUT_DIR}"
rm -f "${ZIP_PATH}"

echo "Model ready in ${OUTPUT_DIR}"
