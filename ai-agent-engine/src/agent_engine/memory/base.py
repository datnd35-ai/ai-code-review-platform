from dataclasses import dataclass, field
from typing import Any


@dataclass
class ExecutionMemory:
    task_id: str
    state: dict[str, Any] = field(default_factory=dict)


@dataclass
class ReviewMemory:
    repository: str
    pull_request_id: str
    findings: list[dict[str, Any]] = field(default_factory=list)


@dataclass
class RepositoryMemory:
    repository: str
    conventions: dict[str, Any] = field(default_factory=dict)
