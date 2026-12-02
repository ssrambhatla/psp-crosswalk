"""Configuration from environment variables only.

No secrets in code, no secrets in git. The agent fails closed if the
API key is missing when it actually tries to call a model.
"""
import os


def api_key() -> str:
    key = os.environ.get("AGENT_API_KEY", "")
    if not key:
        raise RuntimeError("Missing AGENT_API_KEY env var.")
    return key


def provider() -> str:
    # "gemini" (default) or "openai" (any OpenAI-compatible endpoint).
    return os.environ.get("AGENT_PROVIDER", "gemini").lower()


def model() -> str:
    if provider() == "openai":
        return os.environ.get("AGENT_MODEL", "gpt-4o-mini")
    return os.environ.get("AGENT_MODEL", "gemini-3.8-flash")


def base_url() -> str:
    # Only used with AGENT_PROVIDER=openai, e.g. an Azure OpenAI endpoint.
    return os.environ.get("AGENT_BASE_URL", "")


PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
INPUTS_DIR = os.path.join(PROJECT_ROOT, "inputs")
OUTPUTS_DIR = os.path.join(PROJECT_ROOT, "outputs")
SPECS_DIR = os.path.join(PROJECT_ROOT, "openspec", "specs")
