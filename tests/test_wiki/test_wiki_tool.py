"""Tests for the wiki agent tool."""

import json
from src.tools.wiki import wiki_tool


def test_wiki_tool_list():
    res = wiki_tool.invoke({"action": "list"})
    data = json.loads(res)
    assert data["status"] == "success"
    assert "wiki_pages" in data
    assert isinstance(data["wiki_pages"], list)


def test_wiki_tool_read_write_search():
    # Write a test page
    write_res = wiki_tool.invoke({
        "action": "write",
        "page_path": "test_temp_page.md",
        "content": "# Test Wiki Page\nThis is a test wiki document for DeepAgent tests."
    })
    w_data = json.loads(write_res)
    assert w_data["status"] == "success"

    # Search for it
    search_res = wiki_tool.invoke({"action": "search", "query": "test wiki document"})
    s_data = json.loads(search_res)
    assert s_data["status"] == "success"
    assert len(s_data["matches"]) > 0

    # Read it
    read_res = wiki_tool.invoke({"action": "read", "page_path": "test_temp_page.md"})
    r_data = json.loads(read_res)
    assert r_data["status"] == "success"
    assert "Test Wiki Page" in r_data["content"]


def test_search_defaults_capped():
    # Broad query: matches capped at the small default, flagged truncated.
    res = wiki_tool.invoke({"action": "search", "query": "Efficiency"})
    data = json.loads(res)
    assert data["status"] == "success"
    assert len(data["matches"]) <= 15
    assert data["truncated"] is True


def test_search_surfaces_related_sheets():
    # Multi-word query naming a parameter surfaces its exact spec sheet.
    res = wiki_tool.invoke({"action": "search", "query": "ShaftTorque result SynRM"})
    data = json.loads(res)
    assert data["status"] == "success"
    assert "motorcad/parameter_database/parameters/ShaftTorque.md" in data.get("related_sheets", [])
    assert len(data["matches"]) <= 15


def test_search_demotes_generic_glue():
    # data_types/*.md matches everything; it must not dominate top slots.
    res = wiki_tool.invoke({"action": "search", "query": "ShaftTorque result SynRM"})
    data = json.loads(res)
    top5 = [m["page"] for m in data["matches"][:5]]
    assert not any("data_types/" in p for p in top5)


def test_search_repeats_cached():
    from src.tools.wiki import wiki_tool as wt_mod
    from src.tools.wiki.wiki_tool import clear_wiki_search_cache

    clear_wiki_search_cache()
    args = {"action": "search", "query": "StatorCopperLoss"}
    first = wt_mod.invoke(args)
    second = wt_mod.invoke(args)
    assert first == second
