from typing import Any


class ReviewValidator:
    REQUIRED_KEYS = {
        "file_path",
        "line_number",
        "severity",
        "category",
        "title",
        "description",
    }
    ALLOWED_SEVERITY = {"critical", "high", "medium", "low", "info"}
    ALLOWED_CATEGORY = {
        "logic",
        "security",
        "performance",
        "code_quality",
        "best_practice",
    }

    def validate(
        self,
        findings: list[dict[str, Any]],
        context: dict[str, Any] | None = None,
    ) -> list[dict[str, Any]]:
        valid_findings: list[dict[str, Any]] = []
        changed_files = set((context or {}).get("changed_files", []))
        changed_line_numbers: dict[str, list[int]] = (context or {}).get("changed_line_numbers", {})

        for finding in findings:
            if not self.REQUIRED_KEYS.issubset(set(finding.keys())):
                continue

            normalized = self._normalize_finding(finding, context)
            if normalized is None:
                continue

            if changed_files and normalized["file_path"] not in changed_files:
                continue

            allowed_lines = changed_line_numbers.get(normalized["file_path"], [])
            if allowed_lines and normalized["line_number"] not in set(allowed_lines):
                continue

            valid_findings.append(normalized)

        return valid_findings

    def _normalize_finding(self, finding: dict[str, Any], context: dict[str, Any] | None = None) -> dict[str, Any] | None:
        severity = str(finding.get("severity", "")).lower().strip()
        if severity not in self.ALLOWED_SEVERITY:
            return None

        category = str(finding.get("category", "")).lower().strip()
        if category not in self.ALLOWED_CATEGORY:
            return None

        line_number = _to_int(finding.get("line_number"))
        if line_number is None or line_number < 1:
            return None

        file_path = str(finding.get("file_path", "")).strip()
        title = str(finding.get("title", "")).strip()
        description = str(finding.get("description", "")).strip()
        if not file_path or not title or not description:
            return None

        confidence = finding.get("confidence")
        if confidence is not None:
            try:
                confidence = float(confidence)
            except (TypeError, ValueError):
                return None
            if not 0.0 <= confidence <= 1.0:
                return None
        evidence = _optional_text(finding.get("evidence"))
        if context and context.get("diff") and not evidence:
            return None

        return {
            "reviewer": str(finding.get("reviewer") or category),
            "file_path": file_path,
            "line_number": line_number,
            "severity": severity,
            "category": category,
            "title": title,
            "description": description,
            "recommendation": _optional_text(finding.get("recommendation")),
            "suggested_fix": _optional_text(finding.get("suggested_fix")),
            "evidence": evidence,
            **({"confidence": confidence} if confidence is not None else {}),
        }


def _to_int(raw_value: Any) -> int | None:
    try:
        return int(raw_value)
    except (TypeError, ValueError):
        return None


def _optional_text(value: Any) -> str | None:
    if value is None:
        return None
    text = str(value).strip()
    return text if text else None
