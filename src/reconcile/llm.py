"""Provider configuration for consent-gated structured model calls."""

from __future__ import annotations

import os
from typing import Any

from pydantic import BaseModel


class ModelConfigurationError(RuntimeError):
    """Raised when the selected model provider is not configured."""


def get_setting(name: str) -> str:
    value = os.getenv(name, "").strip()
    if value:
        return value
    try:
        import streamlit as st

        return str(st.secrets.get(name, "")).strip()
    except Exception:
        return ""


def get_llm_provider() -> str:
    provider = (get_setting("LLM_PROVIDER") or "openai").casefold()
    if provider not in {"openai", "ollama"}:
        raise ModelConfigurationError("LLM_PROVIDER must be set to 'openai' or 'ollama'.")
    return provider


def get_llm_model(provider: str, model: str | None = None) -> str:
    if model:
        return model
    setting_name = "OLLAMA_MODEL" if provider == "ollama" else "OPENAI_MODEL"
    configured_model = get_setting(setting_name)
    if not configured_model:
        raise ModelConfigurationError(f"Set {setting_name} before using the {provider} model.")
    return configured_model


def get_llm_client(provider: str | None = None) -> Any:
    selected_provider = provider or get_llm_provider()
    try:
        from openai import OpenAI
    except ImportError as exc:
        raise ModelConfigurationError("Install the OpenAI SDK to use configured model providers.") from exc

    if selected_provider == "ollama":
        base_url = get_setting("OLLAMA_BASE_URL") or "http://localhost:11434/v1"
        base_url = base_url.rstrip("/")
        if not base_url.endswith("/v1"):
            base_url += "/v1"
        # The OpenAI-compatible client requires a non-empty key; local Ollama ignores it.
        return OpenAI(base_url=base_url, api_key="ollama")

    api_key = get_setting("OPENAI_API_KEY")
    if not api_key:
        raise ModelConfigurationError("Configure OPENAI_API_KEY in the environment or Streamlit secrets.")
    return OpenAI(api_key=api_key)


def parse_structured_response(
    *,
    client: Any,
    provider: str,
    model: str,
    schema: type[BaseModel],
    system_prompt: str,
    user_prompt: str,
) -> Any:
    """Return a parsed Pydantic response using the provider's supported endpoint."""
    if provider == "ollama":
        response = client.beta.chat.completions.parse(
            model=model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format=schema,
            temperature=0,
        )
        choices = getattr(response, "choices", [])
        if not choices:
            return None
        message = getattr(choices[0], "message", None)
        return getattr(message, "parsed", None)

    response = client.responses.parse(
        model=model,
        input=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_prompt},
        ],
        text_format=schema,
        store=False,
    )
    return getattr(response, "output_parsed", None)
