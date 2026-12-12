"""Tests for the optional auto-scoring policy ($MOTOR_AUTO_SCORE)."""

from __future__ import annotations

import json

from src.agent.factory import scoring_policy_block
from src.motor.scoring import auto_score_enabled
from src.motor.spec import load_spec, specs_dir
from src.tools.execution import _ledger_hook


def _spec():
    return load_spec(specs_dir() / "synrm_45kw.json")


def _stdout():
    payload = {"params": {"L1_Diameter": 100},
               "results": {"torque": 143.0, "input_power_w": 46000,
                           "speed_rpm": 3000, "power_factor": 0.87}}
    return "CANDIDATE_RESULT: " + json.dumps(payload) + "\n"


def test_flag_default_on_and_toggle(monkeypatch):
    monkeypatch.delenv("MOTOR_AUTO_SCORE", raising=False)
    assert auto_score_enabled() is True
    for off in ("0", "false", "no", "off", " 0 "):
        monkeypatch.setenv("MOTOR_AUTO_SCORE", off)
        assert auto_score_enabled() is False
    monkeypatch.setenv("MOTOR_AUTO_SCORE", "1")
    assert auto_score_enabled() is True


def test_prompt_policy_block(monkeypatch):
    monkeypatch.setenv("MOTOR_AUTO_SCORE", "0")
    assert "AUTO-SCORING IS OFF" in scoring_policy_block()
    monkeypatch.setenv("MOTOR_AUTO_SCORE", "1")
    assert scoring_policy_block() == ""


def _hook(monkeypatch, tmp_path, value):
    import src.motor.spec as spec_mod

    monkeypatch.setattr(spec_mod, "load_active_spec", lambda *a, **k: _spec())
    if value is None:
        monkeypatch.delenv("MOTOR_AUTO_SCORE", raising=False)
    else:
        monkeypatch.setenv("MOTOR_AUTO_SCORE", value)
    monkeypatch.setenv("MOTOR_LEDGER_DIR", str(tmp_path))
    return _ledger_hook(_stdout(), "fake.py", "success")


def test_hook_scores_by_default(monkeypatch, tmp_path):
    from src.motor.ledger import load_ledger

    summary = _hook(monkeypatch, tmp_path, None)
    assert summary["scored"] is True
    assert "best_objective_this_run" in summary
    rows = load_ledger(_spec().slug, tmp_path)
    assert rows and rows[0].get("scored") is True and "objective" in rows[0]


def test_hook_skips_scoring_when_disabled(monkeypatch, tmp_path):
    from src.motor.ledger import load_ledger

    summary = _hook(monkeypatch, tmp_path, "0")
    assert summary["scored"] is False
    assert "best_objective_this_run" not in summary
    rows = load_ledger(_spec().slug, tmp_path)
    assert rows and "objective" not in rows[0] and rows[0].get("scored") is False
