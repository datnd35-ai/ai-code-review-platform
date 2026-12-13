from typing import Any


class ContextBuilder:
    """Build normalized review context from incoming task payload."""

    def build(self, task: dict[str, Any]) -> dict[str, Any]:
        diff = str(task.get("diff", ""))
        changed_files = [line[6:] for line in diff.splitlines() if line.startswith("+++ b/")]
        changed_line_numbers = _extract_changed_line_numbers(diff)

        return {
            "repository": task.get("repository"),
            "pull_request": task.get("pull_request"),
            "diff": diff,
            "changed_files": changed_files,
            "changed_line_numbers": changed_line_numbers,
            "labels": task.get("labels", []),
        }


__all__ = ["ContextBuilder"]


def _extract_changed_line_numbers(diff: str) -> dict[str, list[int]]:
    result: dict[str, list[int]] = {}
    current_file: str | None = None
    current_new_line: int | None = None

    for line in diff.splitlines():
        if line.startswith("+++ b/"):
            current_file = line[6:].strip()
            if current_file not in result:
                result[current_file] = []
            current_new_line = None
            continue

        if line.startswith("@@"):
            current_new_line = _parse_hunk_new_start(line)
            continue

        if current_file is None or current_new_line is None:
            continue

        if line.startswith("+") and not line.startswith("+++"):
            result[current_file].append(current_new_line)
            current_new_line += 1
            continue

        if line.startswith("-") and not line.startswith("---"):
            continue

        current_new_line += 1

    return {path: sorted(set(lines)) for path, lines in result.items()}


def _parse_hunk_new_start(hunk_header: str) -> int | None:
    # Example: @@ -10,7 +20,11 @@
    parts = hunk_header.split(" ")
    if len(parts) < 3:
        return None

    new_part = parts[2]
    if not new_part.startswith("+"):
        return None

    start_text = new_part[1:].split(",")[0]
    try:
        return int(start_text)
    except ValueError:
        return None
