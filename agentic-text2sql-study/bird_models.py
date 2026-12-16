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
# claude-sonnet-5 ("`temperature` is deprecated for this model."). Every current
# Claude model (Opus 5.5, Sonnet 5.5, Haiku 5.5, Fable 5.x, ...) rejects non-default
# sampling parameters, so temperature is omitted for the whole Anthropic provider.
# Consequence for experiments: on Claude, every agent runs at the model's default
# sampling — "temperature 0" agents are not greedy, and self_consistency's
# higher-temperature sampling is not distinct from the others. Report this.
_NO_CUSTOM_TEMPERATURE_PROVIDERS = {"anthropic"}

# Current Claude models always think before answering, and thinking tokens count
# toward max_tokens; a low limit truncates the answer (an empty or partial SQL).
_DEFAULT_MAX_TOKENS = {"anthropic": 16000}


def temperature_supported(spec: str) -> bool:
    return parse_model_spec(spec)[0] not in _NO_CUSTOM_TEMPERATURE_PROVIDERS


# ---------------------------------------------------------------------------
# COST METERING — every LLM response is passed through record_usage() (agents
# call it via their _token_count helper), so the harness can attribute exact
# input/output tokens and dollars to each question and enforce a budget.
# ---------------------------------------------------------------------------

# USD per 1M tokens: (input, output). Cached-input discounts are deliberately
# ignored, so cost estimates are an upper bound — safe for budgeting.
# gpt-4o: from memory of OpenAI's list price, NOT verified — check your billing
# page and override with --price_in/--price_out if it differs.
# claude-haiku-5-5: Anthropic list price (prompts up to 100K tokens).
PRICES_PER_MTOK: dict[str, tuple[float, float]] = {
    "openai:gpt-4o": (2.50, 10.00),
    "anthropic:claude-haiku-5-5": (0.10, 0.50),
    "anthropic:claude-sonnet-5-5": (2.00, 10.00),
    "anthropic:claude-opus-5-5": (4.00, 20.00),
}

TOKEN_METER = {"input": 0, "output": 0}


def record_usage(resp) -> int:
    """Add one LLM response's token usage to TOKEN_METER; return its total tokens."""
    usage = getattr(resp, "usage_metadata", None) or {}
    TOKEN_METER["input"] += usage.get("input_tokens", 0)
    TOKEN_METER["output"] += usage.get("output_tokens", 0)
    return usage.get("total_tokens", 0)


def price_for(spec: str) -> tuple[float, float] | None:
    provider, model = parse_model_spec(spec)
    return PRICES_PER_MTOK.get(f"{provider}:{model}")


def cost_usd(spec: str, input_tokens: int, output_tokens: int, price: tuple[float, float] | None = None) -> float | None:
    price = price or price_for(spec)
    if price is None:
        return None
    return (input_tokens * price[0] + output_tokens * price[1]) / 1_000_000


def parse_model_spec(spec: str) -> tuple[str, str]:
    """Split "provider:model" into (provider, model); a bare "model" defaults to openai."""
    if ":" in spec:
        provider, model = spec.split(":", 1)
        return provider.strip(), model.strip()
    return DEFAULT_PROVIDER, spec.strip()


def get_chat_model(spec: str, temperature: float = 0, **kwargs) -> BaseChatModel:
    """Resolve a model spec string to a chat model, regardless of provider."""
    provider, model = parse_model_spec(spec)
    if provider not in _NO_CUSTOM_TEMPERATURE_PROVIDERS:
        kwargs["temperature"] = temperature
    if provider in _DEFAULT_MAX_TOKENS:
        kwargs.setdefault("max_tokens", _DEFAULT_MAX_TOKENS[provider])
    try:
        return init_chat_model(model, model_provider=provider, **kwargs)
    except ImportError as exc:
        package = _MISSING_PACKAGE_HINT.get(provider, f"langchain-{provider}")
        raise ImportError(
            f"Model provider '{provider}' isn't installed. Run `pip install {package}` "
            f"and add the matching API key to .env, then retry."
        ) from exc
