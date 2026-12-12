"""MotorCLI — chat-style interactive session orchestrator (Glitch-Free Dynamic Redraw)."""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING

from apps.cli.commands import COMMANDS, dispatch
from apps.cli.display import render_error, render_user_message
from apps.cli.session import Session, SessionStore
from apps.cli.streaming import stream_response
from apps.cli.theme import get_console, render_banner

if TYPE_CHECKING:
    from langchain_core.language_models import BaseChatModel

SESSION_DIR = Path.home() / ".motor-deepagent" / "sessions"


def _sweep_old_scratch(max_age_days: int = 7) -> None:
    """Delete generated sim scripts older than a week (best-effort).

    Covers the legacy workspace/scratch/ dir AND each active-project
    scratch dir (workspace/projects/<slug>/scratch/), which is where
    execution.py actually writes new scripts.
    """
    import time

    roots = [Path(__file__).resolve().parents[2] / "workspace" / "scratch"]
    projects_root = Path(__file__).resolve().parents[2] / "workspace" / "projects"
    if projects_root.is_dir():
        roots.extend(p for p in projects_root.iterdir() if p.is_dir() for p in [p / "scratch"] if p.is_dir())
    cutoff = time.time() - max_age_days * 86400
    for scratch in roots:
        if not scratch.is_dir():
            continue
        for f in scratch.glob("*.py"):
            try:
                if f.stat().st_mtime < cutoff:
                    f.unlink()
            except OSError:
                pass


