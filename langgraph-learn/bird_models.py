"""
Model provider abstraction — the second half of "swap without touching code."

A model spec is a plain string: either a bare model name (assumed OpenAI,
e.g. "gpt-4o") or a "provider:model" pair (e.g. "anthropic:claude-sonnet-5",
"google_genai:gemini-2.5-pro"). get_chat_model() resolves either form to a
LangChain BaseChatModel via init_chat_model(), so bird_agents.py never
hardcodes a provider's SDK — swapping GPT for Claude for a local model is a
CLI string, not a code change.
"""

from __future__ import annotations

try:
    # Windows-specific workaround: langchain_core lazily imports transformers
    # (for a tokenizer fallback) the first time any BaseChatModel is touched, and
    # transformers eagerly imports torch. If some other native extension already
    # loaded in the process has grabbed a conflicting copy of a shared DLL first,
    # torch's own DLL init can fail (WinError 1114) — but only intermittently,
    # depending on import order. Importing torch here, first, on its own makes
    # that race disappear in practice. No-op (and harmless) if torch isn't installed.
    import torch  # noqa: F401
except Exception:
    pass

from langchain.chat_models import init_chat_model
from langchain_core.language_models import BaseChatModel

DEFAULT_PROVIDER = "openai"

_MISSING_PACKAGE_HINT = {
    "openai": "langchain-openai",
    "anthropic": "langchain-anthropic",
    "google_genai": "langchain-google-genai",
    "groq": "langchain-groq",
}

# Not every model accepts a custom temperature — some newer models manage sampling
# internally and reject the param outright. Discovered live via a 400 from
# claude-sonnet-5 ("`temperature` is deprecated for this model."). Rather than assume
# every provider/model has a uniform parameter surface, keep a small denylist and
# omit the kwarg entirely for models known to reject it.
_NO_CUSTOM_TEMPERATURE = {
    ("anthropic", "claude-sonnet-5"),
}


def parse_model_spec(spec: str) -> tuple[str, str]:
    """Split "provider:model" into (provider, model); a bare "model" defaults to openai."""
    if ":" in spec:
        provider, model = spec.split(":", 1)
        return provider.strip(), model.strip()
    return DEFAULT_PROVIDER, spec.strip()


def get_chat_model(spec: str, temperature: float = 0, **kwargs) -> BaseChatModel:
    """Resolve a model spec string to a chat model, regardless of provider."""
    provider, model = parse_model_spec(spec)
    if (provider, model) not in _NO_CUSTOM_TEMPERATURE:
        kwargs["temperature"] = temperature
    try:
        return init_chat_model(model, model_provider=provider, **kwargs)
    except ImportError as exc:
        package = _MISSING_PACKAGE_HINT.get(provider, f"langchain-{provider}")
        raise ImportError(
            f"Model provider '{provider}' isn't installed. Run `pip install {package}` "
            f"and add the matching API key to .env, then retry."
        ) from exc
