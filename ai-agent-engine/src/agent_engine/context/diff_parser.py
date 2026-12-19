"""Unified diff parser with old/new line mapping and malformed-input handling."""

from __future__ import annotations

import re

from agent_engine.context.models import DiffFile, DiffHunk, DiffLine, ParsedDiff

_HUNK_RE = re.compile(r"^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@")
_GIT_HEADER_RE = re.compile(r"^diff --git a/(.+) b/(.+)$")


class DiffParseError(ValueError):
    """Raised in strict mode when the diff is malformed."""


class _FileBuilder:
    def __init__(self) -> None:
        self.old_path: str | None = None
        self.new_path: str | None = None
        self.is_new = False
        self.is_deleted = False
        self.is_binary = False
        self.rename = False
        self.seen_old_header = False
        self.hunks: list[DiffHunk] = []

    def build(self) -> DiffFile:
        if self.is_new or (self.old_path is None and self.new_path is not None):
            change = "added"
        elif self.is_deleted or (self.new_path is None and self.old_path is not None):
            change = "deleted"
        elif self.rename or (self.old_path != self.new_path):
            change = "renamed"
        else:
            change = "modified"
        return DiffFile(
            old_path=None if change == "added" else self.old_path,
            new_path=None if change == "deleted" else self.new_path,
            change_type=change,  # type: ignore[arg-type]
            hunks=self.hunks,
            is_binary=self.is_binary,
        )


def _clean_path(raw: str) -> str | None:
    raw = raw.split("\t", 1)[0].strip()
    if raw == "/dev/null":
        return None
    if raw.startswith(('"', "'")) and raw.endswith(raw[0]) and len(raw) >= 2:
        raw = raw[1:-1]
    if raw.startswith(("a/", "b/")):
        raw = raw[2:]
    return raw


def parse_diff(diff_text: str, *, strict: bool = False) -> ParsedDiff:
    """Parse a unified diff.

    Lenient by default: problems are recorded in ``ParsedDiff.errors`` and parsing
    continues. With ``strict=True`` the first problem raises ``DiffParseError``.
    """
    errors: list[str] = []

    def fail(message: str) -> None:
        if strict:
            raise DiffParseError(message)
        errors.append(message)

    files: list[DiffFile] = []
    builder: _FileBuilder | None = None
    hunk: DiffHunk | None = None
    old_left = new_left = 0
    old_no = new_no = 0

    def close_hunk(lineno: int) -> None:
        nonlocal hunk, old_left, new_left
        if hunk is not None and (old_left or new_left):
            fail(f"line {lineno}: hunk ended early (missing {old_left} old / {new_left} new lines)")
        hunk = None
        old_left = new_left = 0

    def close_file(lineno: int) -> None:
        nonlocal builder
        close_hunk(lineno)
        if builder is not None:
            files.append(builder.build())
        builder = None

    lines = (diff_text or "").replace("\r\n", "\n").split("\n")
    if lines and lines[-1] == "":
        lines.pop()

    for idx, line in enumerate(lines, start=1):
        # Inside a hunk body: consume according to remaining counts.
        if hunk is not None and (old_left > 0 or new_left > 0):
            if line.startswith("\\"):
                continue
            prefix = line[:1]
            body = line[1:]
            if prefix == "+" and new_left > 0:
                hunk.lines.append(DiffLine("added", body, None, new_no))
                new_no += 1
                new_left -= 1
                continue
            if prefix == "-" and old_left > 0:
                hunk.lines.append(DiffLine("deleted", body, old_no, None))
                old_no += 1
                old_left -= 1
                continue
            if (prefix == " " or line == "") and old_left > 0 and new_left > 0:
                hunk.lines.append(DiffLine("context", body, old_no, new_no))
                old_no += 1
                new_no += 1
                old_left -= 1
                new_left -= 1
                continue
            fail(f"line {idx}: unexpected line inside hunk: {line[:40]!r}")
            hunk = None
            old_left = new_left = 0
            # fall through to treat as header/other line

        if line.startswith("\\"):
            continue

        m = _GIT_HEADER_RE.match(line)
        if m:
            close_file(idx)
            builder = _FileBuilder()
            builder.old_path, builder.new_path = m.group(1), m.group(2)
            continue

        if line.startswith("--- "):
            if builder is None or builder.hunks or builder.seen_old_header:
                close_file(idx)
                builder = _FileBuilder()
            builder.seen_old_header = True
            old_path = _clean_path(line[4:])
            builder.old_path = old_path
            if old_path is None:
                builder.is_new = True
            continue

        if line.startswith("+++ "):
            if builder is None:
                builder = _FileBuilder()
                fail(f"line {idx}: '+++' header without preceding '---'")
            new_path = _clean_path(line[4:])
            builder.new_path = new_path
            if new_path is None:
                builder.is_deleted = True
            continue

        if builder is not None and not builder.hunks:
            if line.startswith("new file mode"):
                builder.is_new = True
                continue
            if line.startswith("deleted file mode"):
                builder.is_deleted = True
                continue
            if line.startswith("rename from "):
                builder.rename = True
                builder.old_path = line[12:].strip()
                continue
            if line.startswith("rename to "):
                builder.rename = True
                builder.new_path = line[10:].strip()
                continue
            if line.startswith("Binary files") or line.startswith("GIT binary patch"):
                builder.is_binary = True
                continue

        hm = _HUNK_RE.match(line)
        if hm:
            if builder is None:
                fail(f"line {idx}: hunk header without file header")
                builder = _FileBuilder()
            close_hunk(idx)
            old_start = int(hm.group(1))
            old_count = int(hm.group(2)) if hm.group(2) is not None else 1
            new_start = int(hm.group(3))
            new_count = int(hm.group(4)) if hm.group(4) is not None else 1
            hunk = DiffHunk(old_start, old_count, new_start, new_count, [])
            builder.hunks.append(hunk)
            old_no, new_no = old_start, new_start
            old_left, new_left = old_count, new_count
            continue

        if line.startswith("@@"):
            fail(f"line {idx}: malformed hunk header: {line[:60]!r}")
            continue
        # Other lines (index, mode, commit preamble, ...) are ignored.

    close_file(len(lines) + 1)

    for f in files:
        if f.path is None:
            fail("file record without any path")
    return ParsedDiff(files=files, errors=errors)


__all__ = ["DiffParseError", "parse_diff"]
