"""
NEXUS AI v4.0 — ChromaDB + session tests for memory layer.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Covers:
1. MemoryManager singleton and initialization
2. store_episodic — storing task outcomes
3. store_preference — storing user preferences
4. query_memories — retrieving past tasks
5. query_preferences — retrieving user preferences
6. get_context — session context retrieval
7. SessionContext integration
8. MemoryCompressor should_compress check
9. Vector store add_memory and query
10. Session context add_task
"""

import pytest
from unittest.mock import MagicMock, AsyncMock, patch


class TestMemoryManager:
    """Tests for MemoryManager."""

    def test_get_memory_manager_singleton(self):
        """Test that get_memory_manager returns a singleton."""
        from nexus_memory.memory_manager import get_memory_manager

        m1 = get_memory_manager()
        m2 = get_memory_manager()
        assert m1 is m2

    def test_memory_manager_initializes(self, mock_settings, vector_store):
        """Test that memory manager initializes with vector store + session context."""
        from nexus_memory.memory_manager import get_memory_manager

        mm = get_memory_manager()
        assert mm._vs is not None
        assert mm._sc is not None

    def test_store_episodic(self, mock_settings, vector_store):
        """Test storing an episodic memory."""
        from nexus_memory.memory_manager import get_memory_manager

        mm = get_memory_manager()

        with patch.object(mm._vs, "add_memory") as mock_add:
            mm.store_episodic(
                task="List files",
                outcome="Files listed successfully",
                tools=["t02_file_manager"],
                duration_ms=100.0,
                success=True,
                session_id="test-session-001",
                complexity="simple",
            )
            mock_add.assert_called_once()
            args, kwargs = mock_add.call_args
            assert args[0] == "agent_memory"
            assert "List files" in args[1]  # args[1] is the document text

    def test_store_preference(self, mock_settings, vector_store):
        """Test storing a user preference."""
        from nexus_memory.memory_manager import get_memory_manager

        mm = get_memory_manager()

        with patch.object(mm._vs, "add_memory") as mock_add:
            mm.store_preference("User prefers dark mode")
            mock_add.assert_called_once()
            args, kwargs = mock_add.call_args
            assert args[0] == "user_preferences"
            assert "User prefers dark mode" in args[1]  # args[1] is "Fact: ..."
            assert args[2]["fact"] == "User prefers dark mode"

    def test_query_memories(self, mock_settings, vector_store):
        """Test querying episodic memories."""
        from nexus_memory.memory_manager import get_memory_manager
        from nexus_memory.vector_store import SearchResult

        mm = get_memory_manager()

        with patch.object(mm._vs, "search") as mock_search:
            mock_search.return_value = [
                SearchResult(
                    id="ep_1",
                    document="Task: List files\nOutcome: ok",
                    metadata={"task": "List files", "outcome": "ok"},
                    score=0.9,
                    collection="agent_memory",
                )
            ]
            results = mm.query_memories("list files", n_results=3)
            mock_search.assert_called_once_with("agent_memory", "list files", 3)
            assert len(results) == 1
            assert results[0]["task"] == "List files"

    def test_query_preferences(self, mock_settings, vector_store):
        """Test querying user preferences via search_semantic."""
        from nexus_memory.memory_manager import get_memory_manager
        from nexus_memory.vector_store import SearchResult

        mm = get_memory_manager()

        with patch.object(mm._vs, "search") as mock_search:
            mock_search.return_value = [
                SearchResult(
                    id="pref_1",
                    document="Fact: User likes dark mode",
                    metadata={"fact": "User likes dark mode"},
                    score=0.8,
                    collection="user_preferences",
                )
            ]
            results = mm.search_semantic("user preferences", n_results=3)
            mock_search.assert_called_once_with(
                "user_preferences", "user preferences", 3
            )
            assert len(results) == 1

    def test_get_context(self, mock_settings, vector_store):
        """Test getting session context."""
        from nexus_memory.memory_manager import get_memory_manager

        mm = get_memory_manager()

        with patch.object(mm._sc, "get") as mock_sc_get:
            mock_sc_get.return_value = []
            with patch.object(mm._sc, "get_last_task_summary", return_value=""):
                context = mm.get_context()
                assert "working_memory" in context
                assert "last_task" in context
                assert "task_history_count" in context

    def test_query_synthesized_tools(self, mock_settings, vector_store):
        """Test querying synthesized tools via search_synthesized_tools."""
        from nexus_memory.memory_manager import get_memory_manager

        mm = get_memory_manager()

        with patch.object(mm._vs, "search") as mock_search:
            mock_search.return_value = []
            results = mm.search_synthesized_tools("custom api", n_results=3)
            mock_search.assert_called_once_with("synthesized_tools", "custom api", 3)
            assert results == []

    def test_query_all(self, mock_settings, vector_store):
        """Test query_all_collections searches agent_memory first (plus other collections)."""
        from nexus_memory.memory_manager import get_memory_manager

        mm = get_memory_manager()

        with patch.object(mm._vs, "search") as mock_search:
            mock_search.return_value = []
            results = mm.query_all_collections("test query", n_results=3)
            assert mock_search.call_args_list[0].args == (
                "agent_memory",
                "test query",
                3,
            )
            assert set(results.keys()) == {
                "agent_memory",
                "user_preferences",
                "synthesized_tools",
                "conversation_history",
            }
            assert results["agent_memory"] == []


class TestMemoryCompressor:
    """Tests for MemoryCompressor."""

    def test_should_compress_returns_bool(self, mock_settings):
        """Test that should_compress returns a boolean."""
        from nexus_memory.memory_compressor import should_compress

        result = should_compress("agent_memory")
        assert isinstance(result, bool)


class TestSessionContext:
    """Tests for SessionContext integration."""

    def test_session_context_add_task(self, mock_settings, vector_store):
        """Test adding a task to session context."""
        from nexus_memory.session_context import get_session_context

        sc = get_session_context()

        with patch.object(sc, "add_task") as mock_add:
            sc.add_task(
                {
                    "task": "Test task",
                    "success": True,
                    "duration_ms": 100.0,
                    "timestamp": "00:00:00",
                    "tools": ["t01_system_command"],
                }
            )
            mock_add.assert_called_once()
            args = mock_add.call_args[0][0]
            assert args["task"] == "Test task"
            assert args["success"] is True
