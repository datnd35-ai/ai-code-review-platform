from __future__ import annotations

import os
from typing import Any

from agent_engine.context.context_builder import ContextBuilder
from agent_engine.harness.agent_state import AgentState
from agent_engine.llm.openai_provider import OpenAIProvider
from agent_engine.llm.provider import LLMProvider
from agent_engine.reviewers.logic_reviewer import LogicReviewer
from agent_engine.reviewers.prompts import build_user_prompt, reviewer_prompts
from agent_engine.reviewers.quality_reviewer import QualityReviewer
from agent_engine.reviewers.security_reviewer import SecurityReviewer
from agent_engine.validators.review_validator import ReviewValidator


class ReviewAgent:
    """Domain agent that performs one full pull-request review."""

    def __init__(
        self,
        context_builder: ContextBuilder | None = None,
        llm_provider: LLMProvider | None = None,
        validator: ReviewValidator | None = None,
        model_name: str | None = None,
    ) -> None:
        self.context_builder = context_builder or ContextBuilder()
        self.llm_provider = llm_provider or self._provider_from_env(model_name=model_name)
        self.validator = validator or ReviewValidator()
        self.fallback_reviewers = [LogicReviewer(), SecurityReviewer(), QualityReviewer()]

    def step(self, state: AgentState) -> AgentState:
        if state.status in {"completed", "failed"}:
            return state

        state.context = self.context_builder.build(state.task)
        state.metadata.setdefault("run_id", state.run_id)
        state.metadata.setdefault("context", {
            "chars": state.context.get("context_chars", 0),
            "budget": state.context.get("context_budget", 0),
            "truncated": state.context.get("context_truncated", False),
            "diff_parse_errors": len(state.context.get("parsed_diff", {}).get("errors", [])),
        })
        state.messages.append({"role": "system", "content": "Review run initialized", "run_id": state.run_id})
        raw_findings: list[dict[str, Any]] = []

        if self.llm_provider is not None:
            llm_metadata = {
                "model": None,
                "total_latency_ms": 0,
                "total_prompt_tokens": 0,
                "total_completion_tokens": 0,
                "total_tokens": 0,
            }
            for prompt_config in reviewer_prompts():
                user_prompt = build_user_prompt(
                    state.context,
                    reviewer_name=prompt_config["name"],
                    focus=prompt_config["focus"],
                )

                state.messages.append({"role": "assistant", "name": prompt_config["name"], "content": user_prompt})
                try:
                    response = self.llm_provider.generate_structured(
                        system_prompt=prompt_config["system_prompt"],
                        user_prompt=user_prompt,
                    )
                except Exception as exc:  # noqa: BLE001
                    state.errors.append(
                        f"LLM reviewer '{prompt_config['name']}' failed: {exc}"
                    )
                    continue

                llm_metadata["model"] = response.model
                llm_metadata["total_latency_ms"] += response.latency_ms
                llm_metadata["total_prompt_tokens"] += response.usage.prompt_tokens
                llm_metadata["total_completion_tokens"] += response.usage.completion_tokens
                llm_metadata["total_tokens"] += response.usage.total_tokens

                state.messages.append({"role": "assistant", "name": prompt_config["name"], "content": response.payload})
                findings = response.payload.get("findings", [])
                if isinstance(findings, list):
                    for finding in findings:
                        if isinstance(finding, dict):
                            finding.setdefault("reviewer", prompt_config["name"])
                            raw_findings.append(finding)

            state.metadata["llm"] = llm_metadata
        else:
            for reviewer in self.fallback_reviewers:
                review_method = getattr(reviewer, "review", None)
                if callable(review_method):
                    raw_findings.extend(review_method(state.context))

        state.findings = self.validator.validate(raw_findings, context=state.context)
        state.metadata["review"] = {"finding_count": len(state.findings), "failed_reviewers": len(state.errors)}
        state.status = "completed"
        state.messages.append({"role": "assistant", "content": {"status": "completed", "findings": len(state.findings)}})
        return state

    def _provider_from_env(self, model_name: str | None = None) -> LLMProvider | None:
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            return None

        timeout_raw = os.getenv("AI_LLM_TIMEOUT_SECONDS", "45")
        retries_raw = os.getenv("AI_LLM_MAX_RETRIES", "1")
        retry_on_timeout_raw = os.getenv("AI_LLM_RETRY_ON_TIMEOUT", "false")

        timeout_seconds = _safe_float(timeout_raw, default=45.0)
        max_retries = _safe_int(retries_raw, default=1)
        retry_on_timeout = _safe_bool(retry_on_timeout_raw, default=False)

        return OpenAIProvider(
            api_key=api_key,
            model=model_name or os.getenv("AI_LLM_MODEL", "gpt-4o-mini"),
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
            retry_on_timeout=retry_on_timeout,
        )


def _safe_int(raw_value: str, default: int) -> int:
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return default


def _safe_float(raw_value: str, default: float) -> float:
    try:
        return float(raw_value)
    except (TypeError, ValueError):
        return default


def _safe_bool(raw_value: str, default: bool) -> bool:
    normalized = str(raw_value).strip().lower()
    if normalized in {"1", "true", "yes", "y", "on"}:
        return True
    if normalized in {"0", "false", "no", "n", "off"}:
        return False
    return default
