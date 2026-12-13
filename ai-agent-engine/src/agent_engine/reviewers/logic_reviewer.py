from typing import Any


class LogicReviewer:
    name = "logic"

    def review(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []
        changed_files = context.get("changed_files", [])
        if not changed_files:
            findings.append(
                {
                    "reviewer": self.name,
                    "file_path": "unknown",
                    "line_number": 1,
                    "severity": "low",
                    "category": "logic",
                    "title": "No changed files detected",
                    "description": "Diff payload does not include file headers, so logic coverage is limited.",
                    "evidence": "No +++ b/<file> headers were found in diff.",
                }
            )
        return findings
