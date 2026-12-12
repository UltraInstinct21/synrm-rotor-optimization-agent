"""Paper and concept ingestion for the engineering wiki.

Contract (docs/parameter-rag-and-engineering-wiki.md, "Ingesting a paper and
matching concepts"):

- The raw paper is immutable: it is only read, and hashed for provenance.
- Identity is stable (normalized DOI, else a source fingerprint), so ingesting
  the same paper twice updates the same pages instead of duplicating claims.
- Claims keep their source anchor; unverified Motor-CAD names stay unresolved;
  disagreements and inferred relationships are labelled, never collapsed.
"""

from __future__ import annotations

import hashlib
import json
import re
import threading
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

_INDEX_START = "<!-- auto-ingest-index:start -->"
_INDEX_END = "<!-- auto-ingest-index:end -->"
_CONCEPT_KEYS = {"title", "aliases", "synonyms", "tags"}
_SLUG_MAX = 64

# One lock per wiki page: two ingests of the same paper must not interleave
# read-modify-write. wiki_tool has no get_wiki_path_lock, so this local map is
# the fallback.
_LOCKS: dict[str, threading.Lock] = {}
_LOCKS_GUARD = threading.Lock()


def _default_wiki_root() -> Path:
    from src.config.settings import WIKI_ROOT

    return WIKI_ROOT


# ── identity ────────────────────────────────────────────────────────────


def _normalize_doi(doi: str) -> str:
    value = (doi or "").strip().lower()
    value = re.sub(r"^https?://(dx\.)?doi\.org/", "", value)
    value = re.sub(r"^doi:\s*", "", value)
    return value.strip()


def _norm(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", " ", str(text).lower()).strip()


def _slugify(text: str, fallback: str = "paper") -> str:
    slug = re.sub(r"[^a-z0-9]+", "-", str(text).lower()).strip("-")
    return slug[:_SLUG_MAX].rstrip("-") or fallback


def _identity(raw_path: str | Path, doi: str, citation: str,
              title: str) -> tuple[str, str, str]:
    """Return (paper_id, filename slug, source_fingerprint) — all deterministic."""
    path = Path(raw_path)
    digest = ""
    if path.is_file():
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
    if digest:
        fingerprint = f"sha256:{digest}"
    else:  # virtual source (not on disk): hash what identifies it
        seed = f"{citation}\n{title}".encode("utf-8")
        digest = hashlib.sha256(seed).hexdigest()
        fingerprint = f"sha256:{digest}"

    doi_norm = _normalize_doi(doi)
    paper_id = f"doi:{doi_norm}" if doi_norm else f"sha256:{digest[:16]}"
    slug = _slugify(paper_id)
    if len(slug) >= _SLUG_MAX:  # keep truncated slugs collision-free
        slug = f"{slug[: _SLUG_MAX - 9]}-{hashlib.sha256(paper_id.encode()).hexdigest()[:8]}"
    return paper_id, slug, fingerprint


# ── file helpers ────────────────────────────────────────────────────────


@contextmanager
def _path_lock(path: Path):
    try:
        from src.tools.wiki.wiki_tool import get_wiki_path_lock

        lock = get_wiki_path_lock(path)
    except Exception:
        key = str(Path(path).resolve()).lower()
        with _LOCKS_GUARD:
            lock = _LOCKS.setdefault(key, threading.Lock())
    with lock:
        yield


def _update_page(path: Path, update) -> str:
    """Read-modify-write one page under its lock; `update` maps text -> text."""
    with _path_lock(path):
        path.parent.mkdir(parents=True, exist_ok=True)
        current = path.read_text(encoding="utf-8") if path.is_file() else ""
        updated = update(current)
        path.write_text(updated, encoding="utf-8")
        return updated


def _upsert_block(text: str, start: str, end: str, body: str) -> str:
    """Insert or replace one marked block; the body is never duplicated."""
    block = f"{start}\n{body.strip()}\n{end}"
    first = text.find(start)
    if first == -1:
        head = text.rstrip("\n")
        return (head + "\n\n" if head else "") + block + "\n"
    last = text.find(end, first)
    if last == -1:  # broken marker: drop the orphan and re-emit
        return text[:first] + block + "\n" + text[first + len(start):]
    return text[:first] + block + text[last + len(end):]


def _marker(paper_id: str, edge: str) -> str:
    return f"<!-- paper-link:{paper_id}:{edge} -->"


def _read_frontmatter(path: Path) -> dict[str, str]:
    """Top-level YAML scalars of a sheet header, flattened to strings."""
    try:
        text = path.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return {}
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}
    meta: dict[str, str] = {}
    for line in lines[1:]:
        if line.strip() == "---":
            break
        key, sep, value = line.partition(":")
        if sep and not line.startswith((" ", "-", "\t")):
            meta[key.strip()] = value.strip().strip("'\"")
    return meta


