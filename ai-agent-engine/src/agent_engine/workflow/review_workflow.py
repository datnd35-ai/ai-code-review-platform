from typing import Any

from agent_engine.workflow.graph import GraphWorkflow


DEFAULT_NODES = [
    "fetch_pr",
    "parse_diff",
    "classify_files",
    "build_context",
    "logic_review",
    "security_review",
    "quality_review",
    "validate_findings",
    "generate_report",
]


def build_review_workflow() -> GraphWorkflow:
    graph = GraphWorkflow()

    for node_name in DEFAULT_NODES:
        graph.add_node(node_name, lambda state, n=node_name: {**state, "last_node": n})

    for i in range(len(DEFAULT_NODES) - 1):
        graph.add_edge(DEFAULT_NODES[i], DEFAULT_NODES[i + 1])

    return graph


def run_review_workflow(initial_state: dict[str, Any]) -> dict[str, Any]:
    graph = build_review_workflow()
    return graph.run(start="fetch_pr", state=initial_state)
