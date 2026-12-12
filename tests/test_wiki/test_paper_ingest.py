"""Tests for paper + concept ingestion (idempotent, provenance-first).

Everything runs against a throwaway wiki under tmp_path — the real
workspace/wiki is never touched.
"""

from __future__ import annotations

import hashlib
import json

from src.wiki.ingest import ingest_paper

PARAMETER_SHEET = """---
type: motorcad_parameter
parameter_name: ShaftTorque
category: Magnetics
input_output: o/p
units: Nm
confidence: Verified
---

# ShaftTorque

## Description

Shaft torque result, Nm.
"""

TORQUE_RIPPLE_PAGE = """---
type: concept
title: Torque Ripple in Electric Motors
aliases:
  - torque_ripple
---
# Torque Ripple in Electric Motors

Hand-written definition that ingestion must not overwrite.
"""

CLAIMS = [
    {"claim": "Ripple amplitude falls as barrier-layer count rises.",
     "anchor": "p. 4, Eq. (3)", "confidence": "moderate", "inferred": False},
    {"claim": "Stack length was increased to recover the lost torque.",
     "anchor": "Table 2", "confidence": "high", "inferred": True},
    {"claim": "Barrier asymmetry shifts the dominant harmonic order.",
     "anchor": "Fig. 7", "confidence": "moderate", "inferred": False},
]


def _wiki(tmp_path):
    """Minimal wiki + raw paper outside it."""
    root = tmp_path / "wiki"
    params = root / "motorcad" / "parameter_database" / "parameters"
    params.mkdir(parents=True)
    (params / "ShaftTorque.md").write_text(PARAMETER_SHEET, encoding="utf-8")
    concepts = root / "concepts"
    concepts.mkdir()
    (concepts / "torque-ripple.md").write_text(TORQUE_RIPPLE_PAGE, encoding="utf-8")
    raw = tmp_path / "raw" / "paper.txt"
    raw.parent.mkdir()
    raw.write_text("immutable raw paper bytes", encoding="utf-8")
    return root, raw


def _ingest(root, raw, **overrides):
    kwargs = dict(
        raw_path=raw,
        title="Torque Ripple Reduction in SynRM",
        citation="A. Author, IEEE Trans. Ind. Appl., 2024.",
        machine_context="45 kW SynRM, 4 poles, 48 slots",
        doi="",
        assumptions=["2-D FEA, sinusoidal current"],
        methods=["Time-stepped FEA sweep over barrier geometry"],
        reported_metrics=[{"name": "torque_ripple", "value": "4.2", "units": "%"}],
        claims=CLAIMS,
        concepts=[],
        motorcad_parameters=[],
        limitations=["Single operating point"],
        conflicts=[],
        wiki_root=root,
    )
    kwargs.update(overrides)
    return ingest_paper(**kwargs)


def test_ingest_twice_updates_same_page_and_never_touches_raw(tmp_path):
    root, raw = _wiki(tmp_path)
    before = (raw.read_bytes(), raw.stat().st_mtime_ns)

    first = _ingest(root, raw)
    second = _ingest(root, raw)

    assert (raw.read_bytes(), raw.stat().st_mtime_ns) == before
    assert first["paper_page"] == second["paper_page"]
    assert first["updated_existing"] is False
    assert second["updated_existing"] is True

    page = (root / second["paper_page"]).read_text(encoding="utf-8")
    for claim in CLAIMS:  # re-ingest must not duplicate claims
        assert page.count(claim["claim"]) == 1


def test_paper_page_frontmatter_fingerprint_and_sections(tmp_path):
    root, raw = _wiki(tmp_path)
    result = _ingest(root, raw)
    page = (root / result["paper_page"]).read_text(encoding="utf-8")

    digest = hashlib.sha256(raw.read_bytes()).hexdigest()
    assert f'source_fingerprint: "sha256:{digest}"' in page
    assert result["paper_id"] == f"sha256:{digest[:16]}"
    for key in ("paper_id", "doi", "title", "citation", "raw_path",
                "source_fingerprint", "machine_context", "updated_at"):
        assert f"{key}:" in page.split("---", 2)[1]
    for section in ("## Citation & Source", "## Machine Context", "## Assumptions",
                    "## Methods", "## Reported Metrics", "## Technical Claims",
                    "## Motor-CAD Parameter Mappings", "## Limitations & Conflicts"):
        assert section in page


def test_doi_gives_stable_identity(tmp_path):
    root, raw = _wiki(tmp_path)
    result = _ingest(root, raw, doi="https://doi.org/10.1109/TIA.2024.1234")
    assert result["paper_id"] == "doi:10.1109/tia.2024.1234"
    assert result["paper_page"].startswith("research/papers/")
    again = _ingest(root, raw, doi=" doi:10.1109/tia.2024.1234 ")
    assert again["paper_page"] == result["paper_page"]
    assert again["updated_existing"] is True


def test_every_claim_keeps_its_anchor(tmp_path):
    root, raw = _wiki(tmp_path)
    page = (root / _ingest(root, raw)["paper_page"]).read_text(encoding="utf-8")
    for claim in CLAIMS:
        assert f"Anchor: {claim['anchor']}" in page
    assert "Inferred: yes" in page and "Inferred: no" in page


