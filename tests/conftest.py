"""
NEXUS AI v4.0 — Shared pytest fixtures for all tests.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides mock settings, mock LLM, sandbox, registry, and vector_store fixtures.
"""

import pytest
import asyncio
import tempfile
import shutil
import warnings
from pathlib import Path
from typing import Generator
from unittest.mock import MagicMock

warnings.filterwarnings(
    "ignore",
    message=r"pkg_resources is deprecated as an API.*",
    category=UserWarning,
)


# ─── Settings Fixture ──────────────────────────────────────────────────────


@pytest.fixture(scope="session")
def test_root() -> Generator[Path, None, None]:
    """Create a temporary test root directory."""
    tmp = Path(tempfile.mkdtemp(prefix="nexus_test_"))
    yield tmp
    shutil.rmtree(tmp, ignore_errors=True)


@pytest.fixture(scope="function")
def mock_settings(monkeypatch):
    """Mock settings for testing."""

    test_env = {
        "GROQ_API_KEY": "test_groq_key",
        "OPENAI_API_KEY": "test_openai_key",
        "OLLAMA_BASE_URL": "http://localhost:11434",
        "OLLAMA_MODEL": "llama3.2:3b-instruct-q4_K_M",
        "ENABLE_WAKE_WORD": "false",
        "ENABLE_TTS": "false",
        "UI_THEME": "void_black",
        "LOG_LEVEL": "DEBUG",
        "SANDBOX_TIMEOUT_SECONDS": "5",
        "AUDIT_LOG_MAX_BYTES": "1048576",
    }

    for key, value in test_env.items():
        monkeypatch.setenv(key, value)

    # Build Settings directly from the patched environment. get_settings()
    # would re-load the .env file with override=True and clobber these test
    # values with the real API keys.
    from nexus_config.settings import get_cached_settings, Settings

    get_cached_settings.cache_clear()

    return Settings(_env_file=None)


# ─── Mock LLM Fixture ─────────────────────────────────────────────────────


@pytest.fixture(scope="function")
def mock_llm():
    """Mock LLM responses for testing."""
    mock = MagicMock()

    async def mock_agenerate(*args, **kwargs):
        from langchain_core.messages import AIMessage

        return {
            "generations": [
                [
                    {
                        "text": "Mock response",
                        "message": AIMessage(content="Mock response"),
                    }
                ]
            ]
        }

    mock.agenerate = mock_agenerate
    return mock


# ─── Event Loop Fixture ───────────────────────────────────────────────────


@pytest.fixture(scope="function")
def event_loop():
    """Create an event loop for async tests."""
    loop = asyncio.new_event_loop()
    asyncio.set_event_loop(loop)
    yield loop
    loop.close()


# ─── Vector Store Fixture ─────────────────────────────────────────────────


@pytest.fixture(scope="function")
def vector_store(mock_settings):
    """Create a test vector store."""
    from nexus_memory.vector_store import get_vector_store, reset_vector_store

    reset_vector_store()
    store = get_vector_store()
    yield store
    reset_vector_store()


# ─── Tool Registry Fixture ────────────────────────────────────────────────


@pytest.fixture(scope="function")
def tool_registry(mock_settings):
    """Create a test tool registry."""
    from nexus_tools.registry import get_tool_registry

    get_tool_registry.cache_clear()
    registry = get_tool_registry()
    yield registry
    get_tool_registry.cache_clear()


# ─── Sandbox Fixture ──────────────────────────────────────────────────────


@pytest.fixture(scope="function")
def sandbox(mock_settings):
    """Expose the module-level sandbox API (no longer a singleton class)."""
    from nexus_tools import secure_sandbox

    yield secure_sandbox


# ─── Rate Limiter Fixture ─────────────────────────────────────────────────


@pytest.fixture(scope="function")
def rate_limiter():
    """Create a test rate limiter with fast refill for testing."""
    from nexus_tools.rate_limiter import RateLimiter

    return RateLimiter(rate=100, per=1)  # 100 tokens per second for fast tests


# ─── Working Memory Fixture ───────────────────────────────────────────────


@pytest.fixture(scope="function")
def working_memory():
    """Create a test working memory."""
    return []


@pytest.fixture(autouse=True, scope="function")
def _isolate_production_dbs(tmp_path, monkeypatch):
    """Prevent tests from writing into live ~/.nexus_ai/db SQLite files."""
    from nexus_brain import approval_store
    from nexus_memory import knowledge_graph, user_profile
    from nexus_tools import security_guard

    db_root = tmp_path / "nexus_test_db"
    db_root.mkdir(parents=True, exist_ok=True)

    monkeypatch.setattr(approval_store, "APP_ROOT", db_root)
    monkeypatch.setattr(knowledge_graph, "APP_ROOT", db_root)
    monkeypatch.setattr(user_profile, "APP_ROOT", db_root)
    monkeypatch.setattr(security_guard, "_ACTION_DB_PATH", db_root / "actions.db")
    monkeypatch.setattr(
        security_guard,
        "_DEFAULT_ACTION_DB",
        security_guard.ActionAuditDB(db_path=db_root / "actions.db"),
    )
    approval_store.get_approval_store.cache_clear()
    knowledge_graph.get_knowledge_graph.cache_clear()
    user_profile.get_user_profile.cache_clear()
    try:
        yield
    finally:
        for fn in (
            approval_store.get_approval_store,
            knowledge_graph.get_knowledge_graph,
            user_profile.get_user_profile,
        ):
            try:
                if hasattr(fn, "cache_info") and fn.cache_info().currsize > 0 and hasattr(fn(), "close"):
                    fn().close()
            except Exception:
                pass
            if hasattr(fn, "cache_clear"):
                fn.cache_clear()