def _cell(value) -> str:
    return str(value or "-").replace("|", "/").replace("\n", " ").strip() or "-"


# ── Motor-CAD parameter verification ────────────────────────────────────


def _parameter_items(items) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    for item in items or []:
        if isinstance(item, dict):
            name = str(item.get("name") or item.get("parameter_name") or "").strip()
            role = str(item.get("role") or "").strip()
        else:
            name, role = str(item).strip(), ""
        if name:
            out.append((name, role))
    return out


def _search_parameter_sheet(name: str, wiki_root: Path) -> Path | None:
    """RAG fallback — accepted only on an exact identifier match."""
    try:
        from src.parameter_search import search

        for record in search(name, 1, wiki_root):
            if str(record.get("parameter_name", "")).lower() != name.lower():
                continue
            page = record.get("page")
            sheet = wiki_root / page if page else None
            if sheet is not None and sheet.is_file():
                return sheet
    except Exception:  # index missing / optional deps absent
        return None
    return None


def verify_motorcad_parameters(items, wiki_root: Path) -> tuple[list[dict], list[dict]]:
    """Split requested names into verified mappings and unresolved names."""
    verified: list[dict] = []
    unresolved: list[dict] = []
    for name, role in _parameter_items(items):
        sheet = wiki_root / "motorcad" / "parameter_database" / "parameters" / f"{name}.md"
        if not sheet.is_file():
            sheet = _search_parameter_sheet(name, wiki_root)
        if sheet is None:
            unresolved.append({
                "parameter": name,
                "role": role,
                "status": "unresolved",
                "reason": "no exact parameter sheet in the wiki",
            })
            continue
        meta = _read_frontmatter(sheet)
        verified.append({
            "parameter_name": meta.get("parameter_name") or name,
            "role": role,
            "units": meta.get("units", ""),
            "input_output": meta.get("input_output", ""),
            "page": sheet.relative_to(wiki_root).as_posix(),
        })
    return verified, unresolved


# ── concept matching ────────────────────────────────────────────────────


def _page_terms(path: Path) -> set[str]:
    """Normalized identity terms of a concept page: stem, title, aliases, heading."""
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return set()
    lines = text.splitlines()
    if lines and lines[0].strip() == "---":
        close = next((i for i, l in enumerate(lines[1:], 1) if l.strip() == "---"),
                     len(lines))
        header, body = lines[1:close], lines[close + 1:]
    else:
        header, body = [], lines

    terms = {path.stem}
    key = ""
    for line in header:
        stripped = line.strip()
        if line.startswith((" ", "-", "\t")):
            if key in _CONCEPT_KEYS and stripped.startswith("-"):
                terms.add(stripped[1:].strip().strip("'\""))
            continue
        name, sep, value = line.partition(":")
        key = name.strip().lower()
        if sep and key in _CONCEPT_KEYS and value.strip():
            terms.add(value.strip().strip("'\""))
    for line in body:
        if line.startswith("# "):
            terms.add(line[2:].strip())
    return {t for t in (_norm(x) for x in terms) if t}


def find_concept_page(concepts_dir: Path, names: list[str]) -> Path | None:
    """First existing page whose stem/title/alias matches a name or synonym."""
    wanted = [n for n in (_norm(x) for x in names) if n]
    if not wanted or not concepts_dir.is_dir():
        return None
    by_term: dict[str, Path] = {}
    for page in sorted(concepts_dir.glob("*.md")):
        for term in _page_terms(page):
            by_term.setdefault(term, page)
    for name in wanted:
        if name in by_term:
            return by_term[name]
    # "torque ripple" should still find "Torque Ripple in Electric Motors".
    for name in wanted:
        if len(name.split()) < 2:
            continue
        for term, page in by_term.items():
            if name in term:
                return page
    return None


