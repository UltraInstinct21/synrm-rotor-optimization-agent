"""Wiki Agent Tool — enables Deep Agents to search, read, list, and update durable wiki knowledge in workspace/wiki.

Routing: use `search` for a single local fact (esp. Motor-CAD variable names
— mandatory before any set/get of an unverified name). Use `read` on
`motorcad/parameter_database/parameters/<Name>.md` for the exact spec sheet
once search names the parameter. For multi-doc synthesis use
`research_subgraph`; for web info use `tavily_search`.
"""

from __future__ import annotations

import json
import os
import posixpath
import re
import threading
from pathlib import Path

from langchain_core.tools import tool
from src.config.settings import WIKI_ROOT

WIKI_DIR = WIKI_ROOT

# The parameter_database/parameters/ tree holds ~13k per-parameter detail
# sheets (64 MB). Category sheets in parameter_database/categories/ already
# name every parameter, so default search skips the detail sheets.
_SEARCH_SKIP_DIRS = {"parameters"}
_LIST_CAP_DEFAULT = 200
_MAX_SEARCH_FILE_BYTES = 2 * 1024 * 1024
_MAX_READ_CHARS = 12000
_PARAM_NAME_RE = re.compile(r"^[A-Za-z][A-Za-z0-9_\[\]]*$")

# Token-budget guards: every match below is re-sent to the LLM on EVERY later
# turn of the task, so search output is capped aggressively. Broad queries
# once returned 100 line-matches (~32k chars); defaults now stay small and
# exact spec sheets are surfaced instead of searched around.
_MAX_SEARCH_FILES = 25
_MAX_LINES_PER_FILE = 3
_SEARCH_DEFAULT_LIMIT = 15
_SEARCH_MAX_LIMIT = 100

# Tiny TTL cache: wiki pages are ~200 indexed files re-read on every search.
# Repeat lookups in one task (or across turns) hit memory instead of disk.
# TTL comfortably exceeds a Motor-CAD solve (~600 s) so post-solve re-queries
# hit cache instead of re-scanning.
_SEARCH_CACHE: dict = {}
_SEARCH_CACHE_TTL_S = 1800.0
_SEARCH_CACHE_MAX = 512


def _search_cache_get(key: tuple):
    import time as _time

    entry = _SEARCH_CACHE.get(key)
    if not entry:
        return None
    ts, payload = entry
    if _time.time() - ts > _SEARCH_CACHE_TTL_S:
        _SEARCH_CACHE.pop(key, None)
        return None
    return payload


def _search_cache_put(key: tuple, payload: str) -> None:
    import time as _time

    if len(_SEARCH_CACHE) >= _SEARCH_CACHE_MAX:
        oldest = min(_SEARCH_CACHE, key=lambda k: _SEARCH_CACHE[k][0])
        _SEARCH_CACHE.pop(oldest, None)
    _SEARCH_CACHE[key] = (_time.time(), payload)


def clear_wiki_search_cache() -> None:
    """Invalidate cached wiki search payloads (tests, wiki edits)."""
    _SEARCH_CACHE.clear()


# ---------------------------------------------------------------------------
# Write safety: per-path locks + protected (immutable) wiki areas.
# ---------------------------------------------------------------------------
_PATH_LOCKS: dict[str, threading.Lock] = {}
_PATH_LOCKS_GUARD = threading.Lock()

# Wiki-relative prefixes that routine wiki_tool writes must never touch.
_PROTECTED_PREFIXES = (
    ("raw", "raw sources are immutable evidence"),
    ("motorcad/parameter_database", "the Motor-CAD parameter database is generated reference data"),
    (".obsidian", "Obsidian vault configuration is not agent-writable"),
)


def get_wiki_path_lock(path: Path) -> threading.Lock:
    """Return the (shared) lock serializing writes to one wiki file."""
    key = os.path.normcase(os.path.abspath(str(path)))
    with _PATH_LOCKS_GUARD:
        lock = _PATH_LOCKS.get(key)
        if lock is None:
            lock = _PATH_LOCKS[key] = threading.Lock()
        return lock


