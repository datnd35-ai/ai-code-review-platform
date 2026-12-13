from agent_engine.agents.review_agent import ReviewAgent
from agent_engine.harness.agent_state import AgentState
from agent_engine.llm.provider import LLMResponse, LLMUsage


class MockProvider:
    def __init__(self) -> None:
        self.calls = 0

    def generate_structured(self, *, system_prompt: str, user_prompt: str) -> LLMResponse:
        self.calls += 1

        return LLMResponse(
            payload={
                "findings": [
                    {
                        "file_path": "app.py",
                        "line_number": 1,
                        "severity": "high",
                        "category": "security",
                        "title": "Unsafe eval usage",
                        "description": "User-controlled input reaches eval.",
                        "recommendation": "Replace eval with safe parser.",
                        "suggested_fix": "Use json.loads for trusted JSON only.",
                        "evidence": "eval(user_input) found in diff",
                    },
                    {
                        "file_path": "missing.py",
                        "line_number": 1,
                        "severity": "high",
                        "category": "security",
                        "title": "Should be filtered",
                        "description": "File not changed in PR.",
                    },
                ]
            },
            model="mock-model",
            latency_ms=35,
            usage=LLMUsage(prompt_tokens=10, completion_tokens=5, total_tokens=15),
        )


def test_review_agent_uses_llm_and_validates_findings() -> None:
    provider = MockProvider()
    agent = ReviewAgent(llm_provider=provider)

    state = AgentState(
        task={
            "repository": "datnd35/ai-code-review-platform",
            "pull_request": 42,
            "diff": "+++ b/app.py\n+value = eval(user_input)",
        }
    )

    result = agent.step(state)

    assert result.status == "completed"
    assert provider.calls == 3  # logic + security + quality prompts
    assert len(result.findings) == 3
    assert all(f["file_path"] == "app.py" for f in result.findings)
    assert result.metadata["llm"]["model"] == "mock-model"
    assert result.metadata["llm"]["total_tokens"] == 45
