import os
from pathlib import Path

import pytest

from agent_engine.tools.registry import ToolRegistry
from agent_engine.tools.repository import RepositoryAccess, RepositoryAccessPolicy
from agent_engine.tools.repository_tools import (
    FindRelatedTestsTool,
    GetFileContentTool,
    SearchSymbolTool,
    build_repository_tools,
)
from agent_engine.tools.schema import validate_arguments


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src" / "pkg").mkdir(parents=True)
    (root / "tests").mkdir()
    (root / "src" / "pkg" / "billing.py").write_text(
        "import os\n\n\nclass Invoice:\n    pass\n\n\ndef calculate_total(items):\n    return sum(items)\n"
    )
    (root / "src" / "pkg" / "other.py").write_text(
        "from pkg.billing import calculate_total\n\nx = calculate_total([1])  # calculate_total call\n"
    )
    (root / "tests" / "test_billing.py").write_text("from pkg.billing import calculate_total\n")
    (root / "tests" / "test_unrelated.py").write_text("def test_x():\n    pass\n")
    (root / "src" / "pkg" / "billing.test.ts").write_text("// billing\n")
    (root / "web.ts").write_text("export const handler = async () => 1;\nfunction helper() {}\n")
    (root / ".env").write_text("calculate_total=SECRET\n")
    (root / "bin.dat").write_bytes(b"\x00calculate_total")
    return root


@pytest.fixture()
def access(repo: Path) -> RepositoryAccess:
    return RepositoryAccess(repo)


def test_schema_validator() -> None:
    schema = GetFileContentTool.metadata.input_schema
    args, errs = validate_arguments(schema, {"path": "a.py"})
    assert errs == [] and args["start_line"] == 1
    assert validate_arguments(schema, {})[1]
    assert validate_arguments(schema, {"path": "a", "extra": 1})[1]
    assert validate_arguments(schema, {"path": 5})[1]
    assert validate_arguments(schema, {"path": "a", "start_line": True})[1]
    assert validate_arguments(schema, {"path": "a", "start_line": 0})[1]
    assert validate_arguments(schema, "nope")[1]


def test_get_file_content_ok_and_range(access: RepositoryAccess) -> None:
    tool = GetFileContentTool(access)
    r = tool.run({"path": "src/pkg/billing.py", "start_line": 4, "end_line": 5})
    assert r["ok"] and r["truncated"] is False and r["truncation"] is None
    assert r["data"]["content"] == "class Invoice:\n    pass"
    assert r["data"]["total_lines"] == 9


def test_get_file_content_truncation_metadata(repo: Path) -> None:
    tool = GetFileContentTool(RepositoryAccess(repo, RepositoryAccessPolicy(max_output_lines=2)))
    r = tool.run({"path": "src/pkg/billing.py"})
    assert r["ok"] and r["truncated"]
    assert r["truncation"]["reason"] == "max_lines" and r["truncation"]["returned_end_line"] == 2


def test_get_file_content_errors_are_structured(access: RepositoryAccess, repo: Path, tmp_path: Path) -> None:
    tool = GetFileContentTool(access)
    for payload, code in [
        ({"path": "../x"}, "path_traversal_rejected"),
        ({"path": "/etc/passwd"}, "absolute_path_rejected"),
        ({"path": ".env"}, "access_denied"),
        ({"path": "missing.py"}, "not_found"),
        ({"path": "bin.dat"}, "binary_file"),
        ({}, "invalid_arguments"),
        ({"path": "a", "bogus": 1}, "invalid_arguments"),
    ]:
        r = tool.run(payload)
        assert r["ok"] is False and r["error"]["code"] == code, payload
        assert str(repo) not in r["error"]["message"]


def test_search_symbol_definition_vs_text(access: RepositoryAccess) -> None:
    r = SearchSymbolTool(access).run({"symbol": "calculate_total"})
    assert r["ok"]
    matches = r["data"]["matches"]
    assert matches[0]["match_type"] == "definition"
    assert matches[0]["path"] == "src/pkg/billing.py" and matches[0]["line"] == 8
    assert r["data"]["definition_count"] == 1
    assert r["data"]["text_match_count"] >= 3
    assert all(m["match_type"] == "text_match" for m in matches[1:])
    paths = {m["path"] for m in matches}
    assert ".env" not in paths and "bin.dat" not in paths


