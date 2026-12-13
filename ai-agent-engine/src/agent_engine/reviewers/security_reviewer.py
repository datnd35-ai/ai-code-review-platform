from typing import Any


RISKY_PATTERNS = ("eval(", "exec(", "md5(", "password=")


class SecurityReviewer:
    name = "security"

    def review(self, context: dict[str, Any]) -> list[dict[str, Any]]:
        findings: list[dict[str, Any]] = []
        diff_text = str(context.get("diff", ""))
        changed_files = context.get("changed_files", [])
        file_path = changed_files[0] if changed_files else "unknown"
        line_numbers = context.get("changed_line_numbers", {}).get(file_path, [1])
        line_number = line_numbers[0] if line_numbers else 1

        for pattern in RISKY_PATTERNS:
            if pattern in diff_text:
                findings.append(
                    {
                        "reviewer": self.name,
                        "file_path": file_path,
                        "line_number": line_number,
                        "severity": "high",
                        "category": "security",
                        "title": f"Potentially unsafe pattern: {pattern}",
                        "description": "Detected risky token in patch; please verify secure alternative.",
                        "recommendation": "Use safer alternatives and apply strict input validation.",
                        "evidence": f"Pattern `{pattern}` was found in PR diff.",
                    }
                )

        return findings
