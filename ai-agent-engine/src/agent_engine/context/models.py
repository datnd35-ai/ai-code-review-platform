from dataclasses import dataclass, field
from typing import Literal


@dataclass
class DiffLine:
    kind: Literal["added", "deleted", "context"]
    content: str
    old_line: int | None
    new_line: int | None


@dataclass
class DiffHunk:
    old_start: int
    old_count: int
    new_start: int
    new_count: int
    lines: list[DiffLine]


@dataclass
class DiffFile:
    old_path: str | None
    new_path: str | None
    change_type: Literal[
        "added",
        "modified",
        "deleted",
        "renamed",
    ]
    hunks: list[DiffHunk]
    is_binary: bool = False

    @property
    def path(self) -> str | None:
        """Canonical path: new path, or old path for deletions."""
        return self.new_path if self.new_path is not None else self.old_path

    def added_lines(self) -> list[int]:
        """New-file line numbers of added lines."""
        return sorted(
            {l.new_line for h in self.hunks for l in h.lines if l.kind == "added" and l.new_line}
        )

    def deleted_lines(self) -> list[int]:
        """Old-file line numbers of deleted lines."""
        return sorted(
            {l.old_line for h in self.hunks for l in h.lines if l.kind == "deleted" and l.old_line}
        )

    def new_to_old(self) -> dict[int, int]:
        """Map new line number -> old line number for context lines."""
        return {
            l.new_line: l.old_line
            for h in self.hunks
            for l in h.lines
            if l.kind == "context" and l.new_line and l.old_line
        }


@dataclass
class ParsedDiff:
    files: list[DiffFile]
    errors: list[str] = field(default_factory=list)

    def get_file(self, path: str) -> DiffFile | None:
        for f in self.files:
            if path in (f.path, f.new_path, f.old_path):
                return f
        return None

    def changed_line_numbers(self) -> dict[str, list[int]]:
        """Added line numbers per file path (new-file numbering)."""
        result: dict[str, list[int]] = {}
        for f in self.files:
            if f.path is not None:
                result[f.path] = sorted(set(result.get(f.path, [])) | set(f.added_lines()))
        return result