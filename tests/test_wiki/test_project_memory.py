"""Tests for project-scoped durable memory and cross-session recall."""

import json
from pathlib import Path

import pytest

from src.config import settings
from src.wiki import project_memory as pm


@pytest.fixture
def wiki_env(tmp_path, monkeypatch):
    """Isolate every test in a fresh wiki root and an explicit active project."""
    monkeypatch.setenv("MOTOR_PROJECT", "proj_a")
    monkeypatch.setattr(settings, "WIKI_ROOT", tmp_path / "wiki")
    return tmp_path / "wiki"


def _record(**overrides):
    base = dict(
        ref_id="dec_rotor_barrier_01",
        title="Freeze rotor barrier shape",
        action="Stopped varying barrier width after the phase-1 sweep.",
        observed_outcome="Average torque plateaued near the target within bounds.",
        evidence_links=[],
        interpretation="Wider barriers add no torque in the swept range.",
    )
    base.update(overrides)
    return pm.record_note(**base)


def test_record_and_recall_decision_with_real_artifact(wiki_env, tmp_path):
    artifact = tmp_path / "ledger_entry.json"
    artifact.write_text(json.dumps({"candidate": 7, "torque": 42.0}), encoding="utf-8")

    result = _record(evidence_links=[str(artifact)])
    assert result["status"] == "success"
    assert result["project_slug"] == "proj_a"
    assert result["updated_existing"] is False
    assert result["note_path"] == "projects/proj_a/dec_rotor_barrier_01.md"

    note_file = Path(wiki_env) / result["note_path"]
    assert note_file.exists()
    stored = note_file.read_text(encoding="utf-8")
    assert str(artifact) in stored
    assert "## Observed Outcome" in stored

    # A fresh call (no shared state) finds the note and its evidence.
    recalled = pm.recall_notes(query="barrier", project_slug="proj_a")
    assert recalled["count"] == 1
    note = recalled["notes"][0]
    assert note["ref_id"] == "dec_rotor_barrier_01"
    assert str(artifact) in note["content"]
    assert note["source_project"] == "proj_a"
    assert note["is_active_project"] is True
    assert str(artifact) in note["evidence_links"]
    assert "authority_note" in recalled


def test_same_ref_id_updates_note_idempotently(wiki_env):
    first = _record(observed_outcome="Initial observation.")
    second = _record(observed_outcome="Revised observation after checking the ledger.")

    assert first["updated_existing"] is False
    assert second["updated_existing"] is True
    assert first["note_path"] == second["note_path"]

    recalled = pm.recall_notes(project_slug="proj_a")
    assert recalled["count"] == 1, "a retry must not create a second note"
    assert "Revised observation" in recalled["notes"][0]["content"]
    assert "Initial observation" not in recalled["notes"][0]["content"]

    index = (Path(wiki_env) / "projects" / "proj_a" / "index.md").read_text(encoding="utf-8")
    assert index.count("| dec_rotor_barrier_01 |") == 1


def test_hypothesis_labeling_in_note_and_metadata(wiki_env):
    _record(is_hypothesis=True, interpretation="Maybe copper loss dominates.")
    note_file = Path(wiki_env) / "projects" / "proj_a" / "dec_rotor_barrier_01.md"
    stored = note_file.read_text(encoding="utf-8")
    assert "is_hypothesis: true" in stored
    assert "[Hypothesis - Untested]" in stored
    assert "Hypothesis (untested)" in stored

    note = pm.recall_notes(project_slug="proj_a")["notes"][0]
    assert note["is_hypothesis"] is True
    assert "Hypothesis" in note["content"]


def test_switching_active_project_does_not_leak_prior_decision(wiki_env, monkeypatch):
    monkeypatch.setenv("MOTOR_PROJECT", "proj_a")
    _record(title="Proj A barrier decision", ref_id="dec_a_only")

    monkeypatch.setenv("MOTOR_PROJECT", "proj_b")
    recalled = pm.recall_notes(query="Proj A barrier decision")
    assert recalled["project_slug"] == "proj_b"
    assert all(n["ref_id"] != "dec_a_only" for n in recalled["notes"])

    # Explicit proj_b scope is isolated too.
    scoped = pm.recall_notes(project_slug="proj_b")
    assert scoped["count"] == 0


def test_cross_project_recall_identifies_source_project(wiki_env, monkeypatch):
    monkeypatch.setenv("MOTOR_PROJECT", "proj_a")
    _record(ref_id="dec_a", title="Proj A decision")

    monkeypatch.setenv("MOTOR_PROJECT", "proj_b")
    pm.record_note(
        ref_id="run_b",
        title="Proj B sweep",
        action="Ran a sweep.",
        observed_outcome="Best candidate logged.",
        evidence_links=[],
        interpretation="Bounds need widening.",
        note_type="run",
    )

    recalled = pm.recall_notes(include_other_projects=True, limit=10)
    by_ref = {n["ref_id"]: n for n in recalled["notes"]}
    assert by_ref["dec_a"]["source_project"] == "proj_a"
    assert by_ref["dec_a"]["is_active_project"] is False
    assert by_ref["run_b"]["source_project"] == "proj_b"
    assert by_ref["run_b"]["is_active_project"] is True
    assert recalled["notes"][0]["ref_id"] == "run_b"  # active project ranked first


def test_no_active_project_and_no_slug_raises(wiki_env, monkeypatch):
    monkeypatch.setattr(pm, "get_active_slug", lambda: None)
    with pytest.raises(ValueError, match="active project"):
        pm.recall_notes()
