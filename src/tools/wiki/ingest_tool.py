"""Paper ingestion agent tool — writes a paper page and its concept links to the wiki.

Complements `wiki_tool` (read/search/write of whole pages): this tool owns the
paper + concept ingestion workflow, so ingesting the same paper twice updates
the same pages instead of duplicating claims.
"""

from __future__ import annotations

import json

from langchain_core.tools import tool
from src.config.settings import WIKI_ROOT
from src.wiki.ingest import ingest_paper


def _json_list(raw: str, label: str) -> list:
    """Parse a JSON list argument; empty/blank means []."""
    if not (raw or "").strip():
        return []
    try:
        value = json.loads(raw)
    except json.JSONDecodeError as exc:
        raise ValueError(f"{label} is not valid JSON: {exc}") from exc
    if not isinstance(value, list):
        raise ValueError(f"{label} must be a JSON list, got {type(value).__name__}")
    return value


@tool
def ingest_paper_to_wiki(
    raw_path: str,
    title: str,
    citation: str,
    machine_context: str = "",
    doi: str = "",
    assumptions_json: str = "[]",
    methods_json: str = "[]",
    reported_metrics_json: str = "[]",
    claims_json: str = "[]",
    concepts_json: str = "[]",
    motorcad_parameters_json: str = "[]",
    limitations_json: str = "[]",
    conflicts_json: str = "[]",
) -> str:
    """Ingest one research paper into the wiki: paper page + concept links.

    The raw file at `raw_path` is only read (never modified); its bytes are
    hashed into a stable source fingerprint. Identity is the normalized DOI,
    else the fingerprint, so re-ingesting the same paper updates the same
    paper page. Claims must carry an anchor (page/equation/figure/table).
    Motor-CAD names are verified against the parameter database first — an
    unverified name is recorded as unresolved, never as a verified mapping.

    Args:
        raw_path: Path to the immutable raw paper (PDF, text, note).
        title: Paper title. citation: Full citation.
        machine_context: Motor topology / rating / operating point studied.
        doi: DOI if known (gives a stable paper identity).
        claims_json: [{"claim", "anchor", "confidence", "inferred"}].
        concepts_json: [{"name", "summary", "synonyms", "claims", "conflicts",
            "inferred_relationships"}].
        motorcad_parameters_json: [{"name", "role"}] or ["VariableName"].
        assumptions_json/methods_json/reported_metrics_json/limitations_json/
        conflicts_json: JSON lists of strings (or metric objects).

    Returns:
        JSON {status, paper_id, paper_page, raw_path, updated_existing,
        concepts_reused, concepts_created, verified_parameters,
        unresolved_parameters}.
    """
    try:
        result = ingest_paper(
            raw_path=raw_path,
            title=title,
            citation=citation,
            machine_context=machine_context,
            doi=doi,
            assumptions=_json_list(assumptions_json, "assumptions_json"),
            methods=_json_list(methods_json, "methods_json"),
            reported_metrics=_json_list(reported_metrics_json, "reported_metrics_json"),
            claims=_json_list(claims_json, "claims_json"),
            concepts=_json_list(concepts_json, "concepts_json"),
            motorcad_parameters=_json_list(motorcad_parameters_json,
                                           "motorcad_parameters_json"),
            limitations=_json_list(limitations_json, "limitations_json"),
            conflicts=_json_list(conflicts_json, "conflicts_json"),
            wiki_root=WIKI_ROOT,
        )
    except Exception as exc:
        return json.dumps({"status": "error", "error": str(exc)})
    return json.dumps(result, indent=2)


__all__ = ["ingest_paper_to_wiki"]
