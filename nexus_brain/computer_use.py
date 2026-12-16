"""Tier-3 Gemini Computer Use fallback with safety approval & SoM vision backup."""

from __future__ import annotations

import logging
import os
from typing import Any, Dict, Optional, Tuple

logger = logging.getLogger("nexus.computer_use")


def denormalize_coords(x: float, y: float, width: int, height: int) -> Tuple[int, int]:
    """Map normalized 0..1000 coordinates to clamped actual screen pixels."""
    w = max(1, int(width))
    h = max(1, int(height))
    nx = max(0.0, min(1000.0, float(x)))
    ny = max(0.0, min(1000.0, float(y)))
    px = min(w - 1, max(0, int(round((nx / 1000.0) * w))))
    py = min(h - 1, max(0, int(round((ny / 1000.0) * h))))
    return px, py


class ComputerUseFallback:
    """Invoked only when Tier 0-2 fail on a UIA-blind / canvas app."""

    def __init__(self, llm_router: Any = None, approval_store: Any = None) -> None:
        self._router = llm_router
        self._approval_store = approval_store

    def _get_router(self):
        if self._router is None:
            from nexus_brain.llm_router import get_llm_router
            self._router = get_llm_router()
        return self._router

    def _get_approval_store(self):
        if self._approval_store is None:
            from nexus_brain.approval_store import get_approval_store
            self._approval_store = get_approval_store()
        return self._approval_store

    @staticmethod
    def supports_native_computer_use() -> bool:
        try:
            from google.genai import types  # type: ignore
            return hasattr(types, "ComputerUse") and bool(os.environ.get("GEMINI_API_KEY"))
        except Exception:
            return False

    def handle_safety_decision(
        self,
        action_name: str,
        args: Dict[str, Any],
        safety_decision: Optional[Dict[str, Any]],
    ) -> Optional[Dict[str, Any]]:
        """Route any confirmation-required safety_decision into ApprovalStore."""
        if not safety_decision:
            return None
        decision = str(safety_decision.get("decision") or safety_decision.get("type") or "").lower()
        if decision not in ("require_confirmation", "confirm", "ask_user"):
            return None
        reason = str(safety_decision.get("explanation") or safety_decision.get("reason") or "Computer Use safety confirmation required")
        store = self._get_approval_store()
        req = store.queue_action(
            action_type=f"desktop_automation:{action_name}",
            description=reason,
            payload={"tool": "desktop_automation", "action": action_name, "args": args},
            permission_key=f"computer_use:{action_name}",
            tier="high",
        )
        return {
            "success": False,
            "requires_approval": True,
            "approval_id": getattr(req, "id", None),
            "reason": reason,
        }

    async def propose_action(
        self,
        goal: str,
        screenshot_b64: Optional[str] = None,
        *,
        width: int = 1920,
        height: int = 1080,
    ) -> Dict[str, Any]:
        """Propose a Tier-3 UI action using native Gemini Computer Use or Hydra vision fallback."""
        from nexus_tools.automation_guard import get_automation_guard
        guard = get_automation_guard()
        if getattr(guard, "abort_requested", False) or (callable(getattr(guard, "is_aborted", None)) and guard.is_aborted()):
            return {"success": False, "aborted": True, "error": "AutomationGuard aborted"}

        if self.supports_native_computer_use() and screenshot_b64:
            try:
                import base64
                from google import genai  # type: ignore
                from google.genai import types  # type: ignore

                api_key = os.environ.get("GEMINI_API_KEY", "").split(",")[0].strip()
                client = genai.Client(api_key=api_key)
                cfg = types.GenerateContentConfig(
                    tools=[
                        types.Tool(
                            computer_use=types.ComputerUse(
                                environment=types.Environment.ENVIRONMENT_BROWSER,
                                enable_prompt_injection_detection=True,
                            )
                        )
                    ]
                )
                img_bytes = base64.b64decode(screenshot_b64)
                resp = client.models.generate_content(
                    model="gemini-4-hydrogen",
                    contents=[
                        types.Part.from_bytes(data=img_bytes, mime_type="image/png"),
                        f"Goal: {goal}",
                    ],
                    config=cfg,
                )
                for cand in getattr(resp, "candidates", []) or []:
                    for part in getattr(getattr(cand, "content", None), "parts", []) or []:
                        fc = getattr(part, "function_call", None)
                        if not fc:
                            continue
                        fc_args = dict(getattr(fc, "args", {}) or {})
                        safety_block = self.handle_safety_decision(
                            fc.name, fc_args, fc_args.get("safety_decision")
                        )
                        if safety_block:
                            return safety_block
                        if "x" in fc_args and "y" in fc_args:
                            px, py = denormalize_coords(fc_args["x"], fc_args["y"], width, height)
                            fc_args["px"], fc_args["py"] = px, py
                        return {"success": True, "backend": "gemini_computer_use", "action": fc.name, "args": fc_args}
            except Exception as exc:
                logger.warning("Native ComputerUse failed, falling back to Hydra vision: %s", exc)

        # Fallback: HydraRouter(..., role="vision") + Set-of-Mark JSON
        router = self._get_router()
        user_content: Any = f"Propose one JSON action {{\"action\": \"click|type|hotkey\", \"x\": 0..1000, \"y\": 0..1000, \"text\": \"...\"}} for goal: {goal}"
        if screenshot_b64:
            user_content = [
                {"type": "text", "text": user_content},
                {"type": "image_url", "image_url": {"url": f"data:image/png;base64,{screenshot_b64}"}},
            ]
        resp = await router.hydra_generate(
            [
                {"role": "system", "content": "You are a Tier-3 Set-of-Mark UI action proposer. Reply with a single JSON object only."},
                {"role": "user", "content": user_content},
            ],
            role="vision",
            temperature=0.0,
            max_tokens=256,
        )
        return {
            "success": resp.success,
            "backend": "hydra_vision_som",
            "raw": resp.content,
            "error": resp.error,
        }
