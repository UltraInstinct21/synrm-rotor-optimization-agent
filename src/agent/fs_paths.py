"""Windows-aware path compatibility for deepagents filesystem tools.

Problem (deepagents 0.7.x on Windows, ``virtual_mode=False``):
- ``glob``/``ls`` return raw Windows paths (``D:\\SRM\\Agent\\...``), but every
  filesystem tool (``read_file``/``ls``/``glob``/``grep``/``edit_file``/...)
  first calls deepagents' ``validate_path()``, which REJECTS any
  ``^[a-zA-Z]:`` path ("Windows absolute paths are not supported"). So glob
  output cannot be fed back into ``read_file`` without manual translation.
- ``/X`` paths are interpreted as drive-relative (``<cwd-drive>:\\X``), so
  ``/workspace/...`` resolves to ``D:\\workspace`` instead of the repo
  workspace at ``<root>/workspace``.

Fix (two coordinated layers):
1. ``windows_aware_validate_path`` — drop-in replacement installed over
   deepagents' ``validate_path`` (see ``install_windows_path_compat``).
   Windows-absolute spellings (``D:\\...``, ``D:/...``, ``/D:/...``) located
   under the repo root are rewritten to cwd-relative virtual paths
   (``/...``); anything outside the root keeps being rejected with a helpful
   message. Pure virtual paths delegate to the original validator, so
   traversal protection is unchanged.
2. Backend resolution (``resolve_app_path``, used by
   ``RobustFilesystemBackend._resolve_path``): a leading ``/`` means
   repo-root-relative FIRST (``/workspace/...`` -> ``<root>/workspace``),
   falling back to drive-relative (``/SRM/...`` -> ``D:\\SRM``) only when the
   repo-relative candidate does not exist. New (nonexistent) paths always
   resolve under the repo root so writes never escape to the drive root.
"""

from __future__ import annotations

import os
import re
from pathlib import Path

# Any Windows-absolute spelling, with or without a stray leading slash:
#   D:\x   D:/x   /D:/x   \D:\x   /D:\x
_WINDOWS_ABS_RE = re.compile(r"^[\\/]?[a-zA-Z]:[\\/]")


def normalize_windows_abs(key: str) -> Path | None:
    """Return the absolute Path for a Windows-absolute spelling, else None."""
    if not isinstance(key, str) or not key.strip():
        return None
    text = key.strip()
    if not _WINDOWS_ABS_RE.match(text):
        return None
    # Strip one stray leading slash so "/D:/x" -> "D:/x" (Path handles the rest).
    if text[0] in "/\\" and len(text) > 2 and text[1].isalpha() and text[2] == ":":
        text = text[1:]
    try:
        return Path(text)
    except Exception:
        return None


def to_virtual_under_cwd(abs_path: str | Path, cwd: str | Path) -> str | None:
    """Map an absolute path under ``cwd`` to a ``/rel`` virtual path.

    Returns None when ``abs_path`` is not inside ``cwd`` (case-insensitive
    on Windows via normcase). Never raises.
    """
    try:
        root = Path(cwd).resolve()
        full = Path(abs_path).resolve()
        rel = full.relative_to(root)
        return "/" + rel.as_posix()
    except Exception:
        return None


def resolve_app_path(key: str, cwd: str | Path) -> Path:
    """Resolve any supported path spelling to an absolute Path.

    Accepted: Windows absolutes (all spellings), repo-relative
    (``workspace/...``), and leading-slash paths. A leading slash means
    repo-root-relative first, drive-relative fallback second (only when the
    repo-relative candidate is missing but the drive-relative one exists).
    """
    root = Path(cwd).resolve()

    win = normalize_windows_abs(key)
    if win is not None:
        return win.resolve() if hasattr(win, "resolve") else win

    text = key.strip()
    if text.startswith("/") or text.startswith("\\"):
        stripped = text.lstrip("/\\")
        if not stripped or stripped == ".":
            return root
        candidate = (root / stripped.replace("/", os.sep)).resolve()
        try:
            exists = candidate.exists()
        except Exception:
            exists = False
        if exists:
            return candidate
        # Backward compat: "/SRM/..." historically meant <drive>:\SRM\...
        # (Windows drive-relative semantics). Honor it only when the
        # repo-relative candidate does not exist.
        try:
            drive = root.drive or (Path.cwd().resolve().drive if os.name == "nt" else "")
        except Exception:
            drive = ""
        if drive:
            drive_candidate = (Path(drive + os.sep) / stripped.replace("/", os.sep))
            try:
                if drive_candidate.exists():
                    return drive_candidate.resolve()
            except Exception:
                pass
        return candidate

    return (root / Path(text)).resolve()


def windows_aware_validate_path(path: str, cwd: str | Path) -> str:
    """Drop-in replacement for ``deepagents.backends.utils.validate_path``.

    Windows-absolute spellings under ``cwd`` are rewritten to ``/rel``
    virtual paths (which the backend resolves back to the same file, and
    which permission patterns like ``/**`` match). Outside ``cwd`` they are
    rejected as before. Everything else delegates to the original validator.
    """
    from deepagents.backends.utils import validate_path as _original

    win = normalize_windows_abs(path)
    if win is not None:
        virtual = to_virtual_under_cwd(win, cwd)
        if virtual is not None:
            return virtual
        msg = (
            f"Windows absolute paths outside the project root are not supported: {path}. "
            f"Use a path under the project root."
        )
        raise ValueError(msg)
    return _original(path)


def install_windows_path_compat(cwd: str | Path) -> None:
    """Install the Windows-aware ``validate_path`` into deepagents middleware.

    Patches ``deepagents.middleware.filesystem.validate_path`` and
    ``deepagents.middleware._fs_interrupt.validate_path`` (both imported the
    original by value). Idempotent. Only affects Windows-absolute spellings;
    pure virtual paths behave exactly as before.
    """
    from deepagents.backends import utils as _backend_utils

    original = _backend_utils.validate_path
    root = str(cwd)

    def _patched(path: str, **kwargs) -> str:
        win = normalize_windows_abs(path)
        if win is not None:
            return windows_aware_validate_path(path, root)
        return original(path, **kwargs)

    _patched.__name__ = "validate_path"
    _patched.__doc__ = original.__doc__

    import deepagents.middleware._fs_interrupt as _fsi
    import deepagents.middleware.filesystem as _fsm

    for _mod in (_fsm, _fsi):
        if getattr(_mod, "_windows_path_compat_installed", False):
            continue
        _mod.validate_path = _patched  # type: ignore[attr-defined]
        _mod._windows_path_compat_installed = True  # type: ignore[attr-defined]


__all__ = [
    "install_windows_path_compat",
    "normalize_windows_abs",
    "resolve_app_path",
    "to_virtual_under_cwd",
    "windows_aware_validate_path",
]
