"""Bounded, sandboxed read-only access to a repository checkout."""

from __future__ import annotations

import fnmatch
import os
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath
from typing import Any, Iterator

# Error codes
INVALID_PATH = "invalid_path"
ABSOLUTE_PATH = "absolute_path_rejected"
PATH_TRAVERSAL = "path_traversal_rejected"
SYMLINK_ESCAPE = "symlink_escape_rejected"
ACCESS_DENIED = "access_denied"
NOT_FOUND = "not_found"
NOT_A_FILE = "not_a_file"
BINARY_FILE = "binary_file"
FILE_TOO_LARGE = "file_too_large"
INVALID_ROOT = "invalid_root"
INVALID_RANGE = "invalid_range"

_WINDOWS_DRIVE = re.compile(r"^[A-Za-z]:")


class RepositoryAccessError(Exception):
    """Structured error. ``message`` never contains host filesystem paths."""

    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code
        self.message = message

    def to_dict(self) -> dict[str, Any]:
        return {"code": self.code, "message": self.message}


@dataclass(frozen=True)
class RepositoryAccessPolicy:
    max_file_bytes: int = 512 * 1024
    max_output_chars: int = 20_000
    max_output_lines: int = 400
    max_files_listed: int = 5_000
    max_search_file_bytes: int = 256 * 1024
    denied_dirs: tuple[str, ...] = (
        ".git", ".ssh", ".aws", ".gnupg", "node_modules", "__pycache__", ".venv", "venv",
    )
    denied_file_patterns: tuple[str, ...] = (
        ".env", ".env.*", "*.env", "*.pem", "*.key", "*.p12", "*.pfx", "*.jks", "*.keystore",
        "id_rsa*", "id_dsa*", "id_ecdsa*", "id_ed25519*", ".netrc", ".npmrc", ".pypirc",
        ".htpasswd", "credentials", "credentials.*", "secrets.*", "secret.*", "*.secrets",
        "terraform.tfstate", "*.tfstate", "*.tfvars", "kubeconfig", ".git-credentials",
    )
    # Explicitly allowed template files that match a denied pattern.
    allowed_overrides: tuple[str, ...] = (".env.example", ".env.sample", ".env.template")


@dataclass
class ReadResult:
    path: str
    content: str
    start_line: int
    end_line: int
    total_lines: int
    truncated: bool
    truncation_reason: str | None = None
    size_bytes: int = 0
    metadata: dict[str, Any] = field(default_factory=dict)


