from dataclasses import dataclass
from typing import Any

from agent_engine.harness.agent_loop import AgentLoop as HarnessAgentLoop
from agent_engine.harness.agent_state import AgentState
from agent_engine.tools.registry import ToolRegistry


@dataclass
class AgentResult:
    status: str
    output: dict[str, Any]


class AgentLoop:
    """Backward-compatible wrapper around the new harness AgentLoop."""

    def __init__(self, tool_registry: ToolRegistry, max_iterations: int = 10) -> None:
        from agent_engine.agents.review_agent import ReviewAgent

        self.tool_registry = tool_registry
        self.max_iterations = max_iterations
        self._loop = HarnessAgentLoop(agent=ReviewAgent(), max_iterations=max_iterations)

    def run(self, task: dict[str, Any]) -> AgentResult:
        state = AgentState(task=task)
        final_state = self._loop.run(state)
        return AgentResult(
            status=final_state.status,
            output={
                "task": final_state.task,
                "iterations": final_state.iterations,
                "findings": final_state.findings,
                "errors": final_state.errors,
            },
        )
