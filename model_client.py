"""Thin model client. One function, two providers.

Default: Gemini (google-genai SDK) — the same SDK as the M1 practice agent.
Swap: set AGENT_PROVIDER=openai + AGENT_BASE_URL + AGENT_MODEL for an
OpenAI-compatible endpoint (e.g. Azure OpenAI). Only this file changes.
"""
from config import api_key, base_url, model, provider


def chat(messages):
    """messages: [{"role": "user"|"model", "content": str}]. Returns reply text."""
    if provider() == "openai":
        return _chat_openai(messages)
    return _chat_gemini(messages)


def _chat_gemini(messages):
    from google import genai
    import time

    client = genai.Client(api_key=api_key())
    history = []
    for m in messages:
        role = "user" if m["role"] == "user" else "model"
        history.append({"role": role, "parts": [{"text": m["content"]}]})
    # The free tier 503s under load; retry a few times instead of dying.
    last = None
    for wait in (5, 15, 30):
        try:
            resp = client.models.generate_content(model=model(), contents=history)
            return resp.text or ""
        except Exception as exc:
            last = exc
            msg = str(exc)
            if "503" not in msg and "429" not in msg and "overload" not in msg.lower():
                raise
            print(f"Model overloaded, retrying in {wait}s ...")
            time.sleep(wait)
    raise last


def _chat_openai(messages):
    from openai import OpenAI

    client = OpenAI(api_key=api_key(), base_url=base_url() or None)
    mapped = [
        {
            "role": "assistant" if m["role"] == "model" else m["role"],
            "content": m["content"],
        }
        for m in messages
    ]
    resp = client.chat.completions.create(model=model(), messages=mapped)
    return resp.choices[0].message.content or ""