class RepositoryAccess:
    """Resolves repo-relative paths safely and reads bounded text."""

    def __init__(self, root: str | os.PathLike[str], policy: RepositoryAccessPolicy | None = None) -> None:
        try:
            resolved = Path(root).resolve(strict=True)
        except (OSError, RuntimeError):
            raise RepositoryAccessError(INVALID_ROOT, "Repository root does not exist") from None
        if not resolved.is_dir():
            raise RepositoryAccessError(INVALID_ROOT, "Repository root is not a directory")
        self._root = resolved
        self.policy = policy or RepositoryAccessPolicy()
        self._root_strings = sorted(
            {str(resolved), str(Path(root).absolute()), str(root)}, key=len, reverse=True
        )

    # ---- path handling -------------------------------------------------
    @property
    def root(self) -> Path:
        return self._root

    def normalize(self, relative_path: Any) -> str:
        """Validate a user-supplied relative path and return a clean posix form."""
        if not isinstance(relative_path, str) or not relative_path.strip():
            raise RepositoryAccessError(INVALID_PATH, "Path must be a non-empty string")
        if "\x00" in relative_path:
            raise RepositoryAccessError(INVALID_PATH, "Path contains a null byte")
        raw = relative_path.strip().replace("\\", "/")
        if raw.startswith("/") or raw.startswith("~") or _WINDOWS_DRIVE.match(raw):
            raise RepositoryAccessError(ABSOLUTE_PATH, "Absolute paths are not allowed")
        parts = [p for p in PurePosixPath(raw).parts if p not in ("", ".")]
        if ".." in parts:
            raise RepositoryAccessError(PATH_TRAVERSAL, "Path traversal is not allowed")
        if not parts:
            raise RepositoryAccessError(INVALID_PATH, "Path does not reference a file")
        return "/".join(parts)

    def resolve(self, relative_path: Any, *, must_exist: bool = True) -> Path:
        clean = self.normalize(relative_path)
        self._check_policy(clean)
        candidate = self._root / clean
        try:
            resolved = candidate.resolve(strict=False)
        except (OSError, RuntimeError):
            raise RepositoryAccessError(INVALID_PATH, "Path could not be resolved") from None
        try:
            rel_resolved = resolved.relative_to(self._root)
        except ValueError:
            raise RepositoryAccessError(SYMLINK_ESCAPE, "Path resolves outside the repository") from None
        # Policy must also hold for the symlink target inside the repo.
        if rel_resolved.parts:
            self._check_policy(rel_resolved.as_posix())
        if must_exist and not resolved.exists():
            raise RepositoryAccessError(NOT_FOUND, f"File not found: {clean}")
        return resolved

    def is_allowed(self, relative_path: str) -> bool:
        try:
            self._check_policy(self.normalize(relative_path))
            return True
        except RepositoryAccessError:
            return False

    def _check_policy(self, clean: str) -> None:
        parts = clean.split("/")
        for directory in parts[:-1]:
            if directory in self.policy.denied_dirs:
                raise RepositoryAccessError(ACCESS_DENIED, "Access to this location is denied by policy")
        name = parts[-1]
        if name in self.policy.denied_dirs:
            raise RepositoryAccessError(ACCESS_DENIED, "Access to this location is denied by policy")
        lowered = name.lower()
        if lowered in self.policy.allowed_overrides:
            return
        for pattern in self.policy.denied_file_patterns:
            if fnmatch.fnmatch(lowered, pattern.lower()):
                raise RepositoryAccessError(ACCESS_DENIED, "Access to this file is denied by policy")

    # ---- reading -------------------------------------------------------
    def read_text(
        self,
        relative_path: str,
        *,
        start_line: int = 1,
        end_line: int | None = None,
        max_chars: int | None = None,
        max_lines: int | None = None,
    ) -> ReadResult:
        if not isinstance(start_line, int) or start_line < 1:
            raise RepositoryAccessError(INVALID_RANGE, "start_line must be >= 1")
        if end_line is not None and (not isinstance(end_line, int) or end_line < start_line):
            raise RepositoryAccessError(INVALID_RANGE, "end_line must be >= start_line")

        path = self.resolve(relative_path)
        if not path.is_file():
            raise RepositoryAccessError(NOT_A_FILE, "Path is not a regular file")
        try:
            size = path.stat().st_size
        except OSError:
            raise RepositoryAccessError(NOT_FOUND, "File could not be read") from None
        if size > self.policy.max_file_bytes:
            raise RepositoryAccessError(
                FILE_TOO_LARGE,
                f"File exceeds {self.policy.max_file_bytes} bytes; request a smaller line range via search",
            )
        try:
            data = path.read_bytes()
        except OSError:
            raise RepositoryAccessError(NOT_FOUND, "File could not be read") from None
        if b"\x00" in data[:8192]:
            raise RepositoryAccessError(BINARY_FILE, "Binary files cannot be read")

        text = data.decode("utf-8", errors="replace")
        lines = text.splitlines()
        total = len(lines)
        char_cap = min(max_chars or self.policy.max_output_chars, self.policy.max_output_chars)
        line_cap = min(max_lines or self.policy.max_output_lines, self.policy.max_output_lines)

        last = total if end_line is None else min(end_line, total)
        if start_line > max(total, 1) or (total == 0 and start_line > 1):
            raise RepositoryAccessError(INVALID_RANGE, f"start_line is beyond end of file ({total} lines)")
        selected = lines[start_line - 1 : last]

        truncated = False
        reason: str | None = None
        if len(selected) > line_cap:
            selected = selected[:line_cap]
            truncated, reason = True, "max_lines"
        out: list[str] = []
        used = 0
        for line in selected:
            cost = len(line) + 1
            if used + cost > char_cap:
                remaining = char_cap - used
                if remaining > 0 and not out:
                    out.append(line[:remaining])
                truncated, reason = True, "max_chars"
                break
            out.append(line)
            used += cost
        actual_end = start_line + len(out) - 1 if out else start_line - 1
        if not truncated and end_line is not None and end_line > total:
            reason = None  # clamped to EOF; not a truncation
        return ReadResult(
            path=self.normalize(relative_path),
            content=self.redact("\n".join(out)),
            start_line=start_line,
            end_line=actual_end,
            total_lines=total,
            truncated=truncated,
            truncation_reason=reason,
            size_bytes=size,
        )

    # ---- listing -------------------------------------------------------
    def iter_files(self, *, max_files: int | None = None) -> Iterator[str]:
        """Yield allowed repo-relative file paths. Never follows symlinks."""
        limit = min(max_files or self.policy.max_files_listed, self.policy.max_files_listed)
        count = 0
        for dirpath, dirnames, filenames in os.walk(self._root, followlinks=False):
            dirnames[:] = sorted(
                d for d in dirnames
                if d not in self.policy.denied_dirs and not os.path.islink(os.path.join(dirpath, d))
            )
            for fname in sorted(filenames):
                full = os.path.join(dirpath, fname)
                if os.path.islink(full):
                    continue
                rel = Path(full).relative_to(self._root).as_posix()
                if not self.is_allowed(rel):
                    continue
                yield rel
                count += 1
                if count >= limit:
                    return

    # ---- redaction -----------------------------------------------------
    def redact(self, text: str) -> str:
        """Remove host filesystem root paths from text."""
        for root_str in self._root_strings:
            if root_str and root_str not in ("/", "."):
                text = text.replace(root_str, "<repo>")
        return text


__all__ = [
    "RepositoryAccess",
    "RepositoryAccessError",
    "RepositoryAccessPolicy",
    "ReadResult",
]
