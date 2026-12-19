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
        self.tool_executor.reset()
        state = AgentState(task=task)
        repo_root = task.get("repo_root")
        if isinstance(repo_root, str) and repo_root.strip():
            try:
                repo = RepositoryAccess(repo_root)
                for tool in build_repository_tools(repo):
                    if self.tool_registry.get(tool.metadata.name) is None:
                        self.tool_registry.register(tool)
                # Retrieve limited adjacent context before model review; diff remains first.
                related: list[dict[str, Any]] = []
                for path in [f.path for f in parse_diff(str(task.get("diff", ""))).files if f.path][:3]:
                    result = self.tool_executor.execute("get_file_content", {"path": path}, call_id=f"{state.run_id}:file:{path}")
                    payload = result.get("result", {})
                    if payload.get("ok"):
                        related.append({"path": path, "content": payload.get("data", {}).get("content", ""), "relevance": 100})
                    tests = self.tool_executor.execute("find_related_tests", {"path": path, "max_results": 3}, call_id=f"{state.run_id}:tests:{path}")
                    test_payload = tests.get("result", {})
                    if test_payload.get("ok"):
                        for item in test_payload.get("data", {}).get("tests", [])[:2]:
                            file_result = self.tool_executor.execute("get_file_content", {"path": item["path"]}, call_id=f"{state.run_id}:test:{item['path']}")
                            file_payload = file_result.get("result", {})
                            if file_payload.get("ok"):
                                related.append({"path": item["path"], "content": file_payload.get("data", {}).get("content", ""), "relevance": item.get("score", 1)})
                task = {**task, "related_context": related}
                state.task = task
                state.metadata["tools"] = {"available": self.tool_registry.list_tools(), "calls": self.tool_executor.logs}
            except RepositoryAccessError as exc:
                state.errors.append(f"Repository context unavailable: {exc.code}")
        final_state = self.loop.run(state)
        return {
            "status": final_state.status,
            "iterations": final_state.iterations,
            "findings": final_state.findings,
            "errors": final_state.errors,
            "context": final_state.context,
            "metadata": final_state.metadata,
            "run_id": final_state.run_id,
            "messages": final_state.messages,
        }
