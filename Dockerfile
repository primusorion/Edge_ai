FROM python:3.9-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        build-essential \
        portaudio19-dev \
        libasound2-dev \
        alsa-utils \
        espeak-ng \
        curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY requirements.txt /app/requirements.txt
RUN pip install --no-cache-dir --upgrade pip \
    && pip install --no-cache-dir -r /app/requirements.txt

COPY app /app/app
COPY data /app/data
COPY models /app/models

ENV VOSK_MODEL_PATH=/app/models/vosk-model-small-en-us-0.15 \
    REMINDERS_FILE=/app/data/reminders.json \
    INTERACTIONS_LOG_FILE=/app/data/interactions.log \
    SAMPLE_RATE=16000 \
    CHUNK_SIZE=4000 \
    GPIO_ENABLED=true

CMD ["python", "-m", "app.main"]
