import os
from itertools import chain

import httpx
import ollama
from fastapi import FastAPI, Header, HTTPException
from fastapi.responses import StreamingResponse
from pydantic import BaseModel, Field

from telemetry import InferenceLog

app = FastAPI()
MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5:0.5b")
probe = ollama.Client(timeout=2)


class GenerateRequest(BaseModel):
    prompt: str = Field(min_length=1, pattern=r"\S")
    max_tokens: int = Field(default=256, ge=1, le=2048)
    temperature: float = Field(default=0.7, ge=0, le=2)
    stream: bool = True


@app.get("/health")
def health():
    return {"status": "healthy"}


@app.get("/ready")
def ready():
    try:
        models = probe.list().models
    except (ConnectionError, httpx.TransportError, ollama.ResponseError) as exc:
        raise HTTPException(503, "Ollama is unavailable") from exc

    if not any(model.model == MODEL for model in models):
        raise HTTPException(503, f"{MODEL} is not installed")
    return {"status": "ready", "model": MODEL}


@app.post("/generate")
def generate(req: GenerateRequest, x_request_id: str | None = Header(default=None)):
    log = InferenceLog(x_request_id, MODEL, req.stream, req.max_tokens)
    try:
        response = ollama.generate(
            model=MODEL,
            prompt=req.prompt,
            stream=req.stream,
            options={"num_predict": req.max_tokens, "temperature": req.temperature},
        )

        if not req.stream:
            log.success(response)
            return {"response": response.response}

        first = next(response)
        if first.response:
            log.first_token()
    except (ConnectionError, httpx.TransportError) as exc:
        log.failure(exc)
        raise HTTPException(503, "Ollama is unavailable") from exc
    except (ollama.ResponseError, StopIteration) as exc:
        log.failure(exc)
        raise HTTPException(502, "Ollama failed to generate a response") from exc
    except Exception as exc:
        log.failure(exc)
        raise

    def chunks():
        try:
            for chunk in chain([first], response):
                if chunk.response:
                    log.first_token()
                    yield chunk.response
                if chunk.done:
                    log.success(chunk)
                    return
            raise RuntimeError("Ollama stream ended before completion")
        except (Exception, GeneratorExit) as exc:
            log.failure(exc)
            raise

    return StreamingResponse(chunks(), media_type="text/plain")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("main:app", host="127.0.0.1", port=8080, reload=True)