def _is_protected_wiki_path(rel_path: str) -> str | None:
    """Return an error message if wiki-relative `rel_path` is protected, else None."""
    norm = posixpath.normpath(str(rel_path).strip().replace("\\", "/")).lstrip("/").lower()
    for prefix, why in _PROTECTED_PREFIXES:
        if norm == prefix or norm.startswith(prefix + "/"):
            return (f"Write refused: '{rel_path}' is under protected path '{prefix}/' ({why}). "
                    "These paths are immutable for routine wiki writes; write notes under "
                    "research/, concepts/, or projects/ instead.")
    return None


def _invalidate_caches() -> None:
    """Drop every cache derived from wiki contents (best-effort for research)."""
    global _PARAMETER_STEMS
    _SEARCH_CACHE.clear()
    _PARAMETER_STEMS = None
    try:
        from src.tools.research.research_tool import clear_research_cache

        clear_research_cache()
    except Exception:
        pass


def _safe_wiki_path(page_path: str) -> Path | None:
    """Validate page_path to prevent path traversal outside WIKI_DIR."""
    try:
        clean = Path(page_path.strip())
        target = (WIKI_DIR / clean).resolve()
        wiki_res = WIKI_DIR.resolve()
        if wiki_res in target.parents or target == wiki_res:
            return target
    except Exception:
        pass
    return None


def _iter_wiki_files(scope: str = "indexed"):
    """Yield wiki .md files. scope='indexed' skips parameter detail sheets."""
    for root, dirs, files in os.walk(WIKI_DIR):
        if scope != "all":
            dirs[:] = [d for d in dirs if d not in _SEARCH_SKIP_DIRS]
        for name in files:
            if name.lower().endswith(".md"):
                yield Path(root) / name


def _exact_parameter_sheet(query: str) -> Path | None:
    """Fast path: if query looks like an exact Motor-CAD name, resolve its spec sheet directly."""
    name = query.strip().strip("\"'`")
    if not name or not _PARAM_NAME_RE.match(name) or len(name) > 80:
        return None
    candidate = WIKI_DIR / "motorcad" / "parameter_database" / "parameters" / f"{name}.md"
    try:
        if candidate.is_file():
            return candidate
    except OSError:
        pass
    return None


def _score_file(text_lower: str, title_lower: str, query_lower: str, terms: list[str],
                rel_path: str = "") -> tuple[int, int]:
    """Rank: exact-query hits in title > exact-query hits in body > term hits.

    Path-aware bias: per-parameter spec sheets and category indexes carry
    signal; generic data_types/*.md glue tables match everything and carry
    almost none, so they sink to the bottom instead of filling the budget.
    """
    title_hits = text_lower.count(query_lower) if query_lower else 0
    in_title = 1 if query_lower and query_lower in title_lower else 0
    term_hits = sum(text_lower.count(t) for t in terms if t)
    score = title_hits * 3 + term_hits
    rel = (rel_path or "").replace("\\", "/")
    if "/parameters/" in rel:
        score += 100000
    elif "/categories/" in rel:
        score += 1000
    elif "/data_types/" in rel:
        score -= 50000
    return (in_title, score)


_PARAMETER_STEMS: dict[str, str] | None = None


def _parameter_stems() -> dict[str, str]:
    """Map lowercased parameter-sheet stem -> wiki-relative path (cached).

    Lets multi-word queries (e.g. 'ShaftTorque result SynRM') surface the
    exact spec sheet instead of drowning in full-text matches.
    """
    global _PARAMETER_STEMS
    if _PARAMETER_STEMS is None:
        stems: dict[str, str] = {}
        params_dir = WIKI_DIR / "motorcad" / "parameter_database" / "parameters"
        try:
            for p in params_dir.iterdir():
                if p.is_file() and p.suffix.lower() == ".md":
                    stems.setdefault(p.stem.lower(), "motorcad/parameter_database/parameters/" + p.name)
        except OSError:
            pass
        _PARAMETER_STEMS = stems
    return _PARAMETER_STEMS


