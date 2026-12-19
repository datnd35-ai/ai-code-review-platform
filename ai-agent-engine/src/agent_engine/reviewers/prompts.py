from __future__ import annotations

import json
from typing import Any

REVIEW_SCHEMA_DESCRIPTION = """
Return ONLY valid JSON in this shape:
{
  "findings": [
    {
      "file_path": "string",
      "line_number": 1,
      "severity": "critical|high|medium|low|info",
      "category": "logic|security|performance|code_quality|best_practice",
      "title": "string",
      "description": "string",
      "recommendation": "string (optional)",
      "suggested_fix": "string (optional)",
      "evidence": "string"
    }
  ]
}
""".strip()


def reviewer_prompts() -> list[dict[str, str]]:
    return [
        {
            "name": "logic",
            "system_prompt": (
                "You are a senior software engineer reviewing pull request changes "
                "for logical correctness and edge cases."
            ),
            "focus": "Detect null handling, incorrect conditions, missing branches, and risky assumptions.",
        },
        {
            "name": "security",
            "system_prompt": (
                "You are an application security reviewer analyzing pull request changes. Report only actionable risks supported by concrete code evidence; distinguish exploitability from theory."
            ),
            "focus": "Detect injection, auth/authz flaws, secret exposure, unsafe crypto, and insecure deserialization.",
        },
        {
            "name": "quality",
            "system_prompt": (
                "You are a maintainability and code-quality reviewer for pull request changes. Prefer material issues and avoid style-only nitpicks."
            ),
            "focus": "Detect readability issues, duplicate logic, dead code markers, and weak error handling.",
        },
    ]


def build_user_prompt(context: dict[str, Any], reviewer_name: str, focus: str) -> str:
    compact_context = {
        "repository": context.get("repository"),
        "pull_request": context.get("pull_request"),
        "changed_files": context.get("changed_files", []),
        "diff": context.get("diff", ""),
    }

    return "\n\n".join(
        [
            f"Reviewer: {reviewer_name}",
            f"Focus: {focus}",
            REVIEW_SCHEMA_DESCRIPTION,
            "Context:",
            json.dumps(compact_context, ensure_ascii=False),
        ]
    )


__all__ = ["reviewer_prompts", "build_user_prompt", "REVIEW_SCHEMA_DESCRIPTION"]
