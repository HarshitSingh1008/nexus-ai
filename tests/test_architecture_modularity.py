"""Headless structural & modularity guard tests for Stage 3."""

from __future__ import annotations

from pathlib import Path
from unittest.mock import MagicMock, patch


def test_new_modules_import_and_reexports_intact():
    from nexus_brain import hydra_pool, live_audio, live_config, live_session, live_vision, llm_providers, llm_router
    from nexus_overlay import control_handlers, core_integration, voice_input

    assert live_session.GeminiLiveSession is not None
    assert live_session.LiveRuntimeConfig is live_config.LiveRuntimeConfig
    assert live_session.build_tool_declarations is live_config.build_tool_declarations
    assert issubclass(live_session.GeminiLiveSession, live_audio.LiveAudioMixin)
    assert issubclass(live_session.GeminiLiveSession, live_vision.LiveVisionMixin)

    assert core_integration.OverlayIntegration is not None
    assert core_integration.HudStateMachine is not None
    assert issubclass(core_integration.OverlayIntegration, control_handlers.OverlayControlMixin)
    assert issubclass(core_integration.OverlayIntegration, voice_input.OverlayVoiceMixin)

    assert llm_router.LLMRouter is not None
    assert llm_router.ModelSlot is hydra_pool.ModelSlot
    assert llm_router.get_llm_router is not None
    assert issubclass(llm_router.LLMRouter, hydra_pool.HydraPoolMixin)
    assert issubclass(llm_router.LLMRouter, llm_providers.LLMProvidersMixin)


def test_mega_file_line_count_ceilings():
    ceilings = {
        "nexus_tools/win_driver/uia_actions.py": 650,
        "nexus_brain/live_session.py": 550,
        "nexus_overlay/core_integration.py": 600,
        "nexus_brain/llm_router.py": 700,
        "nexus_tools/tools/t06_desktop_automation.py": 240,
    }
    for rel, max_lines in ceilings.items():
        count = len(Path(rel).read_text(encoding="utf-8").splitlines())
        assert count <= max_lines, f"{rel} grew to {count} lines (ceiling {max_lines})"


def test_live_flush_playback_survives_portaudio_error():
    from nexus_brain.live_session import GeminiLiveSession

    sess = GeminiLiveSession()
    bad_stream = MagicMock()
    bad_stream.abort.side_effect = RuntimeError("PortAudioError: stream aborted")
    sess._output_stream = bad_stream
    sess._owns_output_stream = True
    sess._pcm_buf.extend(b"\x01\x02" * 100)

    with (
        patch.object(sess, "_stop_output_stream") as mock_stop,
        patch.object(sess, "_ensure_output_stream") as mock_ensure,
    ):
        elapsed = sess.flush_playback()

    assert elapsed >= 0.0
    assert len(sess._pcm_buf) == 0
    mock_stop.assert_called_once()
    mock_ensure.assert_called_once()


def test_no_phantom_self_getattr():
    import ast

    root = Path(__file__).resolve().parent.parent
    py_files = [root / "main.py"] + [
        p for d in root.glob("nexus*") if d.is_dir() for p in d.rglob("*.py")
    ]
    assigned_attrs: set[str] = set()
    getattr_calls: list[tuple[str, int, str]] = []

    for path in py_files:
        tree = ast.parse(path.read_text(encoding="utf-8-sig"), filename=str(path))
        for node in ast.walk(tree):
            if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
                assigned_attrs.add(node.name)
            elif isinstance(node, ast.ClassDef):
                for item in node.body:
                    if isinstance(item, ast.Assign):
                        for target in item.targets:
                            if isinstance(target, ast.Name):
                                assigned_attrs.add(target.id)
                    elif isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name):
                        assigned_attrs.add(item.target.id)
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name) and node.value.id == "self":
                if isinstance(node.ctx, ast.Store):
                    assigned_attrs.add(node.attr)
            elif isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "setattr":
                if (
                    len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id == "self"
                    and isinstance(node.args[1], ast.Constant)
                    and isinstance(node.args[1].value, str)
                ):
                    assigned_attrs.add(node.args[1].value)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id == "getattr":
                if (
                    len(node.args) >= 2
                    and isinstance(node.args[0], ast.Name)
                    and node.args[0].id == "self"
                    and isinstance(node.args[1], ast.Constant)
                    and isinstance(node.args[1].value, str)
                ):
                    attr = node.args[1].value
                    if not (attr.startswith("__") and attr.endswith("__")):
                        getattr_calls.append((str(path.relative_to(root)), node.lineno, attr))

    phantom = [
        f"{rel}:{lineno} -> getattr(self, {attr!r})"
        for rel, lineno, attr in getattr_calls
        if attr not in assigned_attrs
    ]
    assert not phantom, "Phantom getattr(self, ...) references found:\n" + "\n".join(phantom)
