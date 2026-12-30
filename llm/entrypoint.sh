#!/bin/bash
set -eu

ollama serve &
ollama_pid=$!
cleanup() {
    if [[ -n "${api_pid:-}" ]]; then kill "$api_pid" 2>/dev/null || true; fi
    kill "$ollama_pid" 2>/dev/null || true
    wait || true
}
trap cleanup EXIT
trap 'exit 0' TERM INT

# Keep the HTTP port closed until the model is in memory.
timeout 60 sh -c 'until ollama list >/dev/null 2>&1; do sleep 1; done'
python -c 'import os, ollama; ollama.Client(timeout=120).generate(model=os.environ["OLLAMA_MODEL"], prompt="", keep_alive=-1)'

uvicorn main:app --host 0.0.0.0 --port "${PORT:-8080}" &
api_pid=$!
wait -n "$api_pid" "$ollama_pid"
