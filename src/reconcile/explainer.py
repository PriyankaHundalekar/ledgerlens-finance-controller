"""Optional LLM explanation of deterministic findings; it cannot change results."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .engine import Finding
from .extractor import ConsentRequiredError, ModelConfigurationError, ModelOutputError, get_setting


class FindingExplanation(BaseModel):
    model_config = ConfigDict(extra="forbid")
    summary: str
    review_steps: list[str] = Field(max_length=5)


def explain_findings(
    findings: list[Finding],
    *,
    confirmed_external_processing: bool,
    client: Any = None,
    model: str | None = None,
) -> dict[str, Any]:
    """Explain stable rule codes and generic messages; never pass raw amounts/accounts."""
    if not confirmed_external_processing:
        raise ConsentRequiredError("Explicit external-processing confirmation is required.")
    if not findings:
        return {"summary": "No configured rule exceptions were found.", "review_steps": []}
    chosen_model = model or get_setting("OPENAI_MODEL")
    if not chosen_model:
        raise ModelConfigurationError("Set OPENAI_MODEL before using the findings explainer.")
    if client is None:
        try:
            from openai import OpenAI
        except ImportError as exc:
            raise ModelConfigurationError("Install the optional OpenAI SDK to use explanations.") from exc
        api_key = get_setting("OPENAI_API_KEY")
        if not api_key:
            raise ModelConfigurationError("Configure OPENAI_API_KEY in the environment or Streamlit secrets.")
        client = OpenAI(api_key=api_key)

    # Restrict the payload to code, severity, and generic rule copy. The model
    # receives no invoice text, amounts, tax IDs, or bank-account values.
    payload = [{"code": item.code, "severity": item.severity, "rule": item.message}
               for item in findings]
    response = client.responses.parse(
        model=chosen_model,
        input=[
            {"role": "system", "content": (
                "Explain the provided deterministic reconciliation findings in plain language. "
                "Treat them as the complete facts. Do not invent findings, change status, "
                "or recommend approval, rejection, or payment. Give only neutral verification steps."
            )},
            {"role": "user", "content": str(payload)},
        ],
        text_format=FindingExplanation,
        store=False,
    )
    parsed = getattr(response, "output_parsed", None)
    if parsed is None:
        raise ModelOutputError("The model returned no complete structured explanation.")
    if isinstance(parsed, FindingExplanation):
        return parsed.model_dump()
    try:
        return FindingExplanation.model_validate(parsed).model_dump()
    except Exception as exc:
        raise ModelOutputError("The model output did not pass the explanation schema.") from exc
