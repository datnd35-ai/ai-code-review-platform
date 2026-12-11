from agent_engine.tools.base import BaseTool, ToolMetadata
from agent_engine.tools.registry import ToolRegistry


class EchoTool(BaseTool):
    metadata = ToolMetadata(name="echo", description="Return payload")

    def run(self, payload: dict[str, object]) -> dict[str, object]:
        return {"echo": payload}


def test_registry_register_and_execute() -> None:
    registry = ToolRegistry()
    registry.register(EchoTool())

    result = registry.execute("echo", {"x": 1})

    assert result == {"echo": {"x": 1}}
    assert registry.list_tools() == ["echo"]