# ── rendering ───────────────────────────────────────────────────────────


def _bullets(items, empty: str = "- Not supplied.") -> str:
    lines = []
    for item in items or []:
        if isinstance(item, dict):
            lines.append("- " + "; ".join(f"{k}: {v}" for k, v in item.items()))
        else:
            lines.append(f"- {item}")
    return "\n".join(lines) if lines else empty


def _claims_md(claims) -> str:
    if not claims:
        return "No technical claims supplied — nothing recorded as verified."
    lines = []
    for number, claim in enumerate(claims, 1):
        if not isinstance(claim, dict):
            claim = {"claim": claim}
        inferred = "yes" if claim.get("inferred") else "no"
        lines.append(f"{number}. **Claim:** {claim.get('claim', '')}")
        lines.append(f"   - Anchor: {claim.get('anchor') or 'not stated'}")
        lines.append(f"   - Confidence: {claim.get('confidence') or 'unverified'}")
        lines.append(f"   - Inferred: {inferred}")
    return "\n".join(lines)


def _mappings_md(verified: list[dict], unresolved: list[dict]) -> str:
    out = ["### Verified mappings"]
    if verified:
        out.append("| Parameter | Role | Units | Input/Output | Sheet |")
        out.append("|---|---|---|---|---|")
        for item in verified:
            out.append(
                f"| `{item['parameter_name']}` | {_cell(item['role'])} | "
                f"{_cell(item['units'])} | {_cell(item['input_output'])} | "
                f"`{item['page']}` |"
            )
    else:
        out.append("- None — no Motor-CAD name was verified for this paper.")
    out.append("")
    out.append("### Unresolved names")
    if unresolved:
        for item in unresolved:
            out.append(
                f"- `{item['parameter']}` — **{item['status']}**: {item['reason']}"
            )
    else:
        out.append("- None.")
    return "\n".join(out)


def _render_paper_page(*, front: dict, title: str, citation: str, doi_norm: str,
                       raw_path: str, fingerprint: str, paper_id: str,
                       machine_context: str, assumptions, methods,
                       reported_metrics, claims, verified, unresolved,
                       limitations, conflicts, concept_links: list[str]) -> str:
    lines = ["---"]
    lines += [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in front.items()]
    lines.append("---")
    lines += [
        "",
        f"# {title}",
        "",
        "## Citation & Source",
        "",
        f"- Citation: {citation}",
        f"- DOI: {doi_norm or '—'}",
        f"- Paper ID: `{paper_id}`",
        f"- Raw source: `{raw_path}` (immutable — read only, never modified)",
        f"- Source fingerprint: `{fingerprint}`",
        "",
        "## Machine Context",
        "",
        machine_context.strip() or "Not stated in the supplied source material.",
        "",
        "## Assumptions",
        "",
        _bullets(assumptions),
        "",
        "## Methods",
        "",
        _bullets(methods),
        "",
        "## Reported Metrics",
        "",
        _bullets(reported_metrics),
        "",
        "## Technical Claims",
        "",
        _claims_md(claims),
        "",
        "## Motor-CAD Parameter Mappings",
        "",
        _mappings_md(verified, unresolved),
        "",
        "## Limitations & Conflicts",
        "",
        "### Limitations",
        "",
        _bullets(limitations),
        "",
        "### Conflicts (preserved, not resolved)",
        "",
        _bullets(
            [f"**Conflict:** {c}" if not str(c).startswith("**Conflict:**") else c
             for c in conflicts or []],
            empty="- No disagreement with other sources recorded.",
        ),
        "",
        "## Related Concepts",
        "",
        "\n".join(concept_links) if concept_links else "- None matched.",
        "",
    ]
    return "\n".join(lines)


