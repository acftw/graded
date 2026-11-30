"""Collect model answers through an OpenAI-compatible chat API (OpenRouter by default).

Set GRADED_API_KEY (or OPENROUTER_API_KEY). To use another OpenAI-compatible service,
set GRADED_API_BASE, e.g. https://api.openai.com/v1. Only the standard library is used.

Each answer is saved verbatim with the model name the service reports, the date and the
sampling settings, so anyone can see exactly how it was produced.
"""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.request

DEFAULT_BASE = "https://openrouter.ai/api/v1"


class CollectError(RuntimeError):
    pass


def api_key() -> str:
    key = os.environ.get("GRADED_API_KEY") or os.environ.get("OPENROUTER_API_KEY")
    if not key:
        raise CollectError(
            "No API key. Set GRADED_API_KEY (or OPENROUTER_API_KEY), or paste answers from a chat app "
            "with `graded bench paste`."
        )
    return key


def ask(prompt: str, model: str, temperature: float, timeout: float = 300.0) -> tuple[str, str]:
    """Send one prompt in a fresh conversation. Returns (answer text, model name reported)."""
    base = os.environ.get("GRADED_API_BASE", DEFAULT_BASE).rstrip("/")
    body = json.dumps(
        {"model": model, "messages": [{"role": "user", "content": prompt}], "temperature": temperature}
    ).encode()
    request = urllib.request.Request(
        f"{base}/chat/completions",
        data=body,
        headers={
            "Authorization": f"Bearer {api_key()}",
            "Content-Type": "application/json",
            "X-Title": "graded benchmark",
        },
    )
    last_error = ""
    for attempt in range(3):
        try:
            with urllib.request.urlopen(request, timeout=timeout) as response:
                data = json.load(response)
            break
        except urllib.error.HTTPError as exc:
            last_error = f"HTTP {exc.code}: {exc.read().decode(errors='replace')[:300]}"
            if exc.code not in (408, 429, 500, 502, 503, 504):
                raise CollectError(last_error) from exc
        except (urllib.error.URLError, TimeoutError) as exc:
            last_error = str(exc)
        time.sleep(2 * (attempt + 1))
    else:
        raise CollectError(f"gave up after 3 tries: {last_error}")
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise CollectError(f"unexpected response: {json.dumps(data)[:300]}") from exc
    if not text or not text.strip():
        raise CollectError("the model returned an empty answer")
    return text, data.get("model") or model
