"""Ultra-Fast Flash Completion Verifier ("Reflector Gate") for compound multi-step turns."""

from __future__ import annotations

import json
import os
import re
from typing import Any, Callable, Dict, List, Optional

_CONNECTOR_RE = re.compile(r"\b(and|then|also|plus|after|before|until|once|finally)\b", re.I)
_MULTI_COUNT_RE = re.compile(r"\b(two|three|four|five|both|each|all\s+\d+|2|3|4|5)\b", re.I)
_SAFETY_KEYS = (
    "requires_approval",
    "delete_blocked",
    "delete_safety_blocked",
    "anticheat_blocked",
    "uipi_blocked",
    "prompt_injection",
)


def is_compound_request(user_text: str) -> bool:
    """Fast pure-Python check: False on short 1-step commands (0ms overhead), True on multi-clause/multi-target tasks."""
    txt = str(user_text or "").strip()
    if not txt:
        return False
    words = txt.split()
    connectors = len(_CONNECTOR_RE.findall(txt))
    commas = txt.count(",")
    if commas >= 2 and connectors >= 1:
        return True
    if len(words) >= 6 and _MULTI_COUNT_RE.search(txt):
        return True
    if len(words) < 12:
        return False
    return connectors >= 1 or commas >= 2 or len(words) >= 22


def has_safety_refusal(tool_history: List[Dict[str, Any]]) -> bool:
    """Return True if any tool outcome triggered a safety/approval/anti-cheat/UIPI refusal."""
    for item in tool_history or []:
        if item.get("safety_block"):
            return True
    return False


def record_tool_outcome(
    history: List[Dict[str, Any]],
    name: str,
    args: Dict[str, Any],
    status: str,
    result: Any,
) -> None:
    """Append a compact bounded tool outcome record for the Reflector Gate."""
    act = str(args.get("action") or args.get("operation") or "").strip()
    key_args = {
        k: str(v)[:80]
        for k, v in args.items()
        if k not in ("action", "operation") and v is not None
    }
    err = ""
    safety_block = False
    ev = ""
    if isinstance(result, dict):
        val_err = str(result.get("validation_error") or "")[:100]
        err = val_err or str(result.get("error") or "")[:120]
        safety_block = any(bool(result.get(k)) for k in _SAFETY_KEYS)
        if result.get("verified") is False and not err:
            err = "unverified"
        ps = result.get("post_state")
        if isinstance(ps, dict):
            extra = [f"{k}={ps[k]}" for k in ("selected_text", "selected_value", "active_count") if k in ps]
            ev = (", ".join(extra) + " | " if extra else "") + str(result.get("result") or ps)[:100]
        else:
            ev = str(result.get("result") or "")[:120]
    else:
        ev = str(result or "")[:120]
    history.append(
        {
            "tool": name,
            "action": act,
            "args": key_args,
            "status": status,
            "error": err,
            "evidence": ev,
            "safety_block": safety_block,
        }
    )
    if len(history) > 40:
        del history[:-40]


def _compress_history(tool_history: List[Dict[str, Any]]) -> str:
    lines: List[str] = []
    for item in (tool_history or [])[-25:]:
        act = f".{item['action']}" if item.get("action") else ""
        args_s = ", ".join(f"{k}={v}" for k, v in list((item.get("args") or {}).items())[:3])
        tail = f"ERR:{item['error']}" if item.get("error") else item.get("evidence", "")
        lines.append(f"- {item.get('tool')}{act}({args_s}) -> {item.get('status')} | {tail[:100]}")
    out = "\n".join(lines)
    return out[:2500]


def _get_api_key() -> Optional[str]:
    key = os.environ.get("GEMINI_API_KEY") or os.environ.get("GOOGLE_API_KEY")
    if key:
        return key
    try:
        from nexus_config.settings import get_settings

        s = get_settings()
        return getattr(s, "GEMINI_API_KEY", None) or getattr(s, "GOOGLE_API_KEY", None)
    except Exception:
        return None


