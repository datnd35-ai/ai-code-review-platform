from dataclasses import dataclass
from typing import Any

from agent_engine.tools.registry import ToolRegistry


@dataclass
class AgentResult:
    status: str
    output: dict[str, Any]


class AgentLoop:
    """Lightweight agent loop skeleton for Phase 1."""

    def __init__(self, tool_registry: ToolRegistry, max_iterations: int = 10) -> None:
        self.tool_registry = tool_registry
        self.max_iterations = max_iterations

    def run(self, task: dict[str, Any]) -> AgentResult:
        return AgentResult(status="initialized", output={"task": task, "iterations": 0})
