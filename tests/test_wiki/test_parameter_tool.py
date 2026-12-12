"""Tests for parameter RAG tool, read-only wiki tool, and protected wiki writes."""

from __future__ import annotations

import json
from pathlib import Path

from src.tools.batch_tools import search_motorcad_parameters_many
from src.tools.research import research_tool
from src.tools.wiki import (
    search_motorcad_parameters,
    wiki_read_tool,
    wiki_tool,
)
from src.tools.wiki.parameter_tool import BUILD_COMMAND, lookup_motorcad_parameters


def test_search_motorcad_parameters_exact_and_bracketed():
    res = json.loads(search_motorcad_parameters.invoke({"query": "ShaftTorque"}))
    assert res["status"] == "success"
    assert res["scope"] == "parameters"
    assert res["matches"][0]["parameter_name"] == "ShaftTorque"
    assert res["matches"][0]["page"] == "motorcad/parameter_database/parameters/ShaftTorque.md"

    bracketed = json.loads(search_motorcad_parameters.invoke({"query": "Axle_Dia_[F]"}))
    assert bracketed["status"] == "success"
    assert bracketed["matches"][0]["parameter_name"] == "Axle_Dia_[F]"


def test_search_motorcad_parameters_matches_wiki_compat_route():
    direct = json.loads(search_motorcad_parameters.invoke({"query": "ShaftTorque", "limit": 3}))
    compat = json.loads(
        wiki_tool.invoke({"action": "search", "scope": "parameters", "query": "ShaftTorque", "limit": 3})
    )
    assert direct == compat


def test_missing_index_fallback_exact_and_descriptive(tmp_path: Path):
    params_dir = tmp_path / "wiki" / "motorcad" / "parameter_database" / "parameters"
    params_dir.mkdir(parents=True)
    sheet = params_dir / "Axle_Dia_[F].md"
    sheet.write_text(
        "---\n"
        "parameter_name: Axle_Dia_[F]\n"
        "category: Dimensions\n"
        "units: mm\n"
        "input_output: Input\n"
        "data_type: Real\n"
        "default_value: 50\n"
        "source_file: ActiveXParameters.xlsx\n"
        "confidence: high\n"
        "---\n\n"
        "## Description\nFront axle diameter.\n",
        encoding="utf-8",
    )

    # No sqlite index exists under tmp_path/research_cache -> triggers FileNotFoundError fallback.
    exact = lookup_motorcad_parameters("Axle_Dia_[F]", limit=5, wiki_dir=tmp_path / "wiki")
    assert exact["status"] == "success"
    assert exact["index_available"] is False
    assert BUILD_COMMAND in exact["warning"]
    assert exact["matches"][0]["parameter_name"] == "Axle_Dia_[F]"
    assert exact["matches"][0]["units"] == "mm"

    miss = lookup_motorcad_parameters("front axle diameter", limit=5, wiki_dir=tmp_path / "wiki")
    assert miss["status"] == "error"
    assert miss["build_command"] == BUILD_COMMAND


def test_wiki_read_tool_blocks_writes():
    res = json.loads(
        wiki_read_tool.invoke({"action": "write", "page_path": "concepts/new.md", "content": "x"})
    )
    assert res["status"] == "error"
    assert "read-only" in res["error"].lower()

    res_upd = json.loads(
        wiki_read_tool.invoke({"action": "update", "page_path": "concepts/new.md", "content": "x"})
    )
    assert res_upd["status"] == "error"

    ok = json.loads(wiki_read_tool.invoke({"action": "list", "limit": 5}))
    assert ok["status"] == "success"


def test_wiki_tool_protects_raw_and_parameter_database():
    for bad_path in (
        "raw/paper.pdf",
        "Raw/paper.md",
        "motorcad/parameter_database/parameters/ShaftTorque.md",
        "research/../raw/sneaky.md",
        ".obsidian/workspace.json",
    ):
        res = json.loads(
            wiki_tool.invoke({"action": "write", "page_path": bad_path, "content": "overwrite"})
        )
        assert res["status"] == "error", f"Expected write block for {bad_path}, got {res}"


def test_wiki_write_invalidates_research_cache():
    research_tool._RESEARCH_CACHE["dummy"] = (9999999999.0, "{}")
    res = json.loads(
        wiki_tool.invoke({
            "action": "write",
            "page_path": "test_temp_page.md",
            "content": "# Cache Test\nUpdated content.\n",
        })
    )
    assert res["status"] == "success"
    assert "dummy" not in research_tool._RESEARCH_CACHE


def test_search_motorcad_parameters_many():
    raw = search_motorcad_parameters_many.invoke({
        "queries_json": json.dumps(["ShaftTorque", "PhaseAdvance"]),
        "limit_per_query": 2,
    })
    data = json.loads(raw)
    assert data["status"] == "ok"
    assert len(data["per_query"]) == 2
    assert data["per_query"][0]["status"] == "success"
    assert data["per_query"][0]["matches"][0]["parameter_name"] == "ShaftTorque"
    assert data["per_query"][1]["matches"][0]["parameter_name"] == "PhaseAdvance"

    too_many = json.loads(
        search_motorcad_parameters_many.invoke({
            "queries_json": json.dumps([f"q{i}" for i in range(11)]),
        })
    )
    assert too_many["status"] == "error"
