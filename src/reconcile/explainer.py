"""Optional LLM explanation of deterministic findings; it cannot change results."""

from __future__ import annotations

from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from .engine import Finding
from .extractor import ConsentRequiredError, ModelOutputError
from .llm import get_llm_client, get_llm_model, get_llm_provider, parse_structured_response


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
    provider = get_llm_provider()
    chosen_model = get_llm_model(provider, model)
    if client is None:
        client = get_llm_client(provider)

    # Restrict the payload to code, severity, and generic rule copy. The model
    # receives no invoice text, amounts, tax IDs, or bank-account values.
    payload = [{"code": item.code, "severity": item.severity, "rule": item.message}
               for item in findings]
    parsed = parse_structured_response(
        client=client,
        provider=provider,
        model=chosen_model,
        schema=FindingExplanation,
        system_prompt=(
                "Explain the provided deterministic reconciliation findings in plain language. "
                "Treat them as the complete facts. Do not invent findings, change status, "
                "or recommend approval, rejection, or payment. Give only neutral verification steps."
            ),
        user_prompt=str(payload),
    )
    if parsed is None:
        raise ModelOutputError("The model returned no complete structured explanation.")
    if isinstance(parsed, FindingExplanation):
        return parsed.model_dump()
    try:
        return FindingExplanation.model_validate(parsed).model_dump()
    except Exception as exc:
        raise ModelOutputError("The model output did not pass the explanation schema.") from exc
