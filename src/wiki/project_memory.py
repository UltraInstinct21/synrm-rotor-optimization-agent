"""Project-scoped durable memory — notes and cross-session recall.

Durable narrative notes live at ``<wiki_root>/projects/<slug>/<ref_id>.md``.
A stable ``ref_id`` makes a retry update the same note instead of creating a
duplicate. Recall is project-isolated by default so switching projects never
attributes one project's decisions to another.

Current targets and pass/fail still come from ``spec.json`` and ``ledger.jsonl``;
these notes preserve historical rationale and evidence links only.
"""

from __future__ import annotations

import json
import re
import threading
from datetime import datetime
from pathlib import Path

from src.config import settings
from src.config.projects import get_active_slug, sanitize_slug, validate_slug

AUTHORITY_NOTE = (
    "Read current targets/bounds from active spec.json and scores/pass-fail from "
    "ledger.jsonl; project notes preserve historical rationale and evidence links."
)

_NOTE_TYPES = ("decision", "run", "failure", "observation")
_REF_RE = re.compile(r"[^A-Za-z0-9_.-]")


# ── Resolution helpers ────────────────────────────────────────────────────

def _resolve_wiki_root(wiki_root: Path | None) -> Path:
    """Explicit root wins; otherwise read settings at call time (patch-friendly)."""
    if wiki_root is not None:
        return Path(wiki_root)
    return Path(settings.WIKI_ROOT)


def _resolve_slug(project_slug: str) -> str:
    raw = (project_slug or "").strip()
    if not raw:
        active = get_active_slug()
        if not active:
            raise ValueError(
                "No active project is set and no project_slug was supplied. "
                "Set $MOTOR_PROJECT, run '/project use <slug>', or pass project_slug explicitly."
            )
        return validate_slug(active)
    return validate_slug(sanitize_slug(raw))


def _safe_ref_id(ref_id: str) -> str:
    raw = (ref_id or "").strip()
    if not raw:
        raise ValueError("ref_id must be a non-empty stable run or decision reference.")
    safe = _REF_RE.sub("_", raw).strip("._-")
    if not safe or safe in (".", ".."):
        raise ValueError(f"ref_id '{ref_id}' does not produce a safe note filename.")
    return safe


def _rel_posix(path: Path, root: Path) -> str:
    try:
        return path.relative_to(root).as_posix()
    except ValueError:
        return path.as_posix()


# ── Per-path serialization ────────────────────────────────────────────────

try:  # another worker may provide a shared wiki path lock
    from src.tools.wiki.wiki_tool import get_wiki_path_lock as _shared_path_lock
except Exception:  # pragma: no cover - import is best-effort
    _shared_path_lock = None

_LOCAL_LOCKS: dict[str, threading.RLock] = {}
_LOCAL_LOCKS_GUARD = threading.Lock()


def _lock_for(path: Path):
    """Return a re-entrant lock dedicated to one note/index path."""
    if _shared_path_lock is not None:
        try:
            return _shared_path_lock(str(path))
        except Exception:
            pass
    key = str(path)
    with _LOCAL_LOCKS_GUARD:
        return _LOCAL_LOCKS.setdefault(key, threading.RLock())


def _invalidate_caches() -> None:
    """Best-effort invalidation of wiki search and research caches after a write."""
    try:
        from src.tools.wiki.wiki_tool import clear_wiki_search_cache
        clear_wiki_search_cache()
    except Exception:
        pass
    try:
        from src.tools.research.research_tool import clear_research_cache
        clear_research_cache()
    except Exception:
        pass


# ── Markdown note / frontmatter serialization ────────────────────────────

def _yaml_scalar(value) -> str:
    # JSON strings/arrays are valid YAML scalars/flow sequences.
    return json.dumps(value, ensure_ascii=False)


