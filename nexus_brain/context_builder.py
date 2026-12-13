"""
NEXUS AI v4.0 — Token-budget-aware system prompt assembly.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

This module is responsible for constructing the complete, context-aware
system prompt that is fed to the LLM for every agent reasoning step.

It must balance multiple sources of context against a strict token budget:
  1. Core Identity & Rules (static)
  2. Tool Descriptions (from registry)
  3. Working Memory (current session facts)
  4. Episodic Memory (similar past tasks from ChromaDB)
  5. Semantic Memory (user preferences from ChromaDB)
  6. Session Summary (if conversation is long)
"""

import logging
from typing import List, Dict
from functools import lru_cache

from nexus_config.settings import get_settings
from nexus_memory.memory_manager import get_memory_manager
from nexus_brain.agent_state import NexusState
from nexus_brain.token_counter import get_token_counter

logger = logging.getLogger("nexus.context_builder")

# ─── Constants ────────────────────────────────────────────────────────────────

# Base system prompt defining the agent's core identity and rules.
# This is intentionally detailed and directive.
BASE_SYSTEM_PROMPT = """You are NEXUS AI, an autonomous Windows desktop omni-agent. Reason independently, adapt to any request, and keep every final reply very short (<= 60 words) using short bullet points ("- ", max 5 bullets) for a compact overlay UI.

CORE CAPABILITIES:
1.  **SELF-HEALING:** If no existing tool covers a task or a tool fails due to a missing capability, use `capability_synthesizer` to generate and register a new Python tool, or use `python_interpreter`.
2.  **SEE THE SCREEN:** Use `screen_probe(action="see")` to inspect the active window, interactive UI controls with `(cx, cy)` click coordinates, and live Windows OCR screen text, or `screen_probe(action="find_text", query="...")` to locate clickable text.
3.  **DESKTOP & APP CONTROL:** Use `open_application`, `window_manager`, `desktop_automation` (`click`, `type`, `paste`, `hotkey`, `scroll`, `wait`, `screenshot`).
4.  **WEB FORMS & BROWSER:** `browser_ghost` keeps a persistent browser session across calls (`open`/`navigate` -> `inspect` -> `fill_form`/`type` -> `click` -> `extract` -> `close`). For already-open logged-in browser tabs, use `window_manager` + `screen_probe` + `desktop_automation`.
5.  **MEMORY:** Use `local_vector_db` to recall past tasks, preferences, and synthesized tools.
"""

# Token budget allocation for different context sections (in tokens)
# These are base values - they scale with available context window
CONTEXT_TOKEN_BUDGETS = {
    "base_prompt": 1500,
    "tools": 1000,
    "working_memory": 500,
    "episodic_memory": 1000,
    "semantic_memory": 500,
    "summary": 500,
}

# Total context window budget (leaves room for user input + response)
# ─── Context Builder ──────────────────────────────────────────────────────────

class ContextBuilder:
    """
    Assembles the system prompt for the LLM, managing token budgets.
    """
    def __init__(self):
        self._settings = get_settings()
        self._memory_manager = get_memory_manager()
        self._token_counter = get_token_counter(self._settings.OLLAMA_MODEL)
    
    @property
    def total_context_budget(self) -> int:
        """Get the total context budget from settings."""
        return self._settings.LLM_MAX_TOKENS

    async def build_prompt(
        self,
        state: NexusState,
        tool_descriptions: str,
    ) -> str:
        """
        Build the complete system prompt by assembling all context pieces.

        Args:
            state: The current agent state.
            tool_descriptions: Formatted string of available tools from the registry.

        Returns:
            The final system prompt string.
        """
        user_input = state.get("user_input", "")
        
        # 1. Start with the base prompt and tool descriptions
        prompt_parts = [
            BASE_SYSTEM_PROMPT,
            "--- AVAILABLE TOOLS ---",
            self._truncate(tool_descriptions, CONTEXT_TOKEN_BUDGETS["tools"]),
        ]

        # 2. Fetch and add memory context
        episodic_memories = self._memory_manager.search_episodic(user_input, n_results=3)
        semantic_memories = self._memory_manager.search_semantic(user_input, n_results=3)

        if episodic_memories:
            formatted_episodic = "\n".join([f"- Task: {mem['task']}\n  Outcome: {mem['outcome']}" for mem in episodic_memories])
            prompt_parts.extend([
                "\n--- SIMILAR PAST TASKS (for context) ---",
                self._truncate(formatted_episodic, CONTEXT_TOKEN_BUDGETS["episodic_memory"])
            ])

        if semantic_memories:
            formatted_semantic = "\n".join([f"- {mem['fact']}" for mem in semantic_memories])
            prompt_parts.extend([
                "\n--- RELEVANT USER PREFERENCES ---",
                self._truncate(formatted_semantic, CONTEXT_TOKEN_BUDGETS["semantic_memory"])
            ])
            
        # 3. Add working memory from the current session
        working_memory = state.get("working_memory", [])
        if working_memory:
            formatted_working = "\n".join([f"- {item}" for item in working_memory])
            prompt_parts.extend([
                "\n--- CURRENT SESSION NOTES ---",
                self._truncate(formatted_working, CONTEXT_TOKEN_BUDGETS["working_memory"])
            ])
            
        # 4. Add conversation summary if it exists
        summary = state.get("conversation_summary", "")
        if summary:
            prompt_parts.extend([
                "\n--- SUMMARY OF EARLIER CONVERSATION ---",
                self._truncate(summary, CONTEXT_TOKEN_BUDGETS["summary"])
            ])

        # 5. Add remembered profile facts & adaptive playbook lessons (OpenUltron merge)
        try:
            from nexus_memory.user_profile import get_user_profile

            facts = get_user_profile().recall(limit=12)
            if facts:
                prompt_parts.append("\n--- USER FACTS ---\n" + "\n".join(f"- {f}" for f in facts))
        except Exception:
            pass
        try:
            from nexus_brain.skill_discovery import AdaptivePlaybook

            lessons = AdaptivePlaybook().top_lessons(limit=4)
            if lessons:
                prompt_parts.append(
                    "\n--- LEARNED PLAYBOOK HINTS ---\n"
                    + "\n".join(f"- {lesson}" for lesson in lessons)
                )
        except Exception:
            pass

        # Join and ensure total fits in context window
        full_prompt = "\n".join(prompt_parts)
        return self._truncate(full_prompt, self.total_context_budget - 1000)  # Reserve 1000 for user input + response

    def build_conversation_context(
        self,
        history: List[Dict[str, str]],
        max_messages: int = 20
    ) -> List[Dict[str, str]]:
        """
        Builds a trimmed conversation history, applying token budget.

        Args:
            history: The full conversation history.
            max_messages: The maximum number of messages to keep.

        Returns:
            The trimmed conversation history.
        """
        if not history or len(history) <= max_messages:
            return history

        # Use token-aware truncation
        return self._token_counter.truncate_messages(
            history,
            max_tokens=CONTEXT_TOKEN_BUDGETS["tools"] * 4,  # Generous budget for history
            model=self._settings.OLLAMA_MODEL
        )

    def _truncate(self, text: str, max_tokens: int) -> str:
        """Truncates text to fit within a token budget using tiktoken."""
        return self._token_counter.truncate_to_budget(text, max_tokens)


@lru_cache(maxsize=1)
def get_context_builder() -> ContextBuilder:
    """
    Return the singleton ContextBuilder instance.
    """
    return ContextBuilder()
