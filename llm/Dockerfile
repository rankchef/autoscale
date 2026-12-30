FROM ollama/ollama:latest AS base
ENV OLLAMA_HOST=127.0.0.1:11434 \
    OLLAMA_MODELS=/opt/ollama/models \
    OLLAMA_MODEL=qwen2.5:0.5b

FROM base AS weights
RUN set -e; \
    ollama serve & pid=$!; \
    trap 'kill "$pid" || true' EXIT; \
    timeout 60 sh -c 'until ollama list >/dev/null 2>&1; do sleep 1; done'; \
    ollama pull "$OLLAMA_MODEL"

FROM base
RUN apt-get update && apt-get install -y --no-install-recommends python3-venv \
    && rm -rf /var/lib/apt/lists/* \
    && python3 -m venv /opt/venv

ENV PATH="/opt/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    OLLAMA_KEEP_ALIVE=-1 \
    PORT=8080

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY --from=weights /opt/ollama/models /opt/ollama/models
COPY main.py telemetry.py entrypoint.sh ./
RUN sed -i 's/\r$//' entrypoint.sh && bash -n entrypoint.sh && python -c "import main"

EXPOSE 8080
ENTRYPOINT ["/bin/bash", "/app/entrypoint.sh"]
