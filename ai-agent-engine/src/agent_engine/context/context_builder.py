"""Diff-first context construction with parsing, ranking and a hard character budget."""
from __future__ import annotations

from typing import Any

from agent_engine.context.diff_parser import parse_diff


class ContextBuilder:
    def __init__(self, *, max_context_chars: int = 60_000) -> None:
        self.max_context_chars = max_context_chars

    def build(self, task: dict[str, Any]) -> dict[str, Any]:
        diff = str(task.get("diff", ""))
        parsed = parse_diff(diff)
        changed_files = sorted(set([f.path for f in parsed.files if f.path] + [line[6:].strip() for line in diff.splitlines() if line.startswith("+++ b/")]))
        changed_line_numbers = parsed.changed_line_numbers()
        # Keep the complete diff whenever possible; never let supplemental context displace it.
        budget = self.max_context_chars
        diff_text = diff[:budget]
        truncated = len(diff) > budget
        related = task.get("related_context", [])
        selected: list[dict[str, Any]] = []
        used = len(diff_text)
        if isinstance(related, list):
            ranked = sorted((x for x in related if isinstance(x, dict)),
                            key=lambda x: (-int(x.get("relevance", 0)), str(x.get("path", ""))))
            seen: set[str] = set(changed_files)
            for item in ranked:
                path = str(item.get("path", ""))
                content = str(item.get("content", ""))
                if not path or path in seen:
                    continue
                seen.add(path)
                entry = {"path": path, "content": content}
                cost = len(str(entry))
                if used + cost > budget:
                    truncated = True
                    continue
                selected.append(entry)
                used += cost
        return {
            "repository": task.get("repository"), "pull_request": task.get("pull_request"),
            "diff": diff_text, "changed_files": changed_files,
            "changed_line_numbers": changed_line_numbers, "labels": task.get("labels", []),
            "parsed_diff": {"file_count": len(parsed.files), "errors": parsed.errors,
                            "files": [{"path": f.path, "change_type": f.change_type,
                                      "added_lines": f.added_lines(), "deleted_lines": f.deleted_lines()}
                                     for f in parsed.files]},
            "related_context": selected, "context_chars": used, "context_budget": budget,
            "context_truncated": truncated,
        }


__all__ = ["ContextBuilder"]