def test_existing_concept_is_reused_via_synonym_and_updated_in_place(tmp_path):
    root, raw = _wiki(tmp_path)
    concepts = [{
        "name": "Torque Pulsations",
        "summary": "Barrier geometry lowers pulsation amplitude.",
        "synonyms": ["torque ripple"],
        "claims": ["Ripple 6.1% -> 4.2% at the same average torque."],
    }]

    first = _ingest(root, raw, concepts=concepts)
    second = _ingest(root, raw, concepts=concepts)

    assert first["concepts_reused"] == ["concepts/torque-ripple.md"]
    assert first["concepts_created"] == []
    assert second["concepts_reused"] == ["concepts/torque-ripple.md"]
    assert sorted(p.name for p in (root / "concepts").glob("*.md")) == ["torque-ripple.md"]

    text = (root / "concepts" / "torque-ripple.md").read_text(encoding="utf-8")
    assert "Hand-written definition that ingestion must not overwrite." in text
    assert text.count("<!-- paper-link:") == 2  # one start + one end marker
    assert text.count("Ripple 6.1% -> 4.2%") == 1


def test_distinct_concept_creates_a_new_page(tmp_path):
    root, raw = _wiki(tmp_path)
    concepts = [{
        "name": "Flux Weakening Knee Point",
        "summary": "Defined from the Ld/Lq saliency at rated voltage.",
        "inferred_relationships": ["Lower Ld raises the knee speed."],
    }]
    result = _ingest(root, raw, concepts=concepts)

    assert result["concepts_created"] == ["concepts/flux-weakening-knee-point.md"]
    text = (root / result["concepts_created"][0]).read_text(encoding="utf-8")
    assert "# Flux Weakening Knee Point" in text
    assert "[Inferred] Lower Ld raises the knee speed." in text


def test_verified_and_unresolved_parameter_mappings(tmp_path):
    root, raw = _wiki(tmp_path)
    result = _ingest(root, raw, motorcad_parameters=[
        {"name": "ShaftTorque", "role": "reported output torque"},
        "NotARealParameter",
    ])

    assert result["verified_parameters"] == [{
        "parameter_name": "ShaftTorque",
        "role": "reported output torque",
        "units": "Nm",
        "input_output": "o/p",
        "page": "motorcad/parameter_database/parameters/ShaftTorque.md",
    }]
    assert len(result["unresolved_parameters"]) == 1
    assert result["unresolved_parameters"][0]["parameter"] == "NotARealParameter"
    assert result["unresolved_parameters"][0]["status"] == "unresolved"

    page = (root / result["paper_page"]).read_text(encoding="utf-8")
    assert "| `ShaftTorque` | reported output torque | Nm | o/p |" in page
    assert "`NotARealParameter` — **unresolved**" in page


def test_conflicts_and_inferred_relationships_are_labelled(tmp_path):
    root, raw = _wiki(tmp_path)
    concept = {
        "name": "Torque Ripple",
        "summary": "Reduction claim contested by a later study.",
        "conflicts": ["This paper reports 4.2%; Ban 2018 reports 9.8%."],
        "inferred_relationships": ["Ripple and saliency may trade off."],
    }
    result = _ingest(
        root, raw, concepts=[concept],
        conflicts=["Measured ripple disagrees with the FEA result."],
    )

    page = (root / result["paper_page"]).read_text(encoding="utf-8")
    assert "**Conflict:** Measured ripple disagrees with the FEA result." in page

    concept_text = (root / result["concepts_reused"][0]).read_text(encoding="utf-8")
    assert "**Conflict:** This paper reports 4.2%; Ban 2018 reports 9.8%." in concept_text
    assert "[Inferred] Ripple and saliency may trade off." in concept_text


def test_log_index_is_a_single_managed_block(tmp_path):
    root, raw = _wiki(tmp_path)
    first = _ingest(root, raw)
    _ingest(root, raw)
    log = (root / "log.md").read_text(encoding="utf-8")

    assert log.count("<!-- auto-ingest-index:start -->") == 1
    assert log.count("<!-- auto-ingest-index:end -->") == 1
    assert log.count(first["paper_page"].removesuffix(".md")) == 1


def test_tool_parses_json_and_reports_structure(tmp_path, monkeypatch):
    from src.tools.wiki import ingest_tool as module

    root, raw = _wiki(tmp_path)
    monkeypatch.setattr(module, "WIKI_ROOT", root)

    payload = module.ingest_paper_to_wiki.invoke({
        "raw_path": str(raw),
        "title": "Tool Path Paper",
        "citation": "B. Author, 2025.",
        "claims_json": json.dumps(CLAIMS),
        "motorcad_parameters_json": json.dumps([{"name": "ShaftTorque"}]),
        "concepts_json": "[]",
    })
    data = json.loads(payload)
    assert data["status"] == "success"
    assert data["updated_existing"] is False
    assert data["verified_parameters"][0]["parameter_name"] == "ShaftTorque"
    assert data["concepts_created"] == [] and data["concepts_reused"] == []
    assert (root / data["paper_page"]).is_file()

    bad = json.loads(module.ingest_paper_to_wiki.invoke({
        "raw_path": str(raw), "title": "T", "citation": "C.",
        "claims_json": "{not json}",
    }))
    assert bad["status"] == "error"
