from typing import Any

from agent_engine.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry) -> None:
        self.registry = registry

    def execute(self, name: str, payload: dict[str, Any]) -> dict[str, Any]:
        return self.registry.execute(name, payload)
