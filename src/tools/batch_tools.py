"""Batch helpers — parallel-safe read-only fan-outs for validation and wiki search.

These tools perform no solves and no writes, so they are safe to batch
in a single turn instead of issuing N sequential tool calls.
"""

from __future__ import annotations

import json

from langchain_core.tools import tool


@tool
def batch_validate_params(candidates_json: str, spec_path: str = "") -> str:
    """Validate up to 20 candidates in ONE call (not N validate calls). PARALLEL-SAFE, read-only.

    Args:
        candidates_json: JSON list of {param: value} dicts.
        spec_path: Explicit spec file (empty = active spec).

    Returns:
        JSON {status, results[{index, ok, errors}], spec}.
    """
    from src.motor.spec import load_active_spec
    from src.motor.validate import validate_parameters

    try:
        candidates = json.loads(candidates_json) if isinstance(candidates_json, str) else candidates_json
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"status": "error", "error": f"candidates_json is not valid JSON: {e}"}, indent=2)
    if not isinstance(candidates, list):
        return json.dumps({"status": "error", "error": "candidates_json must be a JSON list of param dicts"}, indent=2)
    if len(candidates) > 20:
        return json.dumps(
            {"status": "error", "error": f"Batch capped at 20 candidates, got {len(candidates)}. Split into smaller batches."},
            indent=2,
        )
    try:
        spec = load_active_spec(spec_path)
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Cannot load machine spec: {e}"}, indent=2)
    results: list[dict] = []
    for i, params in enumerate(candidates):
        if not isinstance(params, dict):
            results.append({"index": i, "ok": False, "errors": [f"Candidate {i} is not a JSON object"]})
            continue
        try:
            verdict = validate_parameters(params, spec)
            results.append({
                "index": i,
                "ok": bool(verdict.get("ok", False)),
                "errors": verdict.get("errors", []),
            })
        except Exception as e:
            results.append({"index": i, "ok": False, "errors": [f"Validation failed: {e}"]})
    return json.dumps({"status": "ok", "results": results, "spec": spec.project}, indent=2)


@tool
def batch_score_results(results_json: str, spec_path: str = "") -> str:
    """Score up to 20 result dicts in ONE call (not N score calls). PARALLEL-SAFE, read-only.

    Manual scoring entry point — auto-scoring after solves is governed by
    $MOTOR_AUTO_SCORE (/score on|off; default on).

    Args:
        results_json: JSON list of result dicts (torque/input_power_w/speed_rpm/...).
        spec_path: Explicit spec file (empty = active spec).

    Returns:
        JSON {status, results[{index, objective, all_passed, checks}], spec}.
    """
    from src.motor.scoring import score_candidate
    from src.motor.spec import load_active_spec

    try:
        items = json.loads(results_json) if isinstance(results_json, str) else results_json
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"status": "error", "error": f"results_json is not valid JSON: {e}"}, indent=2)
    if not isinstance(items, list):
        return json.dumps({"status": "error", "error": "results_json must be a JSON list of result dicts"}, indent=2)
    if len(items) > 20:
        return json.dumps(
            {"status": "error", "error": f"Batch capped at 20 results, got {len(items)}. Split into smaller batches."},
            indent=2,
        )
    try:
        spec = load_active_spec(spec_path)
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Cannot load machine spec: {e}"}, indent=2)
    results: list[dict] = []
    for i, res in enumerate(items):
        if not isinstance(res, dict):
            results.append({"index": i, "objective": float("inf"), "all_passed": False,
                            "error": f"Result {i} is not a JSON object"})
            continue
        try:
            out = score_candidate(res, spec)
            out["index"] = i
            results.append(out)
        except Exception as e:
            results.append({"index": i, "objective": float("inf"), "all_passed": False,
                            "error": f"Scoring failed: {e}"})
    return json.dumps({"status": "ok", "results": results, "spec": spec.project}, indent=2)


