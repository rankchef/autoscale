import json
from time import perf_counter
from uuid import uuid4

from ollama import GenerateResponse


def _ms(ns):
    return round(ns / 1_000_000, 3) if ns is not None else None


class InferenceLog:
    def __init__(self, request_id, model, stream, max_tokens):
        self.start = perf_counter()
        self.fields = {
            "event": "inference",
            "request_id": request_id or str(uuid4()),
            "model": model,
            "stream": stream,
            "max_tokens": max_tokens,
            "ttft_ms": None,
        }

    def elapsed_ms(self):
        return round((perf_counter() - self.start) * 1000, 3)

    def first_token(self):
        if self.fields["ttft_ms"] is None:
            self.fields["ttft_ms"] = self.elapsed_ms()

    def success(self, result: GenerateResponse):
        count, duration = result.eval_count, result.eval_duration
        self.fields.update(
            inference_duration_ms=_ms(result.total_duration),
            model_load_ms=_ms(result.load_duration),
            prompt_eval_ms=_ms(result.prompt_eval_duration),
            generation_ms=_ms(duration),
            input_tokens=result.prompt_eval_count,
            output_tokens=count,
            tokens_per_second=round(count * 1e9 / duration, 2)
            if duration and count is not None else None,
        )
        self._write("success", "INFO")

    def failure(self, error):
        self.fields["error_type"] = type(error).__name__
        self._write("failure", "ERROR")

    def _write(self, status, severity):
        self.fields.update(status=status, severity=severity, request_duration_ms=self.elapsed_ms())
        print(json.dumps(self.fields), flush=True)
