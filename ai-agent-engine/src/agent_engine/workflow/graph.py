from collections.abc import Callable
from dataclasses import dataclass
from typing import Any


NodeCallable = Callable[[dict[str, Any]], dict[str, Any]]


@dataclass
class Edge:
    source: str
    target: str
    condition: Callable[[dict[str, Any]], bool] | None = None


class GraphWorkflow:
    """Lightweight graph workflow skeleton for extensibility (LangGraph-ready)."""

    def __init__(self) -> None:
        self.nodes: dict[str, NodeCallable] = {}
        self.edges: list[Edge] = []

    def add_node(self, name: str, node: NodeCallable) -> None:
        self.nodes[name] = node

    def add_edge(self, source: str, target: str, condition: Callable[[dict[str, Any]], bool] | None = None) -> None:
        self.edges.append(Edge(source=source, target=target, condition=condition))

    def run(self, start: str, state: dict[str, Any]) -> dict[str, Any]:
        current = start
        visited = set()

        while current in self.nodes:
            if current in visited:
                raise RuntimeError(f"Loop detected at node '{current}'")
            visited.add(current)

            state = self.nodes[current](state)
            transitions = [e for e in self.edges if e.source == current]
            next_node = None
            for edge in transitions:
                if edge.condition is None or edge.condition(state):
                    next_node = edge.target
                    break

            if next_node is None:
                break

            current = next_node

        return state