class MotorCLI:
    """Chat-style CLI orchestrator."""

    def __init__(self) -> None:
        self.console = get_console()
        self.session_store = SessionStore(SESSION_DIR)
        self.current_session: Session = self.session_store.new()
        self.model_name: str = "default"
        self._agent = None
        self.tools: list = []
        self.expanded_view: bool = False
        self._prompt_session = None

    def _ensure_agent(self):  # noqa: ANN202
        """Lazy-build the agent on first use for instantaneous CLI startup with error recovery."""
        if self._agent is None:
            try:
                from apps.cli.main import _build_agent
                from src.config import settings

                # /model stores a NAME string; convert to an LLM client here so
                # build_agent always receives BaseChatModel | None. Validate
                # against the cached catalogue when warm (no network I/O here
                # so the first query never blocks on model discovery); an
                # empty cache means "not yet listed" — pass through and let
                # the server decide.
                name = (self.model_name or "").strip()
                if not name or name == "default":
                    model = None
                else:
                    cached = settings.peek_cached_models()
                    resolved, suggestions = (
                        settings.resolve_model_name(name, cached)
                        if cached
                        else (name, [])
                    )
                    if resolved is None:
                        render_error(
                            self.console,
                            ValueError(f"Unknown model '{name}'"),
                        )
                        hint = f" Suggestions: {', '.join(suggestions[:5])}." if suggestions else ""
                        self.console.print(
                            f"  [yellow]Falling back to default. Run /model list to choose.{hint}[/yellow]"
                        )
                        self.model_name = "default"
                        model = None
                    else:
                        if resolved != name:
                            self.model_name = resolved
                        try:
                            model = settings.get_llm(resolved)
                        except Exception as e:
                            render_error(self.console, e)
                            self.console.print(
                                f"  [yellow]Unknown model '{resolved}' — falling back to default.[/yellow]"
                            )
                            self.model_name = "default"
                            model = None
                self._agent, self.tools = _build_agent(model)
            except Exception as e:
                render_error(self.console, e)
                raise RuntimeError(f"Failed to initialize Agent runtime: {e}") from e
        return self._agent

    def _get_prompt_session(self):
        """Lazy-create PromptSession with auto-completer and clean dynamic status toolbar."""
        if self._prompt_session is None:
            from prompt_toolkit import PromptSession
            from prompt_toolkit.completion import Completer, Completion
            from prompt_toolkit.history import FileHistory
            from prompt_toolkit.key_binding import KeyBindings
            from prompt_toolkit.styles import Style

            class SlashCompleter(Completer):
                def __init__(self, commands: dict[str, dict]) -> None:
                    self.commands = commands

                def get_completions(self, document, complete_event):
                    text = document.text_before_cursor
                    if not text.startswith("/"):
                        return
                    stripped = text[1:]
                    # Second token after "/model " — complete model ids from
                    # the cached catalogue (network-free; warm after /model).
                    if " " in stripped:
                        cmd, _, partial = stripped.partition(" ")
                        if cmd.strip().lower() != "model":
                            return
                        candidates = ["list", "refresh"]
                        try:
                            from src.config.settings import peek_cached_models

                            candidates += peek_cached_models()
                        except Exception:
                            pass
                        low = partial.lower()
                        for cand in candidates:
                            if cand.lower().startswith(low) and cand != partial:
                                yield Completion(
                                    cand,
                                    start_position=-len(partial),
                                    display_meta="zen model" if cand not in ("list", "refresh") else "command",
                                )
                        return
                    word = text.lstrip("/")
                    for name in sorted(self.commands):
                        if name.startswith(word):
                            yield Completion(
                                f"/{name}",
                                start_position=-len(text),
                                display_meta=self.commands[name]["help"],
                            )

            kb = KeyBindings()

            @kb.add("c-o")
            def _toggle_expanded_kb(event):
                """Toggle detailed tool call view seamlessly without stdout line collisions."""
                self.expanded_view = not self.expanded_view
                event.app.invalidate()

            def _get_toolbar():
                from apps.cli.display import format_todos_panel
                exp = "ON" if self.expanded_view else "OFF"
                msg_cnt = self.current_session.message_count
                term_w = self.console.width

                todos = self.current_session.get_todos()
                todo_str = format_todos_panel(todos, width=term_w - 4) if todos else ""

                if term_w < 75:
                    status_text = f" Model: {self.model_name} | Session: {self.current_session.id} | Logs: {exp} "
                else:
                    status_text = f" Model: {self.model_name} | Session: {self.current_session.id} ({msg_cnt} msgs) | Logs (Ctrl+O): {exp} | Type /help "

                if todo_str:
                    return [
                        ("class:todo_panel", f"{todo_str}\n"),
                        ("class:toolbar", status_text),
                    ]
                return [("class:toolbar", status_text)]

            prompt_style = Style.from_dict({
                "prompt": "ansibrightcyan bold",
                "toolbar": "bg:#1E293B #94A3B8 bold",
                "todo_panel": "#38BDF8 bold",
            })

            self._prompt_session = PromptSession(
                history=FileHistory(str(SESSION_DIR / ".input_history")),
                completer=SlashCompleter(COMMANDS),
                key_bindings=kb,
                bottom_toolbar=_get_toolbar,
                style=prompt_style,
                refresh_interval=0.5,
            )
        return self._prompt_session

    def _read_multiline(self) -> str | None:
        """Read input with multi-line support cleanly."""
        prompt_sess = self._get_prompt_session()
        try:
            first = prompt_sess.prompt([("class:prompt", f"motor [{self.current_session.id}] > ")])
        except KeyboardInterrupt:
            self.console.print("  [dim]Input cancelled. Ready for next query.[/dim]")
            return ""
        except EOFError:
            return None

        first = first.rstrip("\n")

        # Multi-line: line ends with backslash
        if first.endswith("\\"):
            lines = [first[:-1]]  # strip backslash
            while True:
                try:
                    line = prompt_sess.prompt([("class:prompt", "... ")])
                except KeyboardInterrupt:
                    self.console.print("  [dim]Multi-line input cancelled.[/dim]")
                    return ""
                except EOFError:
                    return None
                line = line.rstrip("\n")
                if not line:
                    break
                lines.append(line)
            return "\n".join(lines)

        return first

    def single_shot(self, query: str) -> None:
        """Process a single query and print the result."""
        try:
            agent = self._ensure_agent()
            self.current_session.add("user", query)
            stream_response(self.console, agent, query, self.current_session, expanded=self.expanded_view, cli=self)
        except KeyboardInterrupt:
            self.console.print("\n  [dim][INTERRUPTED] Session memory preserved.[/dim]\n")
        except Exception as e:
            render_error(self.console, e)
            self.current_session.add("assistant", f"[Execution error encountered: {e}]")

    def run(self) -> None:
        """Interactive REPL loop."""
        from src.tools.search import get_hitl_enabled

        _sweep_old_scratch()

        try:
            from apps.cli.project_wizard import ensure_project_on_launch

            ensure_project_on_launch(self.console)
        except Exception:
            pass

        # Render clean welcome banner immediately (tool_count shown after agent build)
        render_banner(
            self.console,
            session_id=self.current_session.id,
            model_name=self.model_name,
            hitl_enabled=get_hitl_enabled(),
            tool_count=len(self.tools) if self.tools else None,
            expanded_view=self.expanded_view,
        )

        # Non-blocking preflight: surface missing keys/specs/models before turn 1.
        try:
            from src.config.preflight import render_preflight, run_preflight

            render_preflight(self.console, run_preflight())
        except Exception:
            pass

        while True:
            query = self._read_multiline()
            if query is None:
                self.console.print("\n  [bold bright_cyan]Goodbye![/bold bright_cyan]\n")
                break

            query = query.strip()
            if not query:
                continue

            # Slash commands
            if query.startswith("/"):
                if dispatch(self, query) is False:
                    break
                continue

            # Ensure agent build before executing query
            try:
                agent = self._ensure_agent()
            except Exception:
                self.console.print("  [dim]Agent initialization failed. Please fix configuration and retry.[/dim]\n")
                continue

            # Regular query stream
            try:
                render_user_message(self.console, query)
                self.current_session.add("user", query)
                stream_response(self.console, agent, query, self.current_session, expanded=self.expanded_view, cli=self)
                self.console.print()
            except KeyboardInterrupt:
                self.console.print("\n  [dim][INTERRUPTED] Session memory preserved. Ready for follow-up query.[/dim]\n")
            except Exception as e:
                render_error(self.console, e)
                self.current_session.add("assistant", f"[Execution error encountered: {e}]")

    def rebuild_agent(self, model: BaseChatModel | None = None) -> None:  # noqa: ARG002
        """Force agent rebuild. Call after model switch."""
        self._agent = None
        self._ensure_agent()
