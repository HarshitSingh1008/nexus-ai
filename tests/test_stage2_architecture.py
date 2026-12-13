"""
Stage 2 Verification Tests:
  1. Declarative nexus.toml schema validation & 5-primitive architecture
  2. Hardware auto-profiler, `nexus doctor`, and `nexus init`
  3. Local OpenAI-compatible HTTP endpoint (`nexus serve`)
  4. Unified SkillEngine (SKILL.md parse/render, execution, legacy migrations)
"""

from __future__ import annotations

import json
from pathlib import Path
import threading
import urllib.request

import pytest
from pydantic import ValidationError


class TestRuntimeSpecAndHardware:
    def test_repo_nexus_toml_validates_and_exposes_5_primitives(self):
        from nexus_config.runtime_spec import describe_primitives, load_runtime_spec

        repo_toml = Path(__file__).resolve().parent.parent / "nexus.toml"
        assert repo_toml.exists()

        spec = load_runtime_spec(repo_toml)
        primitives = describe_primitives(spec)
        assert list(primitives.keys()) == [
            "Intelligence",
            "Engine",
            "Agents",
            "Tools & Memory",
            "Learning",
        ]
        assert spec.privacy.local_first is True
        assert spec.privacy.vision_privacy_gate == "block_cloud"

    def test_invalid_toml_key_fails_validation(self, tmp_path):
        from nexus_config.runtime_spec import load_runtime_spec

        bad = tmp_path / "bad.toml"
        bad.write_text('[intelligence]\nunknown_setting = "oops"\n', encoding="utf-8")
        with pytest.raises(ValidationError):
            load_runtime_spec(bad)

    def test_hardware_recommendations_for_4gb_vram_and_12gb_cpu(self):
        from nexus_config.hardware import GpuInfo, HardwareInfo, recommend_profile

        gpu_hw = HardwareInfo(
            platform="windows",
            cpu_brand="Intel Core i5",
            cpu_count=8,
            ram_gb=16.0,
            available_ram_gb=10.0,
            gpu=GpuInfo(vendor="nvidia", name="NVIDIA GeForce GTX 1650 Ti", vram_gb=4.0, count=1),
        )
        gpu_rec = recommend_profile(gpu_hw)
        assert gpu_rec.tier == "gpu_4gb_vram"
        assert gpu_rec.engine == "ollama"
        assert "2b" in gpu_rec.fast_model or "3b" in gpu_rec.deep_model
        assert gpu_rec.stt_model == "small.en"

        cpu_hw = HardwareInfo(
            platform="windows",
            cpu_brand="Intel Core i3-7020U",
            cpu_count=4,
            ram_gb=12.0,
            available_ram_gb=6.0,
            gpu=None,
        )
        cpu_rec = recommend_profile(cpu_hw)
        assert cpu_rec.tier == "cpu_12gb"
        assert cpu_rec.stt_model == "base.en"

    def test_init_and_doctor_cli_json(self, tmp_path, monkeypatch, capsys):
        from nexus_cli.cli import _cmd_doctor, _cmd_init
        from nexus_config.runtime_spec import load_runtime_spec

        out_toml = tmp_path / "nexus.toml"
        _cmd_init(["--output", str(out_toml)])
        assert out_toml.exists()
        spec = load_runtime_spec(out_toml)
        assert spec.agents.ui_serialization_lock is True

        capsys.readouterr()
        monkeypatch.setenv("NEXUS_CONFIG_PATH", str(out_toml))
        _cmd_doctor(["--json", "--no-probe"])
        captured = capsys.readouterr().out
        report = json.loads(captured)
        assert report["config_valid"] is True
        assert list(report["primitives"].keys()) == [
            "Intelligence",
            "Engine",
            "Agents",
            "Tools & Memory",
            "Learning",
        ]