def test_search_symbol_class_js_and_dotted(access: RepositoryAccess) -> None:
    tool = SearchSymbolTool(access)
    assert tool.run({"symbol": "Invoice"})["data"]["matches"][0]["match_type"] == "definition"
    assert tool.run({"symbol": "handler"})["data"]["matches"][0]["match_type"] == "definition"
    assert tool.run({"symbol": "helper"})["data"]["matches"][0]["match_type"] == "definition"
    dotted = tool.run({"symbol": "Invoice.pay"})
    assert dotted["ok"]


def test_search_symbol_no_partial_word_matches(access: RepositoryAccess) -> None:
    assert SearchSymbolTool(access).run({"symbol": "calculate"})["data"]["matches"] == []


def test_search_symbol_bounds_and_prefix(access: RepositoryAccess) -> None:
    tool = SearchSymbolTool(access)
    r = tool.run({"symbol": "calculate_total", "max_results": 2})
    assert len(r["data"]["matches"]) == 2 and r["truncated"]
    assert r["truncation"]["total_matches"] >= 4 and r["truncation"]["returned"] == 2
    scoped = tool.run({"symbol": "calculate_total", "path_prefix": "tests"})
    assert {m["path"] for m in scoped["data"]["matches"]} == {"tests/test_billing.py"}


def test_search_symbol_validation(access: RepositoryAccess) -> None:
    tool = SearchSymbolTool(access)
    for bad in ({}, {"symbol": ""}, {"symbol": "a b"}, {"symbol": "x(.*"}, {"symbol": "a", "max_results": 999}):
        r = tool.run(bad)
        assert r["ok"] is False and r["error"]["code"] == "invalid_arguments"
    r = tool.run({"symbol": "a", "path_prefix": "../.."})
    assert r["error"]["code"] == "path_traversal_rejected"


def test_search_skips_symlinks(repo: Path, tmp_path: Path) -> None:
    (tmp_path / "outside.py").write_text("def calculate_total(): pass\n")
    os.symlink(tmp_path / "outside.py", repo / "link.py")
    r = SearchSymbolTool(RepositoryAccess(repo)).run({"symbol": "calculate_total"})
    assert "link.py" not in {m["path"] for m in r["data"]["matches"]}


def test_find_related_tests(access: RepositoryAccess) -> None:
    r = FindRelatedTestsTool(access).run({"path": "src/pkg/billing.py"})
    assert r["ok"]
    tests = r["data"]["tests"]
    assert tests[0]["path"] == "tests/test_billing.py"
    assert "filename_matches_module" in tests[0]["reasons"]
    paths = [t["path"] for t in tests]
    assert "src/pkg/billing.test.ts" in paths
    assert "tests/test_unrelated.py" not in paths
    assert "src/pkg/billing.py" not in paths


def test_find_related_tests_none_and_bounds(access: RepositoryAccess) -> None:
    tool = FindRelatedTestsTool(access)
    assert tool.run({"path": "web.ts"})["data"]["tests"] == []
    r = tool.run({"path": "src/pkg/billing.py", "max_results": 1})
    assert len(r["data"]["tests"]) == 1 and r["truncated"]
    assert tool.run({"path": "../x"})["error"]["code"] == "path_traversal_rejected"
    assert tool.run({"path": "a.py", "max_results": 0})["error"]["code"] == "invalid_arguments"


def test_tools_register_with_existing_registry(access: RepositoryAccess) -> None:
    registry = ToolRegistry()
    for tool in build_repository_tools(access):
        registry.register(tool)
    assert registry.list_tools() == ["find_related_tests", "get_file_content", "search_symbol"]
    r = registry.execute("get_file_content", {"path": "web.ts"})
    assert r["ok"] and "handler" in r["data"]["content"]
