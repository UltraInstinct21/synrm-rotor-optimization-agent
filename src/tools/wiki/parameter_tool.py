"""Motor-CAD parameter lookup — shared RAG retriever behind one read-only tool.

``lookup_motorcad_parameters`` is the single implementation used by both
``search_motorcad_parameters`` and ``wiki_tool(action="search", scope="parameters")``,
so both entry points return identical records and source paths.
"""

from __future__ import annotations

import json
from pathlib import Path

from langchain_core.tools import tool

BUILD_COMMAND = "python -m src.parameter_search --build"
_DEFAULT_LIMIT = 5
_MAX_LIMIT = 100
_HINT = ("Verify units and input_output role on the returned page before generating code; "
         "a non-empty vector match alone does not confirm a variable.")


def _clamp_limit(limit) -> int:
    try:
        return max(1, min(int(limit), _MAX_LIMIT))
    except (TypeError, ValueError):
        return _DEFAULT_LIMIT


def _default_wiki_dir() -> Path:
    from src.config.settings import WIKI_ROOT

    return Path(WIKI_ROOT)


def lookup_motorcad_parameters(query: str, limit: int = _DEFAULT_LIMIT,
                               wiki_dir: Path | None = None) -> dict:
    """Retrieve ranked Motor-CAD parameter records (dict, JSON-serialisable)."""
    if not isinstance(query, str) or not query.strip():
        return {"status": "error", "error": "query parameter required (non-empty string)."}
    query_clean = query.strip()
    limit_i = _clamp_limit(limit)
    wiki = Path(wiki_dir) if wiki_dir is not None else _default_wiki_dir()

    try:
        from src import parameter_search

        records = parameter_search.search(query_clean, limit_i, wiki)
        return {
            "status": "success",
            "action": "search",
            "scope": "parameters",
            "query": query_clean,
            "matches": records,
            "hint": _HINT,
        }
    except (FileNotFoundError, ImportError) as exc:
        reason = str(exc) or exc.__class__.__name__
        try:
            from src.parameter_search import exact_sheet_lookup

            rec = exact_sheet_lookup(query_clean, wiki)
        except Exception:
            rec = None
        if rec is not None:
            return {
                "status": "success",
                "action": "search",
                "scope": "parameters",
                "query": query_clean,
                "matches": [rec],
                "index_available": False,
                "warning": ("Parameter vector index unavailable; returned exact-sheet match only. "
                            f"Build the index with: {BUILD_COMMAND}"),
            }
        return {
            "status": "error",
            "error": (f"Parameter index unavailable ({reason}) and no exact sheet matches "
                      f"'{query_clean}'. Build the index (and install the parameter-search extra) first."),
            "build_command": BUILD_COMMAND,
        }
    except Exception as exc:  # noqa: BLE001 - surface any retrieval failure as a tool error
        return {"status": "error", "error": str(exc)}


@tool
def search_motorcad_parameters(query: str, limit: int = 5) -> str:
    """Look up Motor-CAD parameters by exact name OR engineering description. READ-ONLY, PARALLEL-SAFE.

    Default route for every Motor-CAD variable lookup (exact names, descriptions,
    units, input/output role). Returns ranked records with parameter_name,
    category, units, input_output, data_type, default_value, description and
    the source `page` (read it via wiki_tool/wiki_read_tool for the full sheet).
    A non-empty result does not prove a match: check units and input_output
    on the record before using a name in code. Use search_motorcad_parameters_many
    for several lookups at once.

    Args:
        query: Exact parameter name (e.g. 'ShaftTorque') or description.
        limit: max records, 1-100 (default 5).

    Returns:
        JSON {status, action, scope, query, matches[records], hint} or {status:'error', ...}.
    """
    return json.dumps(lookup_motorcad_parameters(query, limit), indent=2)


__all__ = ["lookup_motorcad_parameters", "search_motorcad_parameters", "BUILD_COMMAND"]
