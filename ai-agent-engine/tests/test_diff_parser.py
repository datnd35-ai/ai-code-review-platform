import pytest

from agent_engine.context.diff_parser import DiffParseError, parse_diff

MODIFIED = """diff --git a/app.py b/app.py
index 111..222 100644
--- a/app.py
+++ b/app.py
@@ -1,4 +1,5 @@
 import os
-x = 1
+x = 2
+y = 3
 print(x)
 print(os)
@@ -20,2 +21,2 @@ def f():
 a
-b
+c
"""


def test_modified_file_line_mapping() -> None:
    parsed = parse_diff(MODIFIED)
    assert parsed.errors == []
    f = parsed.files[0]
    assert f.change_type == "modified"
    assert f.path == "app.py"
    assert len(f.hunks) == 2
    h = f.hunks[0]
    assert (h.old_start, h.old_count, h.new_start, h.new_count) == (1, 4, 1, 5)
    kinds = [(l.kind, l.old_line, l.new_line) for l in h.lines]
    assert kinds == [
        ("context", 1, 1),
        ("deleted", 2, None),
        ("added", None, 2),
        ("added", None, 3),
        ("context", 3, 4),
        ("context", 4, 5),
    ]
    assert f.added_lines() == [2, 3, 22]
    assert f.deleted_lines() == [2, 21]
    assert f.new_to_old()[4] == 3
    assert parsed.changed_line_numbers() == {"app.py": [2, 3, 22]}


def test_added_deleted_renamed_binary() -> None:
    diff = (
        "diff --git a/new.py b/new.py\nnew file mode 100644\n--- /dev/null\n+++ b/new.py\n"
        "@@ -0,0 +1,2 @@\n+a\n+b\n"
        "diff --git a/old.py b/old.py\ndeleted file mode 100644\n--- a/old.py\n+++ /dev/null\n"
        "@@ -1 +0,0 @@\n-gone\n"
        "diff --git a/r1.py b/r2.py\nsimilarity index 100%\nrename from r1.py\nrename to r2.py\n"
        "diff --git a/img.png b/img.png\nBinary files a/img.png and b/img.png differ\n"
    )
    parsed = parse_diff(diff)
    assert parsed.errors == []
    types = {f.path: f.change_type for f in parsed.files}
    assert types == {"new.py": "added", "old.py": "deleted", "r2.py": "renamed", "img.png": "modified"}
    assert parsed.get_file("new.py").added_lines() == [1, 2]
    assert parsed.get_file("old.py").deleted_lines() == [1]
    r = parsed.get_file("r2.py")
    assert r.old_path == "r1.py" and r.hunks == []
    assert parsed.get_file("img.png").is_binary


def test_headers_without_git_line_and_multiple_files() -> None:
    diff = "--- a/a.py\n+++ b/a.py\n@@ -1 +1 @@\n-x\n+y\n--- a/b.py\n+++ b/b.py\n@@ -1 +1 @@\n-p\n+q\n"
    parsed = parse_diff(diff)
    assert [f.path for f in parsed.files] == ["a.py", "b.py"]
    assert parsed.errors == []


def test_deleted_line_starting_with_dashes_is_not_header() -> None:
    diff = "--- a/a.sql\n+++ b/a.sql\n@@ -1,2 +1,1 @@\n--- comment\n keep\n"
    parsed = parse_diff(diff)
    f = parsed.files[0]
    assert len(parsed.files) == 1
    assert f.hunks[0].lines[0].kind == "deleted"
    assert f.hunks[0].lines[0].content == "-- comment"


def test_no_newline_marker_and_crlf() -> None:
    diff = "--- a/a\r\n+++ b/a\r\n@@ -1 +1 @@\r\n-x\r\n\\ No newline at end of file\r\n+y\r\n"
    f = parse_diff(diff).files[0]
    assert [l.kind for l in f.hunks[0].lines] == ["deleted", "added"]
    assert f.hunks[0].lines[1].content == "y"


def test_hunk_header_default_counts_and_blank_context() -> None:
    diff = "--- a/a\n+++ b/a\n@@ -5,3 +5,3 @@\n a\n\n-b\n+c\n"
    f = parse_diff(diff).files[0]
    assert f.hunks[0].lines[1].kind == "context"
    assert f.hunks[0].lines[1].new_line == 6


def test_malformed_lenient_records_errors() -> None:
    parsed = parse_diff("--- a/a\n+++ b/a\n@@ -1,3 +1,3 @@\n a\n-b\n")
    assert parsed.files and parsed.errors
    assert parse_diff("@@ nonsense @@\n").errors
    assert parse_diff("@@ -1 +1 @@\n+x\n").errors
    assert parse_diff("").files == []
    assert parse_diff("just text\nnothing\n").files == []


def test_malformed_strict_raises() -> None:
    with pytest.raises(DiffParseError):
        parse_diff("--- a/a\n+++ b/a\n@@ -1,3 +1,3 @@\n a\n", strict=True)
    with pytest.raises(DiffParseError):
        parse_diff("@@ bad @@\n", strict=True)
