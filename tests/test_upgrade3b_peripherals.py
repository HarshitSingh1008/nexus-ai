import ast
import pathlib
import unittest


ROOT = pathlib.Path(__file__).resolve().parents[1]


def _tree(relative_path):
    return ast.parse((ROOT / relative_path).read_text(encoding="utf-8"))


def _calls(tree, method_name):
    return [
        node
        for node in ast.walk(tree)
        if isinstance(node, ast.Call)
        and isinstance(node.func, ast.Attribute)
        and node.func.attr == method_name
    ]


class Upgrade3BPeripheralTests(unittest.TestCase):
    def test_knowledge_graph_configures_sqlite_concurrency(self):
        source = (ROOT / "nexus_memory" / "knowledge_graph.py").read_text(
            encoding="utf-8"
        )
        tree = ast.parse(source)
        connect = _calls(tree, "connect")
        self.assertTrue(
            any(
                any(
                    keyword.arg == "check_same_thread"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is False
                    for keyword in call.keywords
                )
                for call in connect
            )
        )
        self.assertIn("threading.RLock()", source)
        self.assertIn("PRAGMA journal_mode=WAL", source)
        self.assertIn("PRAGMA busy_timeout=5000", source)

    def test_skill_executor_passes_registry_input_and_ui_positionally(self):
        tree = _tree("nexus_brain/skill_engine.py")
        execute_calls = _calls(tree, "execute")
        self.assertTrue(
            any(
                len(call.args) == 3
                and isinstance(call.func.value, ast.Name)
                and call.func.value.id == "registry"
                for call in execute_calls
            )
        )

    def test_chroma_clients_disable_anonymized_telemetry(self):
        tree = _tree("nexus_memory/vector_store.py")
        settings_calls = [
            node
            for node in ast.walk(tree)
            if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Name)
            and node.func.id == "Settings"
        ]
        self.assertTrue(
            any(
                any(
                    keyword.arg == "anonymized_telemetry"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value is False
                    for keyword in call.keywords
                )
                for call in settings_calls
            )
        )
        client_calls = [
            call
            for name in ("PersistentClient", "EphemeralClient")
            for call in _calls(tree, name)
        ]
        self.assertEqual(len(client_calls), 2)
        self.assertTrue(
            all(
                any(keyword.arg == "settings" for keyword in call.keywords)
                for call in client_calls
            )
        )

    def test_tts_uses_native_edge_rate_and_shuts_down_presynthesis_pool(self):
        tree = _tree("nexus_audio/tts_engine.py")
        mixer_preinit = _calls(tree, "pre_init")
        self.assertTrue(
            any(
                any(
                    keyword.arg == "frequency"
                    and isinstance(keyword.value, ast.Constant)
                    and keyword.value.value == 24000
                    for keyword in call.keywords
                )
                for call in mixer_preinit
            )
        )
        shutdowns = _calls(tree, "shutdown")
        self.assertTrue(
            any(
                isinstance(call.func.value, ast.Attribute)
                and call.func.value.attr == "_presynth_pool"
                and {"wait", "cancel_futures"}
                <= {keyword.arg for keyword in call.keywords}
                for call in shutdowns
            )
        )

    def test_subprocess_calls_set_no_window_flag(self):
        paths = (
            "nexus_config/hardware.py",
            "nexus_tools/tools/t14_code_editor_control.py",
            "nexus_tools/tools/t22_git_operations.py",
        )
        for relative_path in paths:
            tree = _tree(relative_path)
            calls = [
                call
                for call in _calls(tree, "run")
                if isinstance(call.func.value, ast.Name)
                and call.func.value.id == "subprocess"
            ]
            self.assertTrue(calls, relative_path)
            self.assertTrue(
                all(
                    any(keyword.arg == "creationflags" for keyword in call.keywords)
                    for call in calls
                ),
                relative_path,
            )


if __name__ == "__main__":
    unittest.main()