def _render_note(
    *,
    project_slug: str,
    ref_id: str,
    note_type: str,
    title: str,
    date: str,
    updated_at: str,
    is_hypothesis: bool,
    model_or_operating_point: str,
    evidence_links: list[str],
    action: str,
    observed_outcome: str,
    interpretation: str,
    next_question: str,
) -> str:
    frontmatter = "\n".join([
        "---",
        f"project_slug: {_yaml_scalar(project_slug)}",
        f"ref_id: {_yaml_scalar(ref_id)}",
        f"note_type: {_yaml_scalar(note_type)}",
        f"title: {_yaml_scalar(title)}",
        f"date: {_yaml_scalar(date)}",
        f"is_hypothesis: {_yaml_scalar(bool(is_hypothesis))}",
        f"model_or_operating_point: {_yaml_scalar(model_or_operating_point)}",
        f"evidence_links: {_yaml_scalar(evidence_links)}",
        f"updated_at: {_yaml_scalar(updated_at)}",
        "---",
    ])
    evidence = "\n".join(f"- `{link}`" for link in evidence_links) if evidence_links else "- (none)"
    hypothesis_badge = (
        "\n> [Hypothesis - Untested] Hypothesis (untested) — verify before acting on it.\n"
        if is_hypothesis else ""
    )
    sections = [
        frontmatter,
        "",
        f"# {title}",
        "",
        f"Project: `{project_slug}` · Ref: `{ref_id}` · Type: `{note_type}` · Date: {date}",
        "",
        "## Action",
        "",
        action or "(none)",
        "",
        "## Observed Outcome",
        "",
        observed_outcome or "(none)",
        "",
        "## Evidence",
        "",
        evidence,
        "",
        "## Interpretation",
        "",
        hypothesis_badge.strip("\n"),
        interpretation or "(none)",
        "",
        "## Next Question",
        "",
        next_question or "(none)",
        "",
    ]
    return "\n".join(sections)


def _body_without_frontmatter(text: str) -> str:
    """Drop YAML frontmatter so keys like 'note_type' never pollute keyword filters."""
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return text
    for idx, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            return "\n".join(lines[idx + 1:])
    return text


def _parse_frontmatter(text: str) -> dict:
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    end = None
    for idx, line in enumerate(lines[1:], 1):
        if line.strip() == "---":
            end = idx
            break
    if end is None:
        return {}
    data: dict = {}
    for line in lines[1:end]:
        if ":" not in line:
            continue
        key, raw = line.split(":", 1)
        key = key.strip()
        raw = raw.strip()
        try:
            data[key] = json.loads(raw)
        except Exception:
            data[key] = raw
    return data


# ── Per-project index ─────────────────────────────────────────────────────

def _md_cell(value: str) -> str:
    return str(value or "").replace("|", r"\|").replace("\n", " ")


def _update_index(project_dir: Path, index_path: Path, project_slug: str) -> None:
    """Rebuild the project index from the notes currently on disk (idempotent)."""
    with _lock_for(index_path):
        rows: list[tuple[str, str, str, str, str]] = []
        for note in sorted(project_dir.glob("*.md")):
            if note.name == "index.md":
                continue
            try:
                fm = _parse_frontmatter(note.read_text(encoding="utf-8", errors="replace"))
            except Exception:
                fm = {}
            rows.append((
                str(fm.get("ref_id") or note.stem),
                str(fm.get("date") or ""),
                str(fm.get("note_type") or ""),
                str(fm.get("title") or note.stem),
                note.name,
            ))
        lines = [
            f"# Project notes: {project_slug}",
            "",
            "Auto-generated by `record_note`; stable `ref_id` rows are updated in place.",
            "",
            "| ref_id | date | note_type | title | note |",
            "|---|---|---|---|---|",
        ]
        for row in rows:
            lines.append("| " + " | ".join(_md_cell(cell) for cell in row) + " |")
        index_path.write_text("\n".join(lines) + "\n", encoding="utf-8")


# ── Public API ────────────────────────────────────────────────────────────