def _related_sheets(terms: list[str], limit: int = 5) -> list[str]:
    """Exact spec sheets for query terms that name parameters (max `limit`)."""
    stems = _parameter_stems()
    out: list[str] = []
    for t in terms:
        rel = stems.get(t)
        if rel and rel not in out:
            out.append(rel)
        if len(out) >= limit:
            break
    return out


@tool
def wiki_tool(
    action: str,
    query: str = "",
    page_path: str = "",
    content: str = "",
    scope: str = "indexed",
    offset: int = 0,
    limit: int = 15,
    max_chars: int = 12000,
) -> str:
    """Local wiki (workspace/wiki): search/read/list/write. Mandatory before any UNVERIFIED Motor-CAD name.

    For parameter discovery by description, search with scope='parameters'
    to retrieve ranked parameter records with units and source paths.
    Exact name (e.g. 'ShaftTorque') fast-paths to its spec sheet — then read
    motorcad/parameter_database/parameters/<Name>.md. scope 'indexed' (default,
    skips 13k detail sheets) vs 'all' (slow full scan). Search output is
    hard-capped (default 15 line-matches from at most 25 files) because every
    match is re-sent to the LLM on later turns — ask for more via limit, or
    read the exact sheet named in related_sheets.

    Args:
        action: 'search' (query) | 'read'/'write' (page_path [+content]) | 'list'.
        query: Search term. limit: max matches (1-100).
        page_path: Wiki-relative path. max_chars: read cap (500-100k).
        offset: list/read pagination start.

    Returns:
        JSON {status, action, matches|content|wiki_pages|bytes_written}.
    """
    WIKI_DIR.mkdir(parents=True, exist_ok=True)
    if not action or not action.strip():
        return json.dumps({"status": "error", "error": "Action parameter required."})

    action_clean = action.strip().lower()

    if action_clean == "list":
        try:
            try:
                offset_i = max(0, int(offset))
            except (TypeError, ValueError):
                offset_i = 0
            try:
                limit_i = max(1, min(int(limit), 1000))
            except (TypeError, ValueError):
                limit_i = _LIST_CAP_DEFAULT
            files = sorted(
                str(p.relative_to(WIKI_DIR)).replace("\\", "/")
                for p in _iter_wiki_files("all")
            )
            page = files[offset_i:offset_i + limit_i]
            payload = {
                "status": "success",
                "action": "list",
                "wiki_pages": page,
                "total_count": len(files),
                "offset": offset_i,
            }
            if offset_i + limit_i < len(files):
                payload["truncated"] = True
                payload["next_offset"] = offset_i + limit_i
            return json.dumps(payload, indent=2)
        except Exception as e:
            return json.dumps({"status": "error", "error": f"Failed to list wiki pages: {e}"})

    elif action_clean == "search":
        if not query or not query.strip():
            return json.dumps({"status": "error", "error": "query parameter required for search action"})
        try:
            limit_i = max(1, min(int(limit), _SEARCH_MAX_LIMIT))
        except (TypeError, ValueError):
            limit_i = _SEARCH_DEFAULT_LIMIT
        if scope == "parameters":
            from src.tools.wiki.parameter_tool import lookup_motorcad_parameters

            return json.dumps(lookup_motorcad_parameters(query, limit_i, WIKI_DIR), indent=2)
        cache_key = (query.strip().lower(), scope, limit_i)
        cached = _search_cache_get(cache_key)
        if cached is not None:
            return cached
        # Fast path: exact Motor-CAD parameter name -> spec sheet, no scan.
        exact = _exact_parameter_sheet(query)
        if exact is not None:
            try:
                text = exact.read_text(encoding="utf-8", errors="replace")
                rel = str(exact.relative_to(WIKI_DIR)).replace("\\", "/")
                return json.dumps({
                    "status": "success",
                    "action": "search",
                    "query": query.strip(),
                    "scope": scope,
                    "exact_parameter_match": rel,
                    "matches": [{"page": rel, "line_number": 1, "content": text[:500]}],
                    "hint": f"Full spec via wiki_tool(action='read', page_path='{rel}')",
                }, indent=2)
            except Exception:
                pass
        matches: list[dict] = []
        files_scanned = 0
        query_clean = query.strip()
        query_lower = query_clean.lower()
        # Extra terms improve ranking for multi-word queries.
        terms = [t.lower() for t in re.split(r"\s+", query_lower) if len(t) > 2]
        scored_files: list[tuple[tuple[int, int], Path, str]] = []
        for p in _iter_wiki_files(scope):
            try:
                if p.stat().st_size > _MAX_SEARCH_FILE_BYTES:
                    continue
                files_scanned += 1
                text = p.read_text(encoding="utf-8", errors="replace")
                text_lower = text.lower()
                if query_lower not in text_lower and not any(t in text_lower for t in terms):
                    continue
                title_lower = p.stem.replace("_", " ").lower()
                rel = str(p.relative_to(WIKI_DIR)).replace("\\", "/")
                scored_files.append((_score_file(text_lower, title_lower, query_lower, terms, rel), p, text))
            except Exception:
                continue
        # Rank: title matches first, then hit density. Cap file reads for context.
        scored_files.sort(key=lambda item: (item[0][0], item[0][1]), reverse=True)
        truncated = False
        files_used: set[str] = set()
        for _, p, text in scored_files:
            rel_path = str(p.relative_to(WIKI_DIR)).replace("\\", "/")
            if rel_path not in files_used and len(files_used) >= _MAX_SEARCH_FILES:
                truncated = True
                break
            lines = text.splitlines()
            per_file = 0
            for line_no, line in enumerate(lines, 1):
                if query_lower in line.lower() or any(t in line.lower() for t in terms):
                    if len(matches) >= limit_i:
                        truncated = True
                        break
                    if per_file >= _MAX_LINES_PER_FILE:
                        truncated = True
                        break
                    matches.append({
                        "page": rel_path,
                        "line_number": line_no,
                        "content": line.strip()[:300],
                    })
                    files_used.add(rel_path)
                    per_file += 1
            if len(matches) >= limit_i:
                truncated = True
                break
        # Auto-fallback: indexed scope found nothing and query looks like a
        # parameter — retry the full scan once before giving up.
        if not matches and scope != "all" and _PARAM_NAME_RE.match(query_clean):
            return wiki_tool.invoke({
                "action": "search", "query": query_clean, "scope": "all",
                "limit": limit_i,
            })
        related = _related_sheets(terms)
        payload_obj: dict = {
            "status": "success",
            "action": "search",
            "query": query_clean,
            "scope": scope,
            "files_scanned": files_scanned,
            "files_matched": len(scored_files),
            "matches": matches,
            "truncated": truncated,
        }
        if related:
            payload_obj["related_sheets"] = related
            payload_obj["hint"] = ("Exact spec sheet(s) exist — read via "
                                   "wiki_tool(action='read', page_path='...') instead of more searching.")
        payload = json.dumps(payload_obj, indent=2)
        _search_cache_put(cache_key, payload)
        return payload

    elif action_clean == "read":
        if not page_path:
            return json.dumps({"status": "error", "error": "page_path parameter required for read action"})
        target = _safe_wiki_path(page_path)
        if target is None or not target.exists() or not target.is_file():
            return json.dumps({"status": "error", "error": f"Wiki page not found or path invalid: {page_path}"})
        try:
            try:
                offset_i = max(0, int(offset))
            except (TypeError, ValueError):
                offset_i = 0
            try:
                max_chars_i = max(500, min(int(max_chars), 100000))
            except (TypeError, ValueError):
                max_chars_i = _MAX_READ_CHARS
            text = target.read_text(encoding="utf-8", errors="replace")
            total = len(text)
            chunk = text[offset_i:offset_i + max_chars_i]
            payload = {"status": "success", "action": "read", "page_path": page_path,
                       "content": chunk, "total_chars": total, "offset": offset_i}
            if offset_i + max_chars_i < total:
                payload["truncated"] = True
                payload["next_offset"] = offset_i + max_chars_i
            return json.dumps(payload, indent=2)
        except Exception as e:
            return json.dumps({"status": "error", "error": f"Failed to read wiki page: {e}"})

    elif action_clean in ("write", "update"):
        if not page_path or not content:
            return json.dumps({"status": "error", "error": "page_path and content parameters required for write action"})
        if len(content) > 200_000:
            return json.dumps({"status": "error", "error": "content exceeds 200,000 chars. Split into smaller pages."})
        target = _safe_wiki_path(page_path)
        if target is None:
            return json.dumps({"status": "error", "error": f"Invalid or prohibited wiki path: {page_path}"})
        try:
            rel_path = target.relative_to(WIKI_DIR.resolve()).as_posix()
        except ValueError:
            return json.dumps({"status": "error", "error": f"Invalid or prohibited wiki path: {page_path}"})
        # Check both the raw input and the resolved path (catches ./raw/x, ../ tricks, case variants).
        protected = _is_protected_wiki_path(rel_path) or _is_protected_wiki_path(page_path)
        if protected:
            return json.dumps({"status": "error", "error": protected})
        try:
            with get_wiki_path_lock(target):
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content, encoding="utf-8")
            _invalidate_caches()  # wiki changed — drop stale search hits + research reports
            return json.dumps({"status": "success", "action": "write", "page_path": rel_path, "bytes_written": len(content)}, indent=2)
        except Exception as e:
            return json.dumps({"status": "error", "error": f"Failed to write wiki page: {e}"})

    else:
        return json.dumps({
            "status": "error",
            "error": f"Unknown action '{action}'. Supported actions: 'search', 'read', 'list', 'write'."
        })


