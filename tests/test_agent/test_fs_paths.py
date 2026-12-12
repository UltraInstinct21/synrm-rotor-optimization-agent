"""Tests for Windows path compatibility across filesystem tools.

Covers: every Windows-absolute spelling resolving identically, glob output
being directly reusable with read/ls, `/workspace/...` meaning the repo
workspace, and the middleware validate_path patch.
"""

from __future__ import annotations

import pytest

from src.agent.fs_paths import (
    normalize_windows_abs,
    resolve_app_path,
    to_virtual_under_cwd,
    windows_aware_validate_path,
)


def _root():
    from src.config import settings

    return settings.PROJECT_ROOT.resolve()


def _spec_file():
    return _root() / "workspace" / "projects" / "37kw" / "spec.json"


def test_normalize_all_spellings():
    root = str(_root())
    drive_forms = [
        root,
        root.replace("\\", "/"),
        "/" + root.replace("\\", "/"),
    ]
    resolved = {normalize_windows_abs(f) for f in drive_forms}
    assert None not in resolved
    assert {p.resolve() for p in resolved} == {_root()}
    assert normalize_windows_abs("/workspace/x") is None
    assert normalize_windows_abs("workspace/x") is None
    assert normalize_windows_abs("") is None


def test_to_virtual_under_cwd():
    assert to_virtual_under_cwd(_spec_file(), _root()) == "/workspace/projects/37kw/spec.json"
    assert to_virtual_under_cwd(_root().parent / "other.txt", _root()) is None


def test_validate_converts_under_root_absolutes():
    v = windows_aware_validate_path(str(_spec_file()), _root())
    assert v == "/workspace/projects/37kw/spec.json"
    v2 = windows_aware_validate_path(str(_spec_file()).replace("\\", "/"), _root())
    assert v2 == "/workspace/projects/37kw/spec.json"


def test_validate_rejects_outside_root():
    with pytest.raises(ValueError):
        windows_aware_validate_path("C:\\Windows\\System32\\x.txt", _root())


def test_validate_virtual_passthrough_and_traversal():
    assert windows_aware_validate_path("/workspace/x", _root()) == "/workspace/x"
    with pytest.raises(ValueError):
        windows_aware_validate_path("../etc/passwd", _root())


def test_backend_resolves_all_forms_identically():
    from src.agent.factory import RobustFilesystemBackend

    be = RobustFilesystemBackend(root_dir=_root(), virtual_mode=False)
    forms = [
        str(_spec_file()),
        str(_spec_file()).replace("\\", "/"),
        "/D:/SRM/Agent/workspace/projects/37kw/spec.json".replace("D:", _root().drive),
        "/workspace/projects/37kw/spec.json",
        "workspace/projects/37kw/spec.json",
    ]
    resolved = {str(be._resolve_path(f)) for f in forms}
    assert resolved == {str(_spec_file())}, resolved


def test_backend_slash_workspace_means_repo_workspace():
    from src.agent.factory import RobustFilesystemBackend

    be = RobustFilesystemBackend(root_dir=_root(), virtual_mode=False)
    assert be._resolve_path("/workspace") == _root() / "workspace"
    assert be._resolve_path("/") == _root()
    # New (nonexistent) paths resolve under the repo root, never drive root.
    assert str(be._resolve_path("/brand_new_dir/f.txt")).startswith(str(_root()))


def test_glob_output_feeds_read_directly():
    from src.agent.factory import RobustFilesystemBackend

    be = RobustFilesystemBackend(root_dir=_root(), virtual_mode=False)
    result = be.glob("workspace/projects/37kw/*.json")
    matches = result.get("matches", []) if isinstance(result, dict) else result.matches
    assert matches, "expected glob hits"
    glob_path = matches[0]["path"] if isinstance(matches[0], dict) else matches[0].path
    assert "\\" in glob_path  # raw Windows form, as the agent sees it
    content = be.read(glob_path, limit=30)
    if isinstance(content, dict):
        error, file_data = content.get("error"), content.get("file_data") or {}
    else:
        error, file_data = content.error, content.file_data or {}
    text = file_data.get("content", "") if isinstance(file_data, dict) else str(file_data)
    assert error is None
    assert "targets" in (text or "")


def test_middleware_validate_path_patched():
    import src.agent.factory  # noqa: F401  (import installs the patch)
    import deepagents.middleware._fs_interrupt as _fsi
    import deepagents.middleware.filesystem as _fsm

    for mod in (_fsm, _fsi):
        assert mod.validate_path(str(_spec_file())).startswith("/workspace/")


def test_fallback_deny_pattern_matches():
    import wcmatch.glob as wcglob

    from deepagents.middleware.filesystem import _FS_WCMATCH_FLAGS

    # The explore-subagent fallback write-deny must match real call paths;
    # the old "/" pattern matched nothing.
    assert wcglob.globmatch("/workspace/x", "/**", flags=_FS_WCMATCH_FLAGS)
    assert not wcglob.globmatch("/workspace/x", "/", flags=_FS_WCMATCH_FLAGS)


def test_virtual_mode_containment_kept():
    from src.agent.factory import RobustFilesystemBackend

    be = RobustFilesystemBackend(root_dir=_root(), virtual_mode=True)
    ok = be._resolve_path(str(_spec_file()))
    assert ok.resolve() == _spec_file().resolve()
    with pytest.raises(ValueError):
        be._resolve_path("C:\\Windows\\System32\\x.txt")
