import os
from pathlib import Path

import pytest

from agent_engine.tools.repository import (
    RepositoryAccess,
    RepositoryAccessError,
    RepositoryAccessPolicy,
)


@pytest.fixture()
def repo(tmp_path: Path) -> Path:
    root = tmp_path / "repo"
    (root / "src").mkdir(parents=True)
    (root / ".git").mkdir()
    (root / ".git" / "config").write_text("[core]")
    (root / "src" / "app.py").write_text("\n".join(f"line{i}" for i in range(1, 11)) + "\n")
    (root / ".env").write_text("SECRET=1")
    (root / ".env.example").write_text("SECRET=changeme")
    (root / "server.pem").write_text("KEY")
    (root / "bin.dat").write_bytes(b"\x00\x01\x02")
    (tmp_path / "outside.txt").write_text("outside secret")
    return root


def code_of(fn) -> str:
    with pytest.raises(RepositoryAccessError) as exc:
        fn()
    return exc.value.code


def test_reads_file_and_line_range(repo: Path) -> None:
    ra = RepositoryAccess(repo)
    full = ra.read_text("src/app.py")
    assert full.total_lines == 10 and not full.truncated and full.end_line == 10
    part = ra.read_text("src/app.py", start_line=3, end_line=5)
    assert part.content == "line3\nline4\nline5"
    assert (part.start_line, part.end_line) == (3, 5)
    assert ra.read_text("./src//app.py").path == "src/app.py"


def test_end_line_past_eof_is_clamped_not_truncated(repo: Path) -> None:
    r = RepositoryAccess(repo).read_text("src/app.py", start_line=9, end_line=99)
    assert r.end_line == 10 and not r.truncated


def test_traversal_and_absolute_rejected(repo: Path) -> None:
    ra = RepositoryAccess(repo)
    assert code_of(lambda: ra.read_text("../outside.txt")) == "path_traversal_rejected"
    assert code_of(lambda: ra.read_text("src/../../outside.txt")) == "path_traversal_rejected"
    assert code_of(lambda: ra.read_text("..\\outside.txt")) == "path_traversal_rejected"
    assert code_of(lambda: ra.read_text(str(repo / "src" / "app.py"))) == "absolute_path_rejected"
    assert code_of(lambda: ra.read_text("/etc/passwd")) == "absolute_path_rejected"
    assert code_of(lambda: ra.read_text("C:\\Windows\\win.ini")) == "absolute_path_rejected"
    assert code_of(lambda: ra.read_text("~/x")) == "absolute_path_rejected"
    assert code_of(lambda: ra.read_text("a\x00b")) == "invalid_path"
    assert code_of(lambda: ra.read_text("")) == "invalid_path"
    assert code_of(lambda: ra.read_text(None)) == "invalid_path"


def test_symlink_escape_rejected(repo: Path, tmp_path: Path) -> None:
    os.symlink(tmp_path / "outside.txt", repo / "src" / "link.txt")
    os.symlink(tmp_path, repo / "dirlink")
    ra = RepositoryAccess(repo)
    assert code_of(lambda: ra.read_text("src/link.txt")) == "symlink_escape_rejected"
    assert code_of(lambda: ra.read_text("dirlink/outside.txt")) == "symlink_escape_rejected"


def test_internal_symlink_to_denied_file_rejected(repo: Path) -> None:
    os.symlink(repo / ".env", repo / "innocent.txt")
    os.symlink(repo / "src" / "app.py", repo / "alias.py")
    ra = RepositoryAccess(repo)
    assert code_of(lambda: ra.read_text("innocent.txt")) == "access_denied"
    assert ra.read_text("alias.py").total_lines == 10


def test_secret_and_config_policy(repo: Path) -> None:
    ra = RepositoryAccess(repo)
    assert code_of(lambda: ra.read_text(".env")) == "access_denied"
    assert code_of(lambda: ra.read_text(".ENV")) == "access_denied"
    assert code_of(lambda: ra.read_text("server.pem")) == "access_denied"
    assert code_of(lambda: ra.read_text(".git/config")) == "access_denied"
    assert ra.read_text(".env.example").content == "SECRET=changeme"
    assert not ra.is_allowed(".env.production")


def test_limits_and_binary(repo: Path) -> None:
    ra = RepositoryAccess(repo, RepositoryAccessPolicy(max_file_bytes=20, max_output_lines=3))
    assert code_of(lambda: ra.read_text("src/app.py")) == "file_too_large"
    ra = RepositoryAccess(repo, RepositoryAccessPolicy(max_output_lines=3))
    r = ra.read_text("src/app.py")
    assert r.truncated and r.truncation_reason == "max_lines" and r.end_line == 3
    ra = RepositoryAccess(repo, RepositoryAccessPolicy(max_output_chars=12))
    r = ra.read_text("src/app.py")
    assert r.truncated and r.truncation_reason == "max_chars" and len(r.content) <= 12
    assert code_of(lambda: RepositoryAccess(repo).read_text("bin.dat")) == "binary_file"


def test_not_found_not_file_and_bad_ranges(repo: Path) -> None:
    ra = RepositoryAccess(repo)
    assert code_of(lambda: ra.read_text("nope.py")) == "not_found"
    assert code_of(lambda: ra.read_text("src")) == "not_a_file"
    assert code_of(lambda: ra.read_text("src/app.py", start_line=0)) == "invalid_range"
    assert code_of(lambda: ra.read_text("src/app.py", start_line=5, end_line=2)) == "invalid_range"
    assert code_of(lambda: ra.read_text("src/app.py", start_line=50)) == "invalid_range"


def test_invalid_root(tmp_path: Path) -> None:
    assert code_of(lambda: RepositoryAccess(tmp_path / "missing")) == "invalid_root"
    f = tmp_path / "f"
    f.write_text("x")
    assert code_of(lambda: RepositoryAccess(f)) == "invalid_root"


def test_errors_do_not_leak_host_paths(repo: Path) -> None:
    ra = RepositoryAccess(repo)
    for target in ("nope.py", "../x", str(repo / "src/app.py"), ".env", "src"):
        with pytest.raises(RepositoryAccessError) as exc:
            ra.read_text(target)
        assert str(repo) not in exc.value.message
        assert set(exc.value.to_dict()) == {"code", "message"}


def test_redacts_root_in_content(repo: Path) -> None:
    (repo / "src" / "paths.py").write_text(f'ROOT = "{repo.resolve()}/data"\n')
    r = RepositoryAccess(repo).read_text("src/paths.py")
    assert str(repo.resolve()) not in r.content
    assert "<repo>/data" in r.content


def test_iter_files_skips_denied_symlinks_and_respects_limit(repo: Path, tmp_path: Path) -> None:
    os.symlink(tmp_path, repo / "dirlink")
    os.symlink(tmp_path / "outside.txt", repo / "flink.txt")
    ra = RepositoryAccess(repo)
    files = list(ra.iter_files())
    assert "src/app.py" in files and ".env.example" in files
    assert ".env" not in files and "server.pem" not in files
    assert not any(f.startswith((".git/", "dirlink")) or f == "flink.txt" for f in files)
    assert len(list(ra.iter_files(max_files=2))) == 2
