FROM python:3.12-slim
ARG WITH_VOICE=0
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg espeak-ng libpq5 && rm -rf /var/lib/apt/lists/*
WORKDIR /srv/nexus
COPY requirements.txt pyproject.toml ./
# CPU-only torch first: the default Linux wheel drags in several GB of CUDA libraries the container never uses
RUN pip install --no-cache-dir --retries 20 --default-timeout 300 torch --index-url https://download.pytorch.org/whl/cpu
RUN pip install --no-cache-dir --retries 20 --default-timeout 300 -r requirements.txt && python -m spacy download en_core_web_sm
COPY app ./app
COPY scripts ./scripts
COPY frontend ./frontend
COPY data/policies ./data/policies
RUN if [ "$WITH_VOICE" = "1" ]; then pip install --no-cache-dir faster-whisper kokoro soundfile "av>=14,<17" && \
    pip uninstall -y spacy-curated-transformers curated-transformers || true; fi
ENV PYTHONUNBUFFERED=1
