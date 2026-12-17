"""Groq structured extraction with optional local recovery."""

import os
import time
import httpx


def generate(prompt, schema):
    key = os.getenv("GROQ_API_KEY")
    failures = []
    for provider in ["groq", "ollama"] if key else ["ollama"]:
        if provider == "groq":
            model = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
            url = "https://api.groq.com/openai/v1/chat/completions"
            headers = {"Authorization": f"Bearer {key}"}
            payload = dict(
                model=model,
                temperature=0,
                messages=[{"role": "user", "content": prompt}],
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "lead",
                        "strict": True,
                        "schema": schema.model_json_schema(),
                    },
                },
            )
        else:
            model = os.getenv("MODEL", "qwen3:4b")
            url = os.getenv("OLLAMA_URL", "http://localhost:11434") + "/api/generate"
            headers = {}
            payload = dict(
                model=model,
                prompt=prompt,
                think=False,
                stream=False,
                format=schema.model_json_schema(),
                options=dict(temperature=0, num_ctx=4096, num_predict=500),
            )
        for attempt in range(2):
            try:
                response = httpx.post(
                    url, json=payload, headers=headers, timeout=60 if headers else 240
                )
                response.raise_for_status()
                data = response.json()
                if provider == "groq":
                    content = data["choices"][0]["message"]["content"]
                    tokens = data["usage"]
                    inp, out = tokens["prompt_tokens"], tokens["completion_tokens"]
                else:
                    content = data["response"]
                    inp, out = (
                        data.get("prompt_eval_count", 0),
                        data.get("eval_count", 0),
                    )
                lead = schema.model_validate_json(content)
                return lead, dict(
                    provider=provider,
                    model=model,
                    input_tokens=inp,
                    output_tokens=out,
                    api_cost_usd=0 if provider == "ollama" else None,
                    prior_errors=failures,
                )
            except (
                httpx.HTTPError,
                ValueError,
                KeyError,
                IndexError,
                TypeError,
            ) as exc:
                status = (
                    exc.response.status_code
                    if isinstance(exc, httpx.HTTPStatusError)
                    else None
                )
                failures.append(f"{provider} {status or type(exc).__name__}")
                if status in (400, 401, 403, 404):
                    break
                if not attempt:
                    time.sleep(2)
    raise RuntimeError(", ".join(failures))