_READ_ONLY_ACTIONS = ("search", "read", "list")


@tool
def wiki_read_tool(
    action: str,
    query: str = "",
    page_path: str = "",
    scope: str = "indexed",
    offset: int = 0,
    limit: int = 15,
    max_chars: int = 12000,
) -> str:
    """READ-ONLY local wiki (workspace/wiki): search/read/list. Cannot write. PARALLEL-SAFE.

    Same behavior as wiki_tool for these actions. For Motor-CAD parameter
    discovery prefer search_motorcad_parameters (or scope='parameters').

    Args:
        action: 'search' (query) | 'read' (page_path) | 'list'. 'write'/'update' are rejected.
        query: Search term. limit: max matches (1-100).
        page_path: Wiki-relative path. max_chars: read cap (500-100k).
        offset: list/read pagination start.

    Returns:
        JSON {status, action, matches|content|wiki_pages}.
    """
    action_clean = (action or "").strip().lower()
    if not action_clean:
        return json.dumps({"status": "error", "error": "Action parameter required."})
    if action_clean not in _READ_ONLY_ACTIONS:
        if action_clean in ("write", "update"):
            msg = (f"wiki_read_tool is read-only; action '{action_clean}' is not permitted. "
                   "Ask the main agent to persist wiki changes.")
        else:
            msg = f"Unknown action '{action}'. Supported read-only actions: 'search', 'read', 'list'."
        return json.dumps({"status": "error", "error": msg})
    return wiki_tool.invoke({
        "action": action_clean, "query": query, "page_path": page_path, "scope": scope,
        "offset": offset, "limit": limit, "max_chars": max_chars,
    })


__all__ = ["wiki_tool", "wiki_read_tool", "clear_wiki_search_cache", "get_wiki_path_lock"]
