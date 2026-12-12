"""LangSmith tracing — single source of truth for end-to-end observability.

Per Docs by LangChain (langsmith/observability-quickstart, trace-with-langgraph,
trace-deep-agents, log-traces-to-project, annotate-code, quick-start-studio):

- LangChain / LangGraph / Deep Agents trace AUTOMATICALLY when:
      LANGSMITH_TRACING=true
      LANGSMITH_API_KEY=<key>   (https://smith.langchain.com -> API keys)
  Optional:
      LANGSMITH_PROJECT=<project>   (default: "default"; ours: "synrm-agent")
      LANGSMITH_ENDPOINT=<url>      (only for EU/APAC/AWS regions, self-hosted)
      LANGSMITH_WORKSPACE_ID=<id>   (only for keys scoped to multiple workspaces)

- Custom (non-LLM) functions need @traceable to appear as nested spans.
  LangChain @tool functions already trace automatically — do NOT double-wrap.

- tracing_context() overrides env per-request (project/tags/metadata) and is
  the recommended way to scope traces without restructuring code.

This module MUST be imported before any langchain/langgraph import so env vars
are settled before the SDKs read them. settings.py imports it at module top.
"""

from __future__ import annotations

import contextlib
import os
from pathlib import Path

_DEFAULT_PROJECT = "synrm-agent"


def _project_root() -> Path:
    return Path(__file__).resolve().parent.parent.parent


def ensure_tracing_env() -> dict:
    """Load .env early and normalize LANGSMITH_* / LANGCHAIN_* flags.

    - Loads <root>/.env (override=False so real env wins) BEFORE SDKs read it.
      This fixes the old import-order bug where settings.py forced
      LANGSMITH_TRACING=false before apps/cli/main.py ran load_dotenv().
    - Never force-disables tracing the user explicitly enabled.
    - Mirrors the modern LANGSMITH_TRACING flag to legacy LANGCHAIN_TRACING_V2
      (and LANGSMITH_PROJECT -> LANGCHAIN_PROJECT) for older SDKs.
    - Returns a status dict (see tracing_status()).

    Never raises.
    """
    try:
        from dotenv import load_dotenv

        load_dotenv(_project_root() / ".env", override=False)
    except Exception:
        pass

    tracing = os.getenv("LANGSMITH_TRACING", "").strip().lower()
    if tracing not in ("true", "false", "1", "0", "yes", "no", "on", "off"):
        # Unset or unrecognised -> default OFF (local-first; no data leaves
        # the machine unless the user opts in). Explicit "true" is respected.
        os.environ["LANGSMITH_TRACING"] = "false"
        tracing = "false"

    enabled = tracing in ("true", "1", "yes", "on")
    # Back-compat mirror for SDKs that still read the legacy flag.
    os.environ["LANGCHAIN_TRACING_V2"] = "true" if enabled else "false"
    if os.getenv("LANGSMITH_PROJECT") and not os.getenv("LANGCHAIN_PROJECT"):
        os.environ["LANGCHAIN_PROJECT"] = os.getenv("LANGSMITH_PROJECT", "")

    return tracing_status()


def tracing_status() -> dict:
    """Return current tracing config without side effects. Never raises."""
    try:
        enabled = os.getenv("LANGSMITH_TRACING", "").strip().lower() in ("true", "1", "yes", "on")
        api_key = os.getenv("LANGSMITH_API_KEY", "").strip()
        return {
            "enabled": enabled,
            "project": os.getenv("LANGSMITH_PROJECT", "").strip() or _DEFAULT_PROJECT,
            "endpoint": os.getenv("LANGSMITH_ENDPOINT", "").strip() or "https://api.smith.langchain.com",
            "has_api_key": bool(api_key),
            "key_prefix_ok": api_key.startswith("lsv2_") or api_key.startswith("ls__") if api_key else False,
            "workspace_scoped": bool(os.getenv("LANGSMITH_WORKSPACE_ID", "").strip()),
        }
    except Exception:
        return {"enabled": False, "project": _DEFAULT_PROJECT, "has_api_key": False}


@contextlib.contextmanager
def tracing_context(project_name: str = "", tags: list | None = None, metadata: dict | None = None):
    """Scope LangSmith project/tags/metadata for one agent invocation.

    No-op (plain yield) when langsmith isn't installed or tracing is disabled,
    so callers never need to branch. When enabled, delegates to
    langsmith.tracing_context(enabled=True, ...).
    """
    status = tracing_status()
    if not status["enabled"]:
        yield
        return
    try:
        import langsmith as ls

        project = (project_name or "").strip() or os.getenv("LANGSMITH_PROJECT", "").strip() or _DEFAULT_PROJECT
        with ls.tracing_context(
            enabled=True,
            project_name=project,
            tags=list(tags or []),
            metadata=dict(metadata or {}),
        ):
            yield
    except Exception:
        # Tracing must never break the agent run.
        yield


def invocation_tags(extra: list | None = None) -> list:
    """Standard tag set for every motor-deepagent trace."""
    tags = ["motor-deepagent", "deepagents"]
    for t in extra or []:
        if t and t not in tags:
            tags.append(t)
    return tags


def invocation_metadata(thread_id: str = "", extra: dict | None = None) -> dict:
    """Standard metadata for every trace (thread_id powers Threads/Turns view).

    Per docs (langsmith/view-traces): the Threads tab + Turns view require a
    `thread_id` metadata field — LangGraph's configurable thread_id alone is
    not enough, so we duplicate it into run metadata on every invocation.
    """
    meta: dict = {}
    try:
        from src.config.projects import get_active_slug

        slug = get_active_slug()
        if slug:
            meta["project_slug"] = slug
    except Exception:
        pass
    if thread_id:
        meta["thread_id"] = thread_id
    for k, v in (extra or {}).items():
        if k not in meta:
            meta[k] = v
    return meta


__all__ = [
    "ensure_tracing_env",
    "invocation_metadata",
    "invocation_tags",
    "tracing_context",
    "tracing_status",
]
