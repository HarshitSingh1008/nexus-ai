"""Regression coverage for onboarding navigation and chat context integration."""

import ast
import asyncio
import logging
import threading
from pathlib import Path
from unittest.mock import AsyncMock, MagicMock, patch

import pytest

from nexus_brain.agent_state import make_initial_state
from nexus_brain.context_builder import ContextBuilder
from nexus_brain.llm_router import LLMResponse
from nexus_brain.orchestrator import AgentOrchestrator
from nexus_memory.memory_manager import MemoryManager
from nexus_memory.vector_store import SearchResult
from nexus_ui.custom_hud import NexusHUD
from nexus_ui.onboarding import OnboardingWizard


def test_wizard_buttons_visit_all_screens():
    import customtkinter as ctk

    wizard = OnboardingWizard()
    completed = MagicMock()
    wizard.set_on_complete(completed)

    callback_errors = []

    def exercise(window):
        window.withdraw()
        window.tk.createcommand("bgerror", callback_errors.append)
        try:
            # Screen 0: Welcome → Screen 1: API keys → Screen 2: Theme & Finish
            assert wizard._current_screen == 0
            assert wizard._total_screens == 3
            wizard._next_button.invoke()
            assert wizard._current_screen == 1
            entry = wizard._fields["GROQ_API_KEY"]
            entry.delete(0, "end")
            entry.insert(0, "test-key")
            wizard._next_button.invoke()
            assert wizard._current_screen == 2
            wizard._back_button.invoke()
            assert wizard._current_screen == 1
            assert wizard._fields["GROQ_API_KEY"].get() == "test-key"
            wizard._next_button.invoke()
            assert wizard._current_screen == 2
            assert wizard._progress_label.cget("text") == "Step 3 of 3"
            assert wizard._next_button.cget("text") == "Finish & Launch"
            saved.assert_not_called()
            completed.assert_not_called()
            # A physical click schedules a widget-owned animation callback;
            # invoke() alone does not exercise that lifecycle.
            wizard._next_button._clicked()
            saved.assert_called_once()
            completed.assert_called_once()
            assert wizard._closed
            assert not window.tk.call("after", "info")
            wizard._next_screen()
            wizard._back_screen()
            wizard._close_window()
            saved.assert_called_once()
            completed.assert_called_once()
        finally:
            try:
                if window.winfo_exists():
                    wizard._close_window()
            except Exception:
                pass

    with (
        patch.object(wizard, "_save_config") as saved,
        patch.object(ctk.CTk, "mainloop", exercise),
    ):
        wizard._run_ctk_wizard()

    # Process events in the next root, as happens when the HUD starts.
    import time

    next_window = ctk.CTk()
    next_window.withdraw()
    try:
        deadline = time.monotonic() + 0.6
        while time.monotonic() < deadline:
            next_window.update()
            time.sleep(0.01)
        assert callback_errors == []
    finally:
        for timer in next_window.tk.call("after", "info"):
            next_window.tk.call("after", "cancel", timer)
        next_window.destroy()