def _concept_block(*, concept: dict, paper_id: str, slug: str, title: str,
                   raw_path: str, fingerprint: str, verified: list[dict],
                   unresolved: list[dict]) -> str:
    out = [f"## Paper contribution — {title}"]
    out.append(f"- Paper page: [[research/papers/{slug}|{title}]]")
    out.append(f"- Paper ID: `{paper_id}`")
    out.append(f"- Raw source: `{raw_path}` (fingerprint `{fingerprint}`)")
    summary = str(concept.get("summary") or "").strip()
    if summary:
        out.append(f"- Contribution: {summary}")

    out += ["", "**Claims**", ""]
    out.append(_bullets(concept.get("claims")))

    merged_conflicts = [c for c in concept.get("conflicts") or []]
    out += ["", "**Conflicts (preserved, not resolved)**", ""]
    out.append(_bullets(
        [f"**Conflict:** {c}" if not str(c).startswith("**Conflict:**") else c
         for c in merged_conflicts],
        empty="- None recorded.",
    ))

    inferred = [f"[Inferred] {i}" if not str(i).startswith("[Inferred]") else str(i)
                for i in concept.get("inferred_relationships") or []]
    out += ["", "**Inferred relationships**", ""]
    out.append(_bullets(inferred, empty="- None recorded."))

    if verified or unresolved:
        out += ["", "**Motor-CAD mappings**", ""]
        for item in verified:
            out.append(f"- `{item['parameter_name']}` — verified "
                       f"(`{item['page']}`, {_cell(item['units'])})")
        for item in unresolved:
            out.append(f"- `{item['parameter']}` — unresolved (no exact sheet)")
    return "\n".join(out)


def _render_concept_page(concept: dict) -> str:
    name = str(concept.get("name") or "").strip()
    synonyms = [str(s) for s in concept.get("synonyms") or []]
    summary = str(concept.get("summary") or "").strip()
    front = {
        "type": "concept",
        "title": name,
        "aliases": synonyms,
        "updated_at": _now(),
    }
    lines = ["---"]
    lines += [f"{key}: {json.dumps(value, ensure_ascii=False)}" for key, value in front.items()]
    lines += [
        "---",
        "",
        f"# {name}",
        "",
        "## Definition",
        "",
        summary or "Not yet stated — see the paper contributions below.",
        "",
        "## Sources",
        "",
    ]
    return "\n".join(lines)


def _now() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


# ── entry point ─────────────────────────────────────────────────────────


def _find_existing_paper_page(root: Path, paper_id: str, raw_path: str | Path) -> Path | None:
    """Reuse an existing paper page in `papers/` or `research/papers/` if identity or source matches."""
    raw_posix = str(raw_path).replace("\\", "/").strip().lower()
    raw_name = Path(raw_path).name.lower() if str(raw_path).strip() else ""
    for folder in (root / "papers", root / "research" / "papers"):
        if not folder.is_dir():
            continue
        for candidate in sorted(folder.glob("*.md")):
            meta = _read_frontmatter(candidate)
            if not meta:
                continue
            if meta.get("paper_id", "").strip().lower() == paper_id.lower():
                return candidate
            for key in ("raw_path", "source_file"):
                val = meta.get(key, "").replace("\\", "/").strip().lower()
                if not val:
                    continue
                if val == raw_posix or (raw_name and Path(val).name.lower() == raw_name):
                    return candidate
    return None


def ingest_paper(
    raw_path: str | Path,
    title: str,
    citation: str,
    machine_context: str = "",
    doi: str = "",
    assumptions: list | None = None,
    methods: list | None = None,
    reported_metrics: list | None = None,
    claims: list | None = None,
    concepts: list | None = None,
    motorcad_parameters: list | None = None,
    limitations: list | None = None,
    conflicts: list | None = None,
    wiki_root: str | Path | None = None,
) -> dict:
    """Write/update one paper page, link its concepts, refresh the log index."""
    title = (title or "").strip()
    citation = (citation or "").strip()
    if not title:
        raise ValueError("title is required")
    if not citation:
        raise ValueError("citation is required")

    root = Path(wiki_root) if wiki_root else _default_wiki_root()
    paper_id, slug, fingerprint = _identity(raw_path, doi, citation, title)
    doi_norm = _normalize_doi(doi)
    existing_page = _find_existing_paper_page(root, paper_id, raw_path)
    paper_page = existing_page if existing_page is not None else (root / "research" / "papers" / f"{slug}.md")
    updated_existing = paper_page.is_file()

    verified, unresolved = verify_motorcad_parameters(motorcad_parameters, root)

    concepts_reused: list[str] = []
    concepts_created: list[str] = []
    for concept in concepts or []:
        if not isinstance(concept, dict) or not str(concept.get("name") or "").strip():
            continue
        path, created = _upsert_concept(root, concept, paper_id=paper_id, slug=slug,
                                        title=title, raw_path=str(raw_path),
                                        fingerprint=fingerprint, verified=verified,
                                        unresolved=unresolved)
        rel = path.relative_to(root).as_posix()
        (concepts_created if created else concepts_reused).append(rel)

    concept_links = [f"- [[{c.replace('.md', '')}|{Path(c).stem}]]"
                     for c in concepts_reused + concepts_created]

    page_text = _render_paper_page(
        front={
            "paper_id": paper_id,
            "doi": doi_norm,
            "title": title,
            "citation": citation,
            "raw_path": str(raw_path),
            "source_fingerprint": fingerprint,
            "machine_context": machine_context or "",
            "updated_at": _now(),
        },
        title=title, citation=citation, doi_norm=doi_norm,
        raw_path=str(raw_path), fingerprint=fingerprint, paper_id=paper_id,
        machine_context=machine_context, assumptions=assumptions, methods=methods,
        reported_metrics=reported_metrics, claims=claims, verified=verified,
        unresolved=unresolved, limitations=limitations, conflicts=conflicts,
        concept_links=concept_links,
    )
    _update_page(paper_page, lambda _current: page_text)

    _update_log_index(root, slug=slug, title=title, doi=doi_norm,
                      machine_context=machine_context)
    _invalidate_caches()

    return {
        "status": "success",
        "paper_id": paper_id,
        "paper_page": paper_page.relative_to(root).as_posix(),
        "raw_path": str(raw_path),
        "updated_existing": updated_existing,
        "concepts_reused": concepts_reused,
        "concepts_created": concepts_created,
        "verified_parameters": verified,
        "unresolved_parameters": unresolved,
    }