def verify_turn_completion(
    user_prompt: str,
    tool_history: List[Dict[str, Any]],
    assistant_text: str,
    *,
    timeout_s: float = 4.0,
    client_factory: Optional[Callable[..., Any]] = None,
) -> Dict[str, Any]:
    """Check whether all requested user deliverables actually succeeded in tool_history (fail-open)."""
    if has_safety_refusal(tool_history):
        return {"complete": True, "missing_step": "", "skipped": "safety_refusal"}
    from nexus_brain.api_key_pool import get_api_key_pool

    pool = get_api_key_pool()
    if pool.slot_count() == 0 and not _get_api_key() and client_factory is None:
        return {"complete": True, "missing_step": "", "skipped": "no_api_key"}

    try:
        from google.genai import types

        hist_txt = _compress_history(tool_history) or "(no tools called yet)"
        prompt = (
            "Given the user's request and the actual tool execution log (trust ONLY tool outcomes, never the assistant's verbal claims), "
            "did the agent complete EVERY distinct requirement requested by the user? "
            "If any requirement was skipped, failed, or left unverified (e.g. an unsubmitted form, unwritten file, uncommitted git change, unclicked target, or unresolved error), "
            'return {"complete": false, "missing_step": "<one crisp actionable sentence telling the agent the exact next missing step>"}. '
            'Otherwise return {"complete": true, "missing_step": ""}.\n\n'
            f"USER REQUEST:\n{str(user_prompt or '')[:800]}\n\n"
            f"TOOL EXECUTION LOG:\n{hist_txt}\n\n"
            f"ASSISTANT FINAL TEXT:\n{str(assistant_text or '')[:300]}"
        )
        cfg_kwargs: Dict[str, Any] = {
            "temperature": 0.0,
            "max_output_tokens": 120,
            "response_mime_type": "application/json",
            "http_options": types.HttpOptions(timeout=int(max(10000, timeout_s * 1000))),
        }
        if hasattr(types, "ThinkingConfig"):
            cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_level="minimal")

        v_models = [os.environ.get("NEXUS_VERIFIER_MODEL", "").strip() or "gemini-helium", "gemini-3.5-flash-lite"]
        resp = None
        for v_model in dict.fromkeys(v_models):
            try:
                v_cfg = dict(cfg_kwargs)
                if "lite" in v_model:
                    v_cfg.pop("thinking_config", None)
                _slot, resp = pool.run_with_key_failover(
                    lambda _s, c, m=v_model, vc=v_cfg: c.models.generate_content(
                        model=m, contents=prompt, config=types.GenerateContentConfig(**vc)
                    ),
                    model=v_model,
                    client_factory=client_factory,
                )
                break
            except Exception as exc:
                if "404" in str(exc) or "NOT_FOUND" in str(exc):
                    continue
                raise
        raw = str(getattr(resp, "text", "") or "").strip()
        m = re.search(r"\{.*\}", raw, re.S)
        obj = json.loads(m.group(0) if m else raw)
        if isinstance(obj, dict) and "complete" in obj:
            return {
                "complete": bool(obj.get("complete")),
                "missing_step": str(obj.get("missing_step") or "").strip(),
            }
    except Exception as exc:
        return {"complete": True, "missing_step": "", "skipped": f"error:{type(exc).__name__}"}
    return {"complete": True, "missing_step": "", "skipped": "unparsed"}


async def maybe_nudge_session_completion(sess: Any) -> bool:
    """Async helper for GeminiLiveSession: verify compound turn completion and nudge if incomplete."""
    import asyncio

    prompt = (getattr(sess, "_current_user_prompt", "") or getattr(sess, "_user_text", "")).strip()
    if (
        os.environ.get("NEXUS_COMPLETION_VERIFIER", "1") == "0"
        or getattr(sess, "_turn_nudge_count", 0) >= 2
        or getattr(sess, "_tool_tasks", None)
        or not is_compound_request(prompt)
        or has_safety_refusal(getattr(sess, "_turn_tool_history", []))
    ):
        return False
    try:
        res = await asyncio.to_thread(
            verify_turn_completion,
            prompt,
            list(getattr(sess, "_turn_tool_history", [])),
            str(getattr(sess, "_assistant_text", "")),
        )
        if not res.get("complete") and res.get("missing_step") and getattr(sess, "_session", None) is not None and getattr(sess, "_running", False):
            sess._turn_nudge_count += 1
            sess._total_nudges_used += 1
            nudge = f"Continue — not finished yet. Remaining uncompleted requirement: {res['missing_step']}. Complete it now without repeating finished steps."
            await sess._session.send_client_content(turns={"role": "user", "parts": [{"text": nudge}]}, turn_complete=True)
            sess._set_state("thinking")
            return True
    except Exception:
        pass
    return False
