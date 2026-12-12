"""Tests for agent factory helpers (no LLM construction — key-free)."""

from __future__ import annotations

from src.agent.factory import _summarize_fraction, scoring_policy_block


def test_summarize_fraction_default_and_env(monkeypatch):
    monkeypatch.delenv("MOTOR_SUMMARIZE_FRACTION", raising=False)
    assert _summarize_fraction() == 0.5
    monkeypatch.setenv("MOTOR_SUMMARIZE_FRACTION", "0.3")
    assert _summarize_fraction() == 0.3
    for bad in ("bogus", "", "0.05", "0.95", "-1"):
        monkeypatch.setenv("MOTOR_SUMMARIZE_FRACTION", bad)
        assert _summarize_fraction() == 0.5


def test_prompt_unchanged_when_scoring_on(monkeypatch):
    # Auto-scoring ON appends nothing (token cost identical to before).
    monkeypatch.setenv("MOTOR_AUTO_SCORE", "1")
    assert scoring_policy_block() == ""


def test_explorer_uses_read_only_wiki_and_parameter_rag(monkeypatch):
    import deepagents
    from src.agent import factory

    captured = {}

    def fake_create_deep_agent(**kwargs):
        captured.update(kwargs)
        return object()

    monkeypatch.setattr(deepagents, "create_deep_agent", fake_create_deep_agent)
    factory.build_agent(model=object())

    subagents = captured["subagents"]
    explorer = next(s for s in subagents if s["name"] == "motor-explore")
    explorer_tool_names = {getattr(t, "name", getattr(t, "__name__", str(t))) for t in explorer["tools"]}

    assert "search_motorcad_parameters" in explorer_tool_names
    assert "search_motorcad_parameters_many" in explorer_tool_names
    assert "wiki_read_tool" in explorer_tool_names
    assert "recall_project_notes" in explorer_tool_names
    # Read-only guarantee: no writer tools on motor-explore.
    assert "wiki_tool" not in explorer_tool_names
    assert "ingest_paper_to_wiki" not in explorer_tool_names
    assert "record_project_note" not in explorer_tool_names

