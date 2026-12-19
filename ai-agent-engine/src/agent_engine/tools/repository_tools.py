"""MVP repository tools: get_file_content, search_symbol, find_related_tests.

All tools return a structured dict:
  success: {"ok": True, "data": {...}, "truncated": bool, "truncation": {...}|None}
  failure: {"ok": False, "error": {"code": str, "message": str}}
"""

from __future__ import annotations

import re
from typing import Any

from agent_engine.tools.base import BaseTool, ToolMetadata
from agent_engine.tools.repository import RepositoryAccess, RepositoryAccessError
from agent_engine.tools.schema import validate_arguments

_IDENT = r"[A-Za-z_$][A-Za-z0-9_$]*(?:\.[A-Za-z_$][A-Za-z0-9_$]*)*"


def _ok(data: dict[str, Any], truncated: bool = False, truncation: dict[str, Any] | None = None) -> dict[str, Any]:
    return {"ok": True, "data": data, "truncated": truncated, "truncation": truncation if truncated else None}


def _err(code: str, message: str) -> dict[str, Any]:
    return {"ok": False, "error": {"code": code, "message": message}}


class _RepoTool(BaseTool):
    def __init__(self, repo: RepositoryAccess) -> None:
        self.repo = repo

    def run(self, payload: dict[str, Any]) -> dict[str, Any]:
        args, errors = validate_arguments(self.metadata.input_schema, payload)
        if errors:
            return _err("invalid_arguments", "; ".join(errors))
        try:
            return self._run(args)
        except RepositoryAccessError as exc:
            return _err(exc.code, exc.message)

    def _run(self, args: dict[str, Any]) -> dict[str, Any]:  # pragma: no cover
        raise NotImplementedError


class GetFileContentTool(_RepoTool):
    metadata = ToolMetadata(
        name="get_file_content",
        description="Read a repository file (optionally a line range). Output is bounded and may be truncated.",
        input_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1, "maxLength": 500},
                "start_line": {"type": "integer", "minimum": 1, "default": 1},
                "end_line": {"type": "integer", "minimum": 1},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    )

    def _run(self, args: dict[str, Any]) -> dict[str, Any]:
        r = self.repo.read_text(args["path"], start_line=args["start_line"], end_line=args.get("end_line"))
        return _ok(
            {
                "path": r.path,
                "content": r.content,
                "start_line": r.start_line,
                "end_line": r.end_line,
                "total_lines": r.total_lines,
            },
            r.truncated,
            {"reason": r.truncation_reason, "returned_end_line": r.end_line, "total_lines": r.total_lines},
        )


def _definition_patterns(symbol: str) -> list[re.Pattern[str]]:
    s = re.escape(symbol)
    return [
        re.compile(rf"^\s*(?:async\s+)?def\s+{s}\s*\("),  # python function
        re.compile(rf"^\s*class\s+{s}\b"),  # python/js/ts/java/php class
        re.compile(rf"^\s*(?:export\s+)?(?:default\s+)?(?:async\s+)?function\*?\s+{s}\s*\("),  # js/ts
        re.compile(rf"^\s*(?:export\s+)?(?:const|let|var)\s+{s}\s*(?::[^=]+)?="),  # js/ts binding
        re.compile(rf"^\s*(?:export\s+)?(?:interface|type|enum)\s+{s}\b"),  # ts
        re.compile(rf"^\s*func\s+(?:\([^)]*\)\s*)?{s}\s*\("),  # go
        re.compile(rf"^\s*type\s+{s}\s+(?:struct|interface)\b"),  # go
        re.compile(rf"^\s*(?:pub\s+)?(?:async\s+)?fn\s+{s}\b"),  # rust
        re.compile(rf"^\s*(?:pub\s+)?(?:struct|enum|trait)\s+{s}\b"),  # rust
        re.compile(
            rf"^\s*(?:(?:public|private|protected|static|final|abstract|synchronized|override)\s+)+"
            rf"[\w<>\[\],.? ]+\s+{s}\s*\("
        ),  # java/c# method
        re.compile(rf"^{s}\s*(?::[^=]+)?=(?!=)"),  # module-level assignment
    ]


