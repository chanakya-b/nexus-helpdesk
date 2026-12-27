# UNTESTED in the authoring environment (Docker was not installed). See README "Docker Compose".
FROM python:3.12-slim
ARG WITH_VOICE=0
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng libpq5 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/nexus
COPY requirements.txt pyproject.toml ./
RUN pip install --no-cache-dir --retries 10 --default-timeout 60 -r requirements.txt && python -m spacy download en_core_web_sm
COPY app ./app
COPY scripts ./scripts
COPY frontend ./frontend
COPY data/policies ./data/policies
RUN if [ "$WITH_VOICE" = "1" ]; then pip install --no-cache-dir faster-whisper kokoro soundfile "av>=14,<17" && \
    pip uninstall -y spacy-curated-transformers curated-transformers || true; fi
ENV PYTHONUNBUFFERED=1