@pytest.mark.parametrize("failed", [False, True])
def test_chat_context_and_actual_input_callback(failed):
    # Keep the real memory adapter and prompt builder.
    store = MagicMock()
    store.search.side_effect = [
        [
            SearchResult(
                id="ep1",
                document="Task: greet\nOutcome: said hello",
                metadata={"task": "greet", "outcome": "said hello"},
                score=1.0,
                collection="agent_memory",
            )
        ],
        [
            SearchResult(
                id="pf1",
                document="Fact: prefers concise replies",
                metadata={"fact": "prefers concise replies"},
                score=1.0,
                collection="user_preferences",
            )
        ],
    ]
    with (
        patch("nexus_memory.memory_manager.get_vector_store", return_value=store),
        patch("nexus_memory.memory_manager.get_session_context"),
    ):
        memory = MemoryManager()
    with patch("nexus_brain.context_builder.get_memory_manager", return_value=memory):
        builder = ContextBuilder()
    orchestrator = AgentOrchestrator()
    orchestrator._context_builder = builder
    orchestrator._tool_executor = None
    orchestrator._llm_router = MagicMock()
    orchestrator._llm_router.generate = AsyncMock(
        return_value=LLMResponse(
            content="" if failed else "Hello! How can I help?",
            provider="test",
            model="test",
            success=not failed,
            error="Ollama is unavailable" if failed else None,
        )
    )
    states = []

    async def run(text):
        # The v4 refactor replaced the context/reason/format nodes with the
        # three-tier paths, so assemble the prompt through the real
        # ContextBuilder and answer through the router mock.
        state = make_initial_state(user_input=text, session_id="test-session")
        prompt = await orchestrator._context_builder.build_prompt(
            state, "t01_system_command: Run a shell command"
        )
        assert not state["errors"]
        assert "said hello" in prompt
        assert "prefers concise replies" in prompt
        response = await orchestrator._llm_router.generate(
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": text},
            ]
        )
        state["final_response"] = (
            response.content
            if response.success and response.content
            else f"Error: {response.error}"
        )
        states.append(state)
        return state

    # Compile the actual nested main callback without running boot/UI side effects.
    source = Path(__file__).resolve().parents[1] / "main.py"
    tree = ast.parse(source.read_text(encoding="utf-8"))
    callback = next(
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.FunctionDef) and node.name == "on_user_input"
    )
    hud = NexusHUD()
    # main() hands the callback a persistent loop and blocks on
    # run_coroutine_threadsafe(); mirror that with a loop on a worker thread.
    loop = asyncio.new_event_loop()
    loop_thread = threading.Thread(target=loop.run_forever, daemon=True)
    loop_thread.start()
    namespace = {
        "orchestrator": MagicMock(run=run),
        "hud": hud,
        "logger": logging.getLogger("test.chat"),
        "logging": logging,
        "asyncio": asyncio,
        "loop": loop,
    }
    exec(
        compile(ast.Module(body=[callback], type_ignores=[]), str(source), "exec"),
        namespace,
    )
    hud.set_input_callback(namespace["on_user_input"])
    try:
        hud.submit_input("hello")
        assert states, "on_user_input did not run the orchestrator to completion"
    finally:
        loop.call_soon_threadsafe(loop.stop)
        loop_thread.join(timeout=5)
        loop.close()

    # The callback no longer pushes to output_queue — the orchestrator emits
    # typed events to the event bus instead — so read the produced response.
    response = states[0]["final_response"]
    assert (
        "Ollama is unavailable" in response
        if failed
        else response == "Hello! How can I help?"
    )
    assert "conversation_history" not in response
    store.search.assert_any_call("agent_memory", "hello", 3)
    store.search.assert_any_call("user_preferences", "hello", 3)


def _search_result(metadata: dict) -> SearchResult:
    return SearchResult(
        id="rec-1",
        document="some document",
        metadata=metadata,
        score=0.5,
        collection="user_preferences",
    )


def _memory_manager() -> MemoryManager:
    with (
        patch("nexus_memory.memory_manager.get_vector_store"),
        patch("nexus_memory.memory_manager.get_session_context"),
    ):
        return MemoryManager()


@pytest.mark.parametrize(
    "results",
    [
        [],
        [_search_result({})],
        [_search_result({"fact": None})],
        [_search_result({"fact": 42})],
    ],
)
def test_empty_and_incomplete_memory_records(results):
    """Records without the required string fields are filtered out."""
    assert _memory_manager()._format_results(results, ["fact"]) == []


def test_complete_memory_record_is_kept():
    records = _memory_manager()._format_results(
        [_search_result({"fact": "prefers concise replies"})], ["fact"]
    )
    assert len(records) == 1
    assert records[0]["fact"] == "prefers concise replies"
    assert records[0]["document"] == "some document"


def test_save_preserves_other_settings(tmp_path, monkeypatch):
    from dotenv import dotenv_values
    import nexus_ui.onboarding as onboarding

    wizard = OnboardingWizard()
    wizard._config = {
        "GROQ_API_KEY": "",
        "OLLAMA_MODEL": "test-model",
        "UI_THEME": "midnight_blue",
    }
    env_file = tmp_path / ".env"
    env_file.write_text(
        "# Keep this comment\nOTHER_SETTING=keep\nGROQ_API_KEY=old\n", encoding="utf-8"
    )
    monkeypatch.setattr(onboarding, "APP_ROOT", tmp_path)
    with (
        patch.dict("os.environ"),
        patch.object(onboarding, "get_settings") as settings,
        patch.object(wizard._theme, "set_theme") as theme,
    ):
        wizard._save_config()
        settings.cache_clear.assert_called_once()
        theme.assert_called_once_with("midnight_blue")
    saved = dotenv_values(env_file)
    assert saved["OTHER_SETTING"] == "keep"
    assert saved["GROQ_API_KEY"] == ""
    assert saved["OLLAMA_MODEL"] == "test-model"
    assert "# Keep this comment" in env_file.read_text(encoding="utf-8")