class TestLocalOpenAIServer:
    def test_refuses_non_loopback_without_opt_in(self):
        from nexus.server import create_local_server

        with pytest.raises(ValueError, match="non-loopback"):
            create_local_server(host="0.0.0.0", port=0)

    def test_health_models_and_chat_completions(self):
        from nexus.server import create_local_server

        seen_payloads = []

        def _fake_handler(payload):
            seen_payloads.append(payload)
            return "Hello from local Nexus"

        server = create_local_server(
            host="127.0.0.1",
            port=0,
            completion_handler=_fake_handler,
        )
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(f"http://127.0.0.1:{port}/health", timeout=3) as resp:
                health = json.loads(resp.read().decode("utf-8"))
            assert health["status"] == "ok"
            assert "Intelligence" in health["primitives"]

            with urllib.request.urlopen(f"http://127.0.0.1:{port}/v1/models", timeout=3) as resp:
                models = json.loads(resp.read().decode("utf-8"))
            assert models["object"] == "list"
            assert any(m["id"] == "nexus-local" for m in models["data"])

            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/chat/completions",
                data=json.dumps({
                    "model": "nexus-local",
                    "messages": [{"role": "user", "content": "Say hi"}],
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=3) as resp:
                cmpl = json.loads(resp.read().decode("utf-8"))
            assert cmpl["object"] == "chat.completion"
            assert cmpl["choices"][0]["message"]["content"] == "Hello from local Nexus"
            assert len(seen_payloads) == 1

            # Streaming SSE check
            stream_req = urllib.request.Request(
                f"http://127.0.0.1:{port}/v1/chat/completions",
                data=json.dumps({
                    "model": "nexus-local",
                    "messages": [{"role": "user", "content": "Stream"}],
                    "stream": True,
                }).encode("utf-8"),
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(stream_req, timeout=3) as resp:
                sse_body = resp.read().decode("utf-8")
            assert '"chat.completion.chunk"' in sse_body
            assert "data: [DONE]" in sse_body
        finally:
            server.shutdown()
            server.server_close()


class TestUnifiedSkillEngine:
    def test_skill_md_roundtrip_and_disk_persistence(self, tmp_path):
        from nexus_brain.skill_engine import (
            SkillEngine,
            SkillParameterSpec,
            SkillSpec,
            SkillStepSpec,
            parse_skill_md,
        )

        engine = SkillEngine(skills_dir=tmp_path / "skills", include_builtins=False)
        spec = SkillSpec(
            name="release-check",
            description="Run lint and unit tests cleanly",
            instructions="1. Check git status.\n2. Run pytest suite.",
            kind="workflow",
            tags=["ci", "qa"],
            recommended_tools=["run_system_command"],
            parameters=[SkillParameterSpec(name="target", type="string", default="tests/")],
            steps=[
                SkillStepSpec(
                    id="step_1",
                    description="Execute pytest",
                    tool="run_system_command",
                    tool_input={"command": "pytest {{target}}"},
                    output_key="test_out",
                )
            ],
        )
        saved = engine.register(spec, persist=True)
        md_file = tmp_path / "skills" / "release-check" / "SKILL.md"
        assert saved.source_path == md_file
        assert md_file.exists()

        reloaded = SkillEngine(skills_dir=tmp_path / "skills", include_builtins=False)
        got = reloaded.get("release-check")
        assert got is not None
        assert got.kind == "workflow"
        assert got.steps[0].tool_input["command"] == "pytest {{target}}"
        parsed = parse_skill_md(md_file.read_text(encoding="utf-8"))
        assert parsed.parameters[0].name == "target"

    @pytest.mark.asyncio
    async def test_execute_skill_with_params_and_dependencies(self, tmp_path):
        from nexus_brain.skill_engine import SkillEngine, SkillSpec, SkillStepSpec

        engine = SkillEngine(skills_dir=tmp_path / "skills", include_builtins=False)
        spec = SkillSpec(
            name="chain-demo",
            description="Two-step chained skill",
            kind="workflow",
            steps=[
                SkillStepSpec(
                    id="s1",
                    tool="echo_tool",
                    tool_input={"text": "hi {{user}}"},
                    output_key="greeting",
                ),
                SkillStepSpec(
                    id="s2",
                    tool="upper_tool",
                    tool_input={"msg": "${greeting}"},
                    depends_on=["s1"],
                ),
            ],
        )

        async def _fake_tool(name, inp, _ui):
            if name == "echo_tool":
                return inp["text"]
            return str(inp["msg"]).upper()

        res = await engine.execute(spec, params={"user": "Nexus"}, tool_executor=_fake_tool)
        assert res.success is True
        assert res.results["s1"] == "hi Nexus"
        assert res.results["s2"] == "HI NEXUS"

    def test_legacy_migrations_all_formats_to_skill_md(self, tmp_path):
        from nexus_brain.skill_engine import SkillEngine

        app_root = tmp_path / ".nexus_ai"
        (app_root / "skills").mkdir(parents=True)
        (app_root / "workflows").mkdir(parents=True)
        (app_root / "playbooks").mkdir(parents=True)

        # 1. Legacy skill.json
        (app_root / "skills" / "legacy-helper.json").write_text(
            json.dumps({
                "name": "legacy-helper",
                "description": "Legacy skill json",
                "instructions": "Step 1\nStep 2",
                "tags": ["legacy"],
                "recommended_tools": ["think"],
            }),
            encoding="utf-8",
        )
        # 2. Legacy walkthroughs.json
        (app_root / "walkthroughs.json").write_text(
            json.dumps([{"id": "wt01", "app": "notepad", "goal": "Type hello", "steps": ["Open", "Type"]}]),
            encoding="utf-8",
        )
        # 3. Legacy .nexflow.json
        (app_root / "workflows" / "daily-sync.nexflow.json").write_text(
            json.dumps({
                "name": "daily-sync",
                "description": "Sync local files",
                "steps": [{"id": "s1", "description": "Check", "tool": "file_manager", "tool_input": {"action": "list"}}],
            }),
            encoding="utf-8",
        )
        # 4. Legacy playbook.json
        (app_root / "playbooks" / "site-audit.json").write_text(
            json.dumps({
                "name": "site-audit",
                "description": "Audit site",
                "trigger_keywords": ["audit", "site"],
                "trigger_intents": ["audit"],
                "steps": [{"id": "s1", "description": "Fetch", "tool": "web_fetch", "tool_input": {"url": "https://example.com"}}],
            }),
            encoding="utf-8",
        )

        engine = SkillEngine(skills_dir=app_root / "skills", include_builtins=False)
        counts = engine.migrate_all_legacy(app_root)
        assert counts == {"skills": 1, "walkthroughs": 1, "workflows": 1, "playbooks": 1}

        reloaded = SkillEngine(skills_dir=app_root / "skills", include_builtins=False)
        assert reloaded.get("legacy-helper") is not None
        assert len(reloaded.search(kind="walkthrough", app="notepad")) == 1
        assert reloaded.get("daily-sync") is not None
        matched = reloaded.match("run an audit on site", kind="playbook")
        assert matched is not None and matched.name == "site-audit"