def record_note(
    ref_id: str,
    title: str,
    action: str,
    observed_outcome: str,
    evidence_links: list[str],
    interpretation: str,
    next_question: str = "",
    note_type: str = "decision",
    model_or_operating_point: str = "",
    is_hypothesis: bool = False,
    date: str = "",
    project_slug: str = "",
    wiki_root: Path | None = None,
) -> dict:
    """Write (or idempotently update) one durable project note and its index.

    ``ref_id`` is the stable run/decision identity: repeating a call with the
    same ref_id updates that note and reports ``updated_existing=True``.
    """
    slug = _resolve_slug(project_slug)
    safe_ref = _safe_ref_id(ref_id)
    ntype = (note_type or "decision").strip().lower()
    if ntype not in _NOTE_TYPES:
        raise ValueError(
            f"invalid note_type '{note_type}': choose from {', '.join(_NOTE_TYPES)}"
        )
    root = _resolve_wiki_root(wiki_root)
    project_dir = root / "projects" / slug
    note_path = project_dir / f"{safe_ref}.md"
    index_path = project_dir / "index.md"

    stamp = (date or "").strip() or datetime.now().isoformat(timespec="seconds")
    links = [str(link) for link in (evidence_links or [])]

    project_dir.mkdir(parents=True, exist_ok=True)
    with _lock_for(note_path):
        existed = note_path.exists()
        if existed:
            try:
                old_fm = _parse_frontmatter(
                    note_path.read_text(encoding="utf-8", errors="replace")
                )
                stamp = str(old_fm.get("date") or stamp)
            except Exception:
                pass
        content = _render_note(
            project_slug=slug,
            ref_id=safe_ref,
            note_type=ntype,
            title=str(title or safe_ref),
            date=stamp,
            updated_at=datetime.now().isoformat(timespec="seconds"),
            is_hypothesis=bool(is_hypothesis),
            model_or_operating_point=str(model_or_operating_point or ""),
            evidence_links=links,
            action=str(action or ""),
            observed_outcome=str(observed_outcome or ""),
            interpretation=str(interpretation or ""),
            next_question=str(next_question or ""),
        )
        note_path.write_text(content, encoding="utf-8")

    _update_index(project_dir, index_path, slug)
    _invalidate_caches()
    return {
        "status": "success",
        "project_slug": slug,
        "ref_id": safe_ref,
        "note_path": _rel_posix(note_path, root),
        "updated_existing": existed,
        "evidence_links": links,
    }


def _load_note(path: Path, root: Path, source_project: str, is_active: bool) -> dict:
    text = path.read_text(encoding="utf-8", errors="replace")
    fm = _parse_frontmatter(text)
    links = fm.get("evidence_links")
    if not isinstance(links, list):
        links = []
    return {
        "source_project": source_project,
        "is_active_project": bool(is_active),
        "ref_id": str(fm.get("ref_id") or path.stem),
        "title": str(fm.get("title") or path.stem),
        "date": str(fm.get("date") or ""),
        "note_type": str(fm.get("note_type") or "decision"),
        "is_hypothesis": bool(fm.get("is_hypothesis", False)),
        "evidence_links": [str(link) for link in links],
        "note_path": _rel_posix(path, root),
        "content": text,
        "authority_note": AUTHORITY_NOTE,
    }


def _iter_notes(directory: Path, root: Path, source_project: str, is_active: bool):
    try:
        files = sorted(p for p in directory.glob("*.md") if p.name != "index.md")
    except OSError:
        return
    for path in files:
        try:
            yield _load_note(path, root, source_project, is_active)
        except Exception:
            continue


def recall_notes(
    query: str = "",
    project_slug: str = "",
    include_other_projects: bool = False,
    limit: int = 5,
    wiki_root: Path | None = None,
) -> dict:
    """Recall durable notes for a project (active project only by default).

    With ``include_other_projects=True`` every note is tagged with its
    ``source_project`` and ``is_active_project`` flag, and active-project notes
    are ranked first.
    """
    slug = _resolve_slug(project_slug)
    root = _resolve_wiki_root(wiki_root)
    projects_dir = root / "projects"
    try:
        limit_i = max(1, int(limit))
    except (TypeError, ValueError):
        limit_i = 5
    terms = [t for t in re.split(r"\s+", (query or "").strip().lower()) if t]

    candidates: list[dict] = []
    if not include_other_projects:
        candidates.extend(_iter_notes(projects_dir / slug, root, slug, True))
    else:
        try:
            dirs = sorted(p for p in projects_dir.iterdir() if p.is_dir())
        except OSError:
            dirs = []
        for directory in dirs:
            source = directory.name
            candidates.extend(
                _iter_notes(directory, root, source, source == slug)
            )

    scored: list[tuple[int, str, dict]] = []
    for note in candidates:
        matches = 0
        if terms:
            blob = " ".join((
                note["title"], note["ref_id"], note["note_type"],
                _body_without_frontmatter(note["content"]),
            )).lower()
            matches = sum(1 for term in terms if term in blob)
            if not matches:
                continue
        scored.append((matches, note["date"], note))

    # Active project first, then keyword coverage, then most recent.
    scored.sort(
        key=lambda item: (item[2]["is_active_project"], item[0], item[1]),
        reverse=True,
    )
    notes = [item[2] for item in scored[:limit_i]]
    return {
        "status": "success",
        "project_slug": slug,
        "query": (query or "").strip(),
        "include_other_projects": bool(include_other_projects),
        "authority_note": AUTHORITY_NOTE,
        "notes": notes,
        "count": len(notes),
    }


__all__ = ["AUTHORITY_NOTE", "record_note", "recall_notes"]
