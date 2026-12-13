from typing import Any


class QualityReviewer:
    name = "quality"

    def review(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []
        diff_text = str(context.get("diff", ""))
        changed_files = context.get("changed_files", [])
        file_path = changed_files[0] if changed_files else "unknown"
        line_numbers = context.get("changed_line_numbers", {}).get(file_path, [1])
        line_number = line_numbers[0] if line_numbers else 1
        if "TODO" in diff_text or "FIXME" in diff_text:
            findings.append(
                {
                    "reviewer": self.name,
                    "file_path": file_path,
                    "line_number": line_number,
                    "severity": "medium",
                    "category": "code_quality",
                    "title": "Temporary marker found in diff",
                    "description": "Found TODO/FIXME token in patch. Consider resolving before merge.",
                    "recommendation": "Resolve TODO/FIXME or track it with an issue before merge.",
                    "evidence": "Found TODO/FIXME token in changed lines.",
                }
            )
        return findings