class SearchSymbolTool(_RepoTool):
    metadata = ToolMetadata(
        name="search_symbol",
        description=(
            "Search the repository for a symbol. Each match has match_type 'definition' (looks like a "
            "declaration) or 'text_match' (plain occurrence, NOT a confirmed definition). Definitions listed first."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "symbol": {"type": "string", "minLength": 1, "maxLength": 200, "pattern": _IDENT},
                "path_prefix": {"type": "string", "maxLength": 500},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 50, "default": 20},
            },
            "required": ["symbol"],
            "additionalProperties": False,
        },
    )
    MAX_FILES_SCANNED = 2000
    MAX_LINE_CHARS = 300

    def _run(self, args: dict[str, Any]) -> dict[str, Any]:
        symbol: str = args["symbol"]
        limit: int = args["max_results"]
        prefix = ""
        if args.get("path_prefix"):
            prefix = self.repo.normalize(args["path_prefix"])
        short = symbol.split(".")[-1]
        word = re.compile(rf"(?<![\w$]){re.escape(short)}(?![\w$])")
        patterns = _definition_patterns(short)

        definitions: list[dict[str, Any]] = []
        texts: list[dict[str, Any]] = []
        scanned = 0
        skipped = 0
        total_matches = 0
        stop_reason: str | None = None

        for rel in self.repo.iter_files(max_files=self.MAX_FILES_SCANNED):
            if prefix and not (rel == prefix or rel.startswith(prefix.rstrip("/") + "/")):
                continue
            if scanned >= self.MAX_FILES_SCANNED:
                stop_reason = "max_files_scanned"
                break
            path = self.repo.root / rel
            try:
                if path.stat().st_size > self.repo.policy.max_search_file_bytes:
                    skipped += 1
                    continue
                data = path.read_bytes()
            except OSError:
                skipped += 1
                continue
            if b"\x00" in data[:8192]:
                skipped += 1
                continue
            scanned += 1
            for i, line in enumerate(data.decode("utf-8", errors="replace").splitlines(), start=1):
                if not word.search(line):
                    continue
                total_matches += 1
                is_def = any(p.search(line) for p in patterns)
                item = {
                    "path": rel,
                    "line": i,
                    "match_type": "definition" if is_def else "text_match",
                    "snippet": self.repo.redact(line.strip()[: self.MAX_LINE_CHARS]),
                }
                (definitions if is_def else texts).append(item)

        ordered = definitions + texts
        results = ordered[:limit]
        truncated = len(ordered) > limit or stop_reason is not None
        return _ok(
            {
                "symbol": symbol,
                "matches": results,
                "definition_count": len(definitions),
                "text_match_count": len(texts),
                "files_scanned": scanned,
                "files_skipped": skipped,
                "note": "text_match entries are not confirmed definitions.",
            },
            truncated,
            {"reason": stop_reason or "max_results", "total_matches": total_matches, "returned": len(results)},
        )


_TEST_DIRS = {"test", "tests", "__tests__", "spec", "specs", "testing"}


def _is_test_path(rel: str) -> bool:
    parts = rel.lower().split("/")
    name = parts[-1]
    if any(p in _TEST_DIRS for p in parts[:-1]):
        return True
    return bool(
        re.match(r"^test_.+", name)
        or re.search(r"(_test|\.test|\.spec|_spec)\.[a-z0-9]+$", name)
        or re.search(r"tests?\.(java|kt|cs)$", name)
    )


class FindRelatedTestsTool(_RepoTool):
    metadata = ToolMetadata(
        name="find_related_tests",
        description=(
            "Find test files likely related to a source file, using naming conventions and "
            "references to the module name. Each result lists the reasons it matched."
        ),
        input_schema={
            "type": "object",
            "properties": {
                "path": {"type": "string", "minLength": 1, "maxLength": 500},
                "max_results": {"type": "integer", "minimum": 1, "maximum": 20, "default": 10},
            },
            "required": ["path"],
            "additionalProperties": False,
        },
    )
    MAX_FILES_SCANNED = 3000

    def _run(self, args: dict[str, Any]) -> dict[str, Any]:
        source = self.repo.normalize(args["path"])
        limit: int = args["max_results"]
        stem = source.split("/")[-1].rsplit(".", 1)[0]
        stem_l = stem.lower().replace("-", "_")
        source_dir = source.rsplit("/", 1)[0] if "/" in source else ""
        # How the module is likely referenced in tests.
        dotted = source.rsplit(".", 1)[0].replace("/", ".")
        refs = [r for r in {stem, dotted} if r]
        ref_re = re.compile("|".join(rf"(?<![\w]){re.escape(r)}(?![\w])" for r in refs)) if refs else None

        candidates: list[dict[str, Any]] = []
        scanned = 0
        for rel in self.repo.iter_files(max_files=self.MAX_FILES_SCANNED):
            scanned += 1
            if rel == source or not _is_test_path(rel):
                continue
            reasons: list[str] = []
            score = 0
            name_l = rel.split("/")[-1].lower().rsplit(".", 1)[0].replace("-", "_")
            normalized_name = re.sub(r"(^test_|_test$|\.test$|\.spec$|_spec$|tests?$)", "", name_l).strip("_.")
            if normalized_name == stem_l:
                reasons.append("filename_matches_module")
                score += 5
            elif stem_l and stem_l in name_l:
                reasons.append("filename_contains_module")
                score += 3
            if source_dir and (rel.startswith(source_dir + "/") or rel.rsplit("/", 1)[0] == source_dir):
                reasons.append("same_directory")
                score += 1
            if ref_re is not None:
                try:
                    path = self.repo.root / rel
                    if path.stat().st_size <= self.repo.policy.max_search_file_bytes:
                        text = path.read_bytes().decode("utf-8", errors="replace")
                        if ref_re.search(text):
                            reasons.append("references_module")
                            score += 2
                except OSError:
                    pass
            if score:
                candidates.append({"path": rel, "score": score, "reasons": reasons})

        candidates.sort(key=lambda c: (0 if any(part in _TEST_DIRS for part in c["path"].lower().split("/")[:-1]) else 1, -c["score"], c["path"]))
        results = candidates[:limit]
        return _ok(
            {"source_path": source, "tests": results, "candidates_found": len(candidates), "files_scanned": scanned},
            len(candidates) > limit,
            {"reason": "max_results", "total_matches": len(candidates), "returned": len(results)},
        )


def build_repository_tools(repo: RepositoryAccess) -> list[BaseTool]:
    return [GetFileContentTool(repo), SearchSymbolTool(repo), FindRelatedTestsTool(repo)]


__all__ = [
    "GetFileContentTool",
    "SearchSymbolTool",
    "FindRelatedTestsTool",
    "build_repository_tools",
]
