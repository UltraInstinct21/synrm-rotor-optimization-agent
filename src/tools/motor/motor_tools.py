"""Motor-design tools — validate candidates BEFORE solves, score AFTER solves.

Both tools resolve the active project spec ($MOTOR_PROJECT >
projects/active.json > legacy specs/active.json > example template).
They are machine-agnostic: new projects only need a new project folder
(workspace/projects/<slug>/spec.json), no code changes.
"""

from __future__ import annotations

import json

from langchain_core.tools import tool


@tool
def validate_motor_params(params_json: str, spec_path: str = "") -> str:
    """Check candidate geometry vs active spec BEFORE every solve (<< 90s FEA). PARALLEL-SAFE.

    Encodes ranges, ordering (L1<L2<L3), minima, locked params. N candidates?
    Use batch_validate_params instead.

    Args:
        params_json: JSON {param: value}, e.g. '{"L1_Diameter": 100}'.
        spec_path: Explicit spec file (empty = active spec).

    Returns:
        JSON {status ok|error, errors[], warnings[], spec}.
    """
    from src.motor.spec import load_active_spec
    from src.motor.validate import validate_parameters

    try:
        params = json.loads(params_json) if isinstance(params_json, str) else params_json
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"status": "error", "error": f"params_json is not valid JSON: {e}"}, indent=2)
    try:
        spec = load_active_spec(spec_path)
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Cannot load machine spec: {e}"}, indent=2)
    result = validate_parameters(params if isinstance(params, dict) else {}, spec)
    result["status"] = "ok" if result["ok"] else "error"
    result["spec"] = spec.project
    return json.dumps(result, indent=2)


@tool
def score_motor_result(results_json: str, spec_path: str = "") -> str:
    """Score solve outputs vs spec AFTER every solve (objective lower=better). PARALLEL-SAFE.

    Manual scoring entry point — auto-scoring after solves is governed by
    $MOTOR_AUTO_SCORE (/score on|off; default on). When auto-scoring is off,
    call this only on demand (user asked for compliance, optimization milestone).

    Derives shaft power/efficiency from torque+power+speed. Spec numbers come
    from spec.json — never copy them into scripts. N results? Use
    batch_score_results instead.

    Args:
        results_json: JSON of MEASURED outputs, e.g. '{"torque": 100.0,
            "input_power_w": 35000, "speed_rpm": 3000, "power_factor": 0.87}'.
        spec_path: Explicit spec file (empty = active spec).

    Returns:
        JSON {objective, checks[{key,value,target/min,passed}], all_passed, spec}.
    """
    from src.motor.scoring import score_candidate
    from src.motor.spec import load_active_spec

    try:
        results = json.loads(results_json) if isinstance(results_json, str) else results_json
    except (json.JSONDecodeError, TypeError) as e:
        return json.dumps({"status": "error", "error": f"results_json is not valid JSON: {e}"}, indent=2)
    try:
        spec = load_active_spec(spec_path)
    except Exception as e:
        return json.dumps({"status": "error", "error": f"Cannot load machine spec: {e}"}, indent=2)
    out = score_candidate(results if isinstance(results, dict) else {}, spec)
    out["spec"] = spec.project
    return json.dumps(out, indent=2)


__all__ = ["score_motor_result", "validate_motor_params"]
