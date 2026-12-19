from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Any


@dataclass
class ToolMetadata:
    name: str
    description: str
    input_schema: dict[str, Any] | None = None


class BaseTool(ABC):
    metadata: ToolMetadata

    @abstractmethod
    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        raise NotImplementedError
