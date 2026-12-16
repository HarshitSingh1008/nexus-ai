"""NEXUS AI v4.0 — 3-Layer Secure Python Sandbox."""

import ast
import os
import subprocess
import sys
import tempfile

from nexus_config.settings import APP_ROOT, get_settings

BANNED_IMPORTS = {
    "os", "sys", "subprocess", "shutil", "socket", "http", "urllib",
    "requests", "httpx", "ctypes", "importlib", "pickle", "marshal",
    "pty", "fcntl", "resource", "signal", "multiprocessing", "threading",
    "asyncio", "webbrowser", "ftplib", "smtplib", "poplib", "imaplib",
}
BANNED_ATTRS = {
    "__subclasses__", "__bases__", "__mro__", "__class__", "__globals__",
    "__builtins__", "__import__", "__code__", "__closure__", "__func__",
    "__self__", "__dict__", "system", "popen", "exec", "eval",
}
BANNED_CALLS = {
    "exec", "eval", "compile", "__import__", "open", "input",
    "breakpoint", "memoryview", "vars", "locals", "globals", "dir",
}


def ast_validate(code_str: str, max_nodes: int = 500) -> dict:
    """Validate Python source code AST against banned imports, attrs, and calls."""
    try:
        tree = ast.parse(code_str)
    except SyntaxError as e:
        return {"valid": False, "error": f"Syntax: {e}"}

    class SecurityVisitor(ast.NodeVisitor):
        def __init__(self) -> None:
            self.node_count = 0
            self.errors: list[str] = []

        def visit(self, node: ast.AST) -> None:
            self.node_count += 1
            if self.node_count > max_nodes:
                self.errors.append("Node count exceeded")
                return
            if isinstance(node, ast.Import):
                for alias in node.names:
                    top = alias.name.split(".")[0]
                    if top in BANNED_IMPORTS:
                        self.errors.append(f"Banned import: {alias.name}")
            elif isinstance(node, ast.ImportFrom):
                top = (node.module or "").split(".")[0]
                if top in BANNED_IMPORTS:
                    self.errors.append(f"Banned import: {node.module}")
            elif isinstance(node, ast.Attribute):
                attr = f".{node.attr}"
                if attr.lstrip(".") in BANNED_ATTRS or attr in BANNED_ATTRS:
                    self.errors.append(f"Banned attribute: {attr}")
            elif isinstance(node, ast.Call):
                if isinstance(node.func, ast.Name) and node.func.id in BANNED_CALLS:
                    self.errors.append(f"Banned call: {node.func.id}")
            elif isinstance(node, ast.Subscript):
                if isinstance(node.slice, ast.Constant) and isinstance(node.slice.value, str):
                    for banned in ("__builtins__", "__import__"):
                        if banned in node.slice.value:
                            self.errors.append(f"Banned string: {node.slice.value}")
            self.generic_visit(node)

    visitor = SecurityVisitor()
    visitor.visit(tree)
    if visitor.errors:
        return {"valid": False, "error": "; ".join(visitor.errors[:5]), "node_count": visitor.node_count}
    return {"valid": True, "node_count": visitor.node_count}


def run_in_subprocess(code_str: str, timeout: int = 30, max_memory_mb: int = 512) -> dict:
    """Execute validated Python code inside an isolated `-I -s` subprocess."""
    with tempfile.NamedTemporaryFile(
        suffix=".py", mode="w", delete=False, dir=APP_ROOT / "temp", encoding="utf-8"
    ) as tmp:
        tmp.write(code_str)
        tmp_path = tmp.name
    try:
        proc = subprocess.run(
            [sys.executable, "-I", "-s", tmp_path],
            capture_output=True,
            text=True,
            timeout=timeout,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return {
            "success": proc.returncode == 0,
            "stdout": proc.stdout,
            "stderr": proc.stderr,
            "returncode": proc.returncode,
        }
    except subprocess.TimeoutExpired:
        return {"success": False, "stdout": "", "stderr": "[TIMEOUT]", "returncode": -1}
    except Exception as e:
        return {"success": False, "stdout": "", "stderr": str(e), "returncode": -2}
    finally:
        try:
            os.unlink(tmp_path)
        except OSError:
            pass


def sandbox_execute(code_str: str, timeout=None, max_memory_mb=None) -> dict:
    """Validate AST and run code in an isolated subprocess."""
    s = get_settings()
    timeout = timeout or s.SANDBOX_TIMEOUT_SECONDS
    max_memory_mb = max_memory_mb or s.SANDBOX_MAX_MEMORY_MB
    validation = ast_validate(code_str)
    if not validation["valid"]:
        return {"success": False, "result": None, "error": validation["error"], "stage": "ast"}
    sub_result = run_in_subprocess(code_str, timeout, max_memory_mb)
    return {
        "success": sub_result["success"],
        "result": sub_result["stdout"],
        "error": sub_result["stderr"],
        "stage": "subprocess",
    }
