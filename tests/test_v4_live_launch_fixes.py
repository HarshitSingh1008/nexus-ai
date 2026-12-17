"""Targeted unit tests for NEXUS AI v4.0.0 live launch fixes."""

from __future__ import annotations

import asyncio
import unittest
from unittest.mock import MagicMock, patch


class TestLiveLaunchFixes(unittest.TestCase):
    def test_reflex_router_rejects_compound_opened_chrome_command(self):
        from nexus_brain.reflex_router import ReflexRouter

        router = ReflexRouter()
        decisions = router.route(
            "Could you search YouTube for me on this Chrome window you've just opened?"
        )
        for d in decisions:
            self.assertNotEqual(d.tool_name, "open_application")

    def test_gemini_live_1008_circuit_breaker(self):
        from nexus_brain.live_session import GeminiLiveSession, LiveRuntimeConfig

        async def _run():
            cfg = LiveRuntimeConfig(enabled=True, api_key="bad-key")
            session = GeminiLiveSession(cfg)
            with (
                patch.object(session, "_create_client", return_value=MagicMock()),
                patch.object(
                    session,
                    "_connect_with_fallback",
                    side_effect=RuntimeError("1008 API key not valid"),
                ) as mock_connect,
            ):
                ok1 = await session._start_locked()
                ok2 = await session._start_locked()
                self.assertFalse(ok1)
                self.assertFalse(ok2)
                self.assertEqual(mock_connect.call_count, 1)
                self.assertIsNotNone(session._live_disabled_reason)

        asyncio.run(_run())

    def test_hud_state_machine_turn_id_gating(self):
        from nexus_overlay.core_integration import HudStateMachine

        async def _run():
            events = []

            async def _broadcast(payload):
                events.append(payload)

            sm = HudStateMachine(_broadcast)
            t1 = await sm.start_turn()
            t2 = await sm.start_turn()
            # Stale turn t1 must be rejected
            self.assertFalse(await sm.transition("processing", t1))
            # Current turn t2 succeeds and resets to idle
            self.assertTrue(await sm.transition("processing", t2))
            self.assertTrue(await sm.transition("idle", t2))
            self.assertEqual(events[-1]["state"], "idle")

        asyncio.run(_run())

    def test_overlay_integration_idempotent_init(self):
        from nexus_overlay.core_integration import OverlayIntegration

        oi = OverlayIntegration()
        self.assertTrue(oi.initialize())
        self.assertTrue(oi._initialized)
        # Second call is a no-op
        self.assertTrue(oi.initialize())


if __name__ == "__main__":
    unittest.main()
