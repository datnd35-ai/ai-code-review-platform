from typing import Any

from agent_engine.harness.agent_runner import AgentRunner


class ReviewWorkflow:
    """Workflow facade for review execution."""

    def __init__(self, runner: AgentRunner | None = None) -> None:
        self.runner = runner or AgentRunner()

    def run(self, task: dict[str, Any]) -> dict[str, Any]:
        return self.runner.run_review(task)


def run_review_workflow(initial_state: dict[str, Any]) -> dict[str, Any]:
    """Backward-compatible function-style entrypoint."""
    return ReviewWorkflow().run(initial_state)