def _upsert_concept(root: Path, concept: dict, *, paper_id: str, slug: str,
                    title: str, raw_path: str, fingerprint: str,
                    verified: list[dict], unresolved: list[dict]) -> tuple[Path, bool]:
    concepts_dir = root / "concepts"
    names = [str(concept.get("name") or "")] + [str(s) for s in concept.get("synonyms") or []]
    existing = find_concept_page(concepts_dir, names)
    block = _concept_block(
        concept=concept, paper_id=paper_id, slug=slug, title=title,
        raw_path=raw_path, fingerprint=fingerprint, verified=verified,
        unresolved=unresolved,
    )
    start, end = _marker(paper_id, "start"), _marker(paper_id, "end")
    if existing is not None:
        _update_page(existing, lambda current: _upsert_block(current, start, end, block))
        return existing, False

    path = concepts_dir / f"{_slugify(concept.get('name') or '', fallback='concept')}.md"
    skeleton = _render_concept_page(concept)
    # `or skeleton` covers a concurrent create of the same page.
    _update_page(path, lambda current: _upsert_block(current or skeleton, start, end, block))
    return path, True


def _update_log_index(root: Path, *, slug: str, title: str, doi: str,
                      machine_context: str) -> None:
    log_path = root / "log.md"
    row = (f"| [[research/papers/{slug}|{_cell(title)}]] | `{_cell(doi)}` | "
           f"{_cell(machine_context)} | {_now()} |")

    def update(current: str) -> str:
        text = current or "# Engineering Wiki Log\n"
        rows: dict[str, str] = {}
        first = text.find(_INDEX_START)
        if first != -1:
            last = text.find(_INDEX_END, first)
            inner = text[first + len(_INDEX_START): last if last != -1 else len(text)]
            for line in inner.splitlines():
                found = re.search(r"research/papers/([^\s|\]]+)", line)
                if found:
                    rows[found.group(1)] = line.strip()
        rows[slug] = row
        body = ["| Paper | DOI | Machine context | Updated |",
                "|---|---|---|---|"] + [rows[key] for key in sorted(rows)]
        return _upsert_block(text, _INDEX_START, _INDEX_END, "\n".join(body))

    _update_page(log_path, update)


def _invalidate_caches() -> None:
    """Best-effort: drop wiki-search and research caches after a write."""
    for module_name, func_name in (
        ("src.tools.wiki.wiki_tool", "clear_wiki_search_cache"),
        ("src.tools.research.research_tool", "clear_research_cache"),
    ):
        try:  # missing module/function (e.g. no research cache yet) is not an error
            module = __import__(module_name, fromlist=[func_name])
            getattr(module, func_name)()
        except Exception:
            pass


__all__ = ["ingest_paper", "verify_motorcad_parameters", "find_concept_page"]
