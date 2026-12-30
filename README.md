# AutoScale

How long does a user wait for the first word of an answer when traffic spikes? AutoScale is a project for studying how horizontal scaling on Google Cloud Run affects LLM inference latency, throughput, and resource use.

**Current status** · The [inference service](llm/) includes a FastAPI wrapper, an Ollama runtime, and structured request logs. Cloud deployment, load testing, and the dashboard are planned.

## Run locally

With Docker running, execute these commands from the repository root.

```sh
docker build -t autoscale-llm ./llm
docker run --rm --name autoscale-inference -p 127.0.0.1:8080:8080 --cpus=2 --memory=4g autoscale-llm
```

The build downloads `qwen2.5:0.5b` into the image. At startup, Ollama loads the model into memory before FastAPI opens port 8080. The first build requires internet access. The API has no built-in authentication, so the example binds it to localhost.

Open [Swagger UI](http://localhost:8080/docs) or run this example in a second terminal with Bash.

```sh
curl -N http://localhost:8080/generate \
  -H 'Content-Type: application/json' \
  -H 'X-Request-ID: demo-01' \
  -d '{"prompt":"Explain horizontal scaling in two sentences.","max_tokens":80}'
```

Watch the first terminal for the JSON log with request ID `demo-01`.

## HTTP API

| Endpoint | Behavior |
| --- | --- |
| `GET /health` | Checks that FastAPI responds. |
| `GET /ready` | Checks that Ollama lists the configured model. Returns 503 if unavailable. |
| `POST /generate` | Streams plain text by default. Set `stream` to `false` to receive a single JSON object with a `response` field. |

Only `prompt` is required. It must contain at least one non-whitespace character. The default output limit is 256 tokens (1–2048), and the default temperature is 0.7 (0–2).

## Reading the measurements

The service writes inference events to stdout and generates a request ID if the caller omits one. Prompts and generated text are excluded from these events.

| Measurement | What it captures |
| --- | --- |
| `ttft_ms` | From handler entry to the first non-empty text chunk from Ollama. Only available for streaming. |
| `request_duration_ms` | Elapsed time inside the inference handler, including streaming. |
| `model_load_ms`, `prompt_eval_ms`, `generation_ms` | Ollama's per-request breakdown of model loading, prompt processing, and generation. |
| `tokens_per_second` | Output token count divided by generation time in seconds. |

Startup preloading happens before the handler runs. To measure the full cost of a cold start, compare client-side timing with the matching inference event and Cloud Run startup metrics.

## Planned cloud architecture

```mermaid
flowchart TD
    A["Next.js app and dashboard"] -->|Inference requests| B["Application Load Balancer"]
    B --> C["Cloud Run · 1–4 inference instances"]
    C -->|JSON events| D["Cloud Logging"]
    C -->|CPU, memory and instance count| E["Cloud Monitoring"]
    D -->|Inference events| A
    E -->|Infrastructure metrics| A
    A <--> F["Firestore"]
```

The planned load test will increase concurrent requests and then let traffic fall. Tracking instance count alongside first-token latency and tokens per second will show when extra instances start serving traffic and when Cloud Run releases them.
