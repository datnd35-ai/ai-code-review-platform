from typing import Any

from agent_engine.workflows.review_workflow import ReviewWorkflow


def build_review_workflow() -> ReviewWorkflow:
    """Backward-compatible builder that now returns the new ReviewWorkflow object."""
    return ReviewWorkflow()


def run_review_workflow(initial_state: dict[str, Any]) -> dict[str, Any]:
    return build_review_workflow().run(initial_state)
