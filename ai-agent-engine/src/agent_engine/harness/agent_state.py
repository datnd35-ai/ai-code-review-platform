from dataclasses import dataclass, field
from typing import Any
from uuid import uuid4


@dataclass
class AgentState:
    """Mutable state shared across the full review execution."""
    task: dict[str, Any]
    context: dict[str, Any] = field(default_factory=dict)
    findings: list[dict[str, Any]] = field(default_factory=list)
    status: str = "initialized"
    iterations: int = 0
    errors: list[str] = field(default_factory=list)
    metadata: dict[str, Any] = field(default_factory=dict)
    messages: list[dict[str, Any]] = field(default_factory=list)
    run_id: str = field(default_factory=lambda: str(uuid4()))


__all__ = ["AgentState"]