@tool
def wiki_search_many(queries_json: str, scope: str = "indexed", limit_per_query: int = 10) -> str:
    """Search up to 5 wiki queries in ONE call (not N wiki_tool calls). PARALLEL-SAFE, read-only.

    Args:
        queries_json: JSON list of query strings.
        scope: 'indexed' (default) or 'all'. limit_per_query: 1-100.

    Returns:
        JSON {status, per_query[{query, status, matches|error}]}.
    """
    from src.tools.wiki.wiki_tool import wiki_tool

    try:
        queries = json.loads(queries_json) if isinstance(queries_json, str) else queries_json
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"status": "error", "error": f"queries_json is not valid JSON: {e}"}, indent=2)
    if not isinstance(queries, list):
        return json.dumps({"status": "error", "error": "queries_json must be a JSON list of query strings"}, indent=2)
    if len(queries) > 5:
        return json.dumps(
            {"status": "error", "error": f"Batch capped at 5 queries, got {len(queries)}. Split into smaller batches."},
            indent=2,
        )
    try:
        limit_i = max(1, min(int(limit_per_query), 100))
    except (TypeError, ValueError):
        limit_i = 10
    per_query: list[dict] = []
    for q in queries:
        if not isinstance(q, str) or not q.strip():
            per_query.append({"query": q, "status": "error", "error": "Query must be a non-empty string"})
            continue
        try:
            raw = wiki_tool.invoke({"action": "search", "query": q.strip(), "scope": scope, "limit": limit_i})
            payload = json.loads(raw) if isinstance(raw, str) else raw
            if isinstance(payload, dict) and payload.get("status") == "success":
                entry: dict = {"query": q.strip(), "status": "success", "matches": payload.get("matches", [])}
                for key in ("exact_parameter_match", "files_scanned", "files_matched", "truncated", "hint",
                            "index_available", "warning", "build_command"):
                    if key in payload:
                        entry[key] = payload[key]
                per_query.append(entry)
            else:
                err = payload.get("error", "Unknown search error") if isinstance(payload, dict) else str(payload)
                entry = {"query": q.strip(), "status": "error", "error": err}
                if isinstance(payload, dict) and "build_command" in payload:
                    entry["build_command"] = payload["build_command"]
                per_query.append(entry)
        except Exception as e:
            per_query.append({"query": q.strip(), "status": "error", "error": f"Search failed: {e}"})
    return json.dumps({"status": "ok", "per_query": per_query}, indent=2)


@tool
def search_motorcad_parameters_many(queries_json: str, limit_per_query: int = 5) -> str:
    """Look up up to 10 Motor-CAD parameters in ONE call (not N lookups). PARALLEL-SAFE, read-only.

    Each query is an exact name or an engineering description, resolved by the
    same retriever as search_motorcad_parameters. Verify units/input_output on
    each returned record before using it in code.

    Args:
        queries_json: JSON list of query strings (max 10).
        limit_per_query: records per query, 1-100 (default 5).

    Returns:
        JSON {status:'ok', per_query[{query, status, matches|error, ...}]}.
    """
    from src.tools.wiki.parameter_tool import lookup_motorcad_parameters

    try:
        queries = json.loads(queries_json) if isinstance(queries_json, str) else queries_json
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"status": "error", "error": f"queries_json is not valid JSON: {e}"}, indent=2)
    if not isinstance(queries, list):
        return json.dumps({"status": "error", "error": "queries_json must be a JSON list of query strings"}, indent=2)
    if len(queries) > 10:
        return json.dumps(
            {"status": "error", "error": f"Batch capped at 10 queries, got {len(queries)}. Split into smaller batches."},
            indent=2,
        )
    try:
        limit_i = max(1, min(int(limit_per_query), 100))
    except (TypeError, ValueError):
        limit_i = 5
    per_query: list[dict] = []
    for q in queries:
        if not isinstance(q, str) or not q.strip():
            per_query.append({"query": q, "status": "error", "error": "Query must be a non-empty string"})
            continue
        try:
            payload = lookup_motorcad_parameters(q.strip(), limit_i)
        except Exception as e:
            per_query.append({"query": q.strip(), "status": "error", "error": f"Search failed: {e}"})
            continue
        if payload.get("status") == "success":
            entry = {"query": q.strip(), "status": "success", "matches": payload.get("matches", [])}
            for key in ("hint", "index_available", "warning"):
                if key in payload:
                    entry[key] = payload[key]
        else:
            entry = {"query": q.strip(), "status": "error", "error": payload.get("error", "Unknown search error")}
            if "build_command" in payload:
                entry["build_command"] = payload["build_command"]
        per_query.append(entry)
    return json.dumps({"status": "ok", "per_query": per_query}, indent=2)


__all__ = ["batch_validate_params", "batch_score_results", "wiki_search_many",
           "search_motorcad_parameters_many"]
