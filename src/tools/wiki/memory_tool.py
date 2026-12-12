"""Deep Agents tools for durable project notes (record + cross-session recall)."""

from __future__ import annotations

import json

from langchain_core.tools import tool

from src.wiki.project_memory import recall_notes, record_note


@tool
def record_project_note(
    ref_id: str,
    title: str,
    action: str,
    observed_outcome: str,
    interpretation: str,
    evidence_links_json: str = "[]",
    next_question: str = "",
    note_type: str = "decision",
    model_or_operating_point: str = "",
    is_hypothesis: bool = False,
    project_slug: str = "",
) -> str:
    """Persist a durable project note (decision/run/failure/observation).

    Use a STABLE ref_id (e.g. 'dec_rotor_barrier_01', 'run_phase1_sweep') so a
    retry updates the same note instead of duplicating it. Link the note to real
    evidence (ledger entries, specs, scripts, models, artifacts) via
    evidence_links_json. Label an untested explanation with is_hypothesis=True.

    Args:
        ref_id: Stable run or decision reference (same ref_id updates in place).
        title: Short note title.
        action: What was done.
        observed_outcome: What actually happened (results, not guesses).
        interpretation: Why it happened; hypothesis when is_hypothesis=True.
        evidence_links_json: JSON array of path strings to real artifacts.
        next_question: What to investigate next.
        note_type: 'decision' | 'run' | 'failure' | 'observation'.
        model_or_operating_point: Model/operating point when it affects meaning.
        is_hypothesis: True when the interpretation is untested.
        project_slug: Defaults to the active project ($MOTOR_PROJECT / /project use).

    Returns:
        JSON {status, project_slug, ref_id, note_path, updated_existing, evidence_links}.
    """
    try:
        links = json.loads(evidence_links_json or "[]")
        if not isinstance(links, list):
            raise ValueError("expected a JSON array of path strings")
    except Exception as exc:
        return json.dumps({
            "status": "error",
            "error": f"evidence_links_json must be a JSON array of strings: {exc}",
        })

    try:
        result = record_note(
            ref_id=ref_id,
            title=title,
            action=action,
            observed_outcome=observed_outcome,
            evidence_links=links,
            interpretation=interpretation,
            next_question=next_question,
            note_type=note_type,
            model_or_operating_point=model_or_operating_point,
            is_hypothesis=is_hypothesis,
            project_slug=project_slug,
        )
    except Exception as exc:
        return json.dumps({"status": "error", "error": str(exc)})
    return json.dumps(result, indent=2, ensure_ascii=False)


@tool
def recall_project_notes(
    query: str = "",
    project_slug: str = "",
    include_other_projects: bool = False,
    limit: int = 5,
) -> str:
    """Recall durable notes for cross-session context. READ-ONLY, parallel-safe.

    Defaults to the active project only; switching projects never attributes
    project A's decisions to project B. Set include_other_projects=True to
    search all projects — every note then carries source_project and
    is_active_project, with active-project notes ranked first.

    Args:
        query: Optional keyword filter; empty returns the most recent notes.
        project_slug: Defaults to the active project.
        include_other_projects: Search all project folders (explicitly tagged).
        limit: Max notes to return (default 5).

    Returns:
        JSON {status, project_slug, authority_note, notes, count}.
    """
    try:
        result = recall_notes(
            query=query,
            project_slug=project_slug,
            include_other_projects=include_other_projects,
            limit=limit,
        )
    except Exception as exc:
        return json.dumps({"status": "error", "error": str(exc)})
    return json.dumps(result, indent=2, ensure_ascii=False)


__all__ = ["record_project_note", "recall_project_notes"]
