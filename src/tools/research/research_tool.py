"""Research Subgraph wrapper — wraps the LangGraph research pipeline for Deep Agents."""
from __future__ import annotations

import json

from langchain_core.tools import tool

_MAX_REPORT_CHARS = 12000
# Repeat research questions in one session skip 2 LLM calls via this TTL cache.
_RESEARCH_CACHE: dict = {}
_RESEARCH_CACHE_TTL_S = 600.0
_RESEARCH_CACHE_MAX = 64
# Must match the actual report dict keys produced by synthesize_research_report.
_TRUNCATABLE_LIST_KEYS = (
    "sources",
    "extracted_claims",
    "equations_or_constraints",
    "conflicts_or_uncertainties",
    "recommended_wiki_updates",
    "recommended_code_targets",
    "domain_terms",
    "messages",
)


def _truncate_report(result: dict) -> str:
    """Serialize the report, trimming oversized list fields to cap the payload."""
    text = json.dumps(result, indent=2, default=str)
    if len(text) <= _MAX_REPORT_CHARS:
        return text

    trimmed = dict(result)
    for key in _TRUNCATABLE_LIST_KEYS:
        value = trimmed.get(key)
        if isinstance(value, list) and len(value) > 5:
            trimmed[key] = value[:5] + [f"... truncated ({len(value) - 5} more)"]
    text = json.dumps(trimmed, indent=2, default=str)
    if len(text) > _MAX_REPORT_CHARS:
        text = text[:_MAX_REPORT_CHARS] + "\n... [report truncated to fit context]"
    return text


@tool
async def research_subgraph(question: str) -> str:
    """LOCAL-only synthesis over SEVERAL wiki docs (no web). Single fact -> wiki_tool; web -> tavily_search.

    Repeats served from cache (no extra LLM calls).

    Args:
        question: Specific question (include exact parameter names if relevant).

    Returns:
        Truncated JSON {summary, claims, equations, conflicts, confidence, sources}.
    """
    from src.research.graph import run_research

    if not question or not question.strip():
        return json.dumps({
            "status": "error",
            "error": "Question parameter cannot be empty.",
        }, indent=2)

    import time as _time

    key = question.strip().lower()
    entry = _RESEARCH_CACHE.get(key)
    if entry and (_time.time() - entry[0]) < _RESEARCH_CACHE_TTL_S:
        return entry[1]
    try:
        result = await run_research(question)
        payload = _truncate_report(result if isinstance(result, dict) else {"report": result})
        if len(_RESEARCH_CACHE) >= _RESEARCH_CACHE_MAX:
            oldest = min(_RESEARCH_CACHE, key=lambda k: _RESEARCH_CACHE[k][0])
            _RESEARCH_CACHE.pop(oldest, None)
        _RESEARCH_CACHE[key] = (_time.time(), payload)
        return payload
    except Exception as e:
        return json.dumps({
            "status": "error",
            "error": f"Failed to execute research subgraph: {e}",
            "question": question,
        }, indent=2)


def clear_research_cache() -> None:
    """Drop cached research reports (call after the wiki changes)."""
    _RESEARCH_CACHE.clear()


__all__ = ["research_subgraph", "clear_research_cache"]