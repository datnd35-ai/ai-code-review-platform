"""Guarded tool execution with per-run limits, IDs and repeat protection."""
from __future__ import annotations

import concurrent.futures
import time
from typing import Any

from agent_engine.tools.registry import ToolRegistry


class ToolExecutor:
    def __init__(self, registry: ToolRegistry, *, max_calls: int = 12, timeout_seconds: float = 10.0) -> None:
        self.registry = registry
        self.max_calls = max_calls
        self.timeout_seconds = timeout_seconds
        self.calls = 0
        self._seen: set[tuple[str, str]] = set()
        self.logs: list[dict[str, Any]] = []

    def reset(self) -> None:
        self.calls = 0
        self._seen.clear()
        self.logs.clear()

    def execute(self, name: str, payload: dict[str, Any], *, call_id: str | None = None) -> dict[str, Any]:
        import json
        cid = call_id or f"tool-{self.calls + 1}"
        key = (name, json.dumps(payload, sort_keys=True, default=str))
        started = time.monotonic()
        if self.calls >= self.max_calls:
            return self._error(cid, name, "max_tool_calls", "Tool call limit reached", started)
        if key in self._seen:
            return self._error(cid, name, "repeated_call", "Repeated identical tool call blocked", started)
        self.calls += 1
        self._seen.add(key)
        try:
            pool = concurrent.futures.ThreadPoolExecutor(max_workers=1)
            future = pool.submit(self.registry.execute, name, payload)
            try:
                result = future.result(timeout=self.timeout_seconds)
            finally:
                pool.shutdown(wait=False, cancel_futures=True)
            elapsed = int((time.monotonic() - started) * 1000)
            record = {"call_id": cid, "tool": name, "duration_ms": elapsed, "ok": bool(result.get("ok", True))}
            self.logs.append(record)
            return {"call_id": cid, "tool": name, "result": result, "duration_ms": elapsed}
        except concurrent.futures.TimeoutError:
            return self._error(cid, name, "timeout", "Tool execution timed out", started)
        except Exception as exc:  # noqa: BLE001
            return self._error(cid, name, "tool_failed", f"Tool execution failed: {type(exc).__name__}", started)

    def _error(self, call_id: str, name: str, code: str, message: str, started: float) -> dict[str, Any]:
        elapsed = int((time.monotonic() - started) * 1000)
        self.logs.append({"call_id": call_id, "tool": name, "duration_ms": elapsed, "ok": False, "error": code})
        return {"call_id": call_id, "tool": name, "result": {"ok": False, "error": {"code": code, "message": message}}, "duration_ms": elapsed}
