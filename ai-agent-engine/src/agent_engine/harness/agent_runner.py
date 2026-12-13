from typing import Any

from agent_engine.agents.review_agent import ReviewAgent
from agent_engine.harness.agent_loop import AgentLoop
from agent_engine.harness.agent_state import AgentState
from agent_engine.tools.executor import ToolExecutor
from agent_engine.tools.registry import ToolRegistry


class AgentRunner:
    """Top-level runner that wires tooling and review loop."""

    def __init__(
        self,
        tool_registry: ToolRegistry | None = None,
        max_iterations: int = 3,
        agent: ReviewAgent | None = None,
    ) -> None:
        self.tool_registry = tool_registry or ToolRegistry()
        self.tool_executor = ToolExecutor(self.tool_registry)
        self.loop = AgentLoop(agent=agent or ReviewAgent(), max_iterations=max_iterations)

    def run_review(self, task: dict[str, Any]) -> dict[str, Any]:
        state = AgentState(task=task)
        final_state = self.loop.run(state)
        return {
            "status": final_state.status,
            "iterations": final_state.iterations,
            "findings": final_state.findings,
            "errors": final_state.errors,
            "context": final_state.context,
        }
