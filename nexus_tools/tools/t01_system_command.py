"""
NEXUS AI v4.0 — Tool 01: Whitelisted system command execution.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Executes whitelisted CLI commands via subprocess with strict security:
  - Only ALLOWED_COMMANDS list (no arbitrary command exec)
  - Path traversal prevention
  - Timeout enforcement
  - Stderr capture
  - Non-interactive execution enforced
"""

import json
import logging
import re
import shlex
import subprocess
import sys
import time
from typing import Optional, List, Dict, Any

logger = logging.getLogger("nexus.tool.system_command")


# ─── Whitelisted Commands ────────────────────────────────────────────────────
# Only these commands can be executed. All others are rejected.
# Each entry: (command_name, [allowed_flag_prefixes], description)
ALLOWED_COMMANDS: Dict[str, Dict[str, Any]] = {
    "ls":     {"flags": ["-l", "-a", "-la", "-al", "-lh", "-lah", "-1", "-R", "-h"], "desc": "List directory contents"},
    "pwd":    {"flags": [], "desc": "Print working directory"},
    "whoami": {"flags": [], "desc": "Print current user"},
    "uname":  {"flags": ["-a", "-r", "-s", "-m"], "desc": "System information"},
    "date":   {"flags": [], "desc": "Current date and time"},
    "echo":   {"flags": [], "desc": "Print text (no env vars)"},
    "cat":    {"flags": [], "desc": "Display file contents"},
    "head":   {"flags": ["-n", "-c"], "desc": "First lines of file"},
    "tail":   {"flags": ["-n", "-c", "-f"], "desc": "Last lines of file"},
    "wc":     {"flags": ["-l", "-w", "-c", "-m"], "desc": "Word/line/char count"},
    "df":     {"flags": ["-h", "-H"], "desc": "Disk space usage"},
    "du":     {"flags": ["-h", "-s", "-sh", "-h --max-depth=1"], "desc": "Disk usage per path"},
    "ps":     {"flags": ["aux", "ef", "ax"], "desc": "Process list"},
    "find":   {"flags": ["-name", "-type", "-iname"], "desc": "Find files"},
    "grep":   {"flags": ["-r", "-i", "-n", "-l", "-c", "-v"], "desc": "Search text"},
    "which":  {"flags": [], "desc": "Locate a command"},
    "uptime": {"flags": [], "desc": "System uptime"},
    # Windows app launchers
    "notepad": {"flags": [], "desc": "Open Notepad"},
    "calc":   {"flags": [], "desc": "Open Calculator"},
    "mspaint": {"flags": [], "desc": "Open Paint"},
    "explorer": {"flags": [], "desc": "Open File Explorer"},
    "cmd":    {"flags": ["/c"], "desc": "Command prompt"},
    "powershell": {"flags": ["-Command", "-c"], "desc": "PowerShell"},
    "start":  {"flags": [], "desc": "Start application (Windows)"},
    "open":   {"flags": [], "desc": "Open file/app (macOS)"},
    # Developer tooling (non-destructive scope)
    "git":    {"flags": [], "desc": "Git version control (safe subcommands)"},
    "pytest": {"flags": [], "desc": "Run pytest test suite"},
    "python": {"flags": [], "desc": "Run Python script or module"},
    "python3": {"flags": [], "desc": "Run Python 3 script or module"},
    "py":     {"flags": [], "desc": "Run Python launcher script or module"},
}

_ALLOWED_GIT_SUBCOMMANDS = frozenset({
    "status", "diff", "log", "branch", "checkout", "switch",
    "add", "commit", "init", "show", "rev-parse", "rev-list",
    "config", "ls-files", "tag", "stash",
})
_BLOCKED_GIT_RE = re.compile(
    r"(?:^|\s)(?:push\s+.*(?:-f|--force)|reset\s+--hard|clean\s+.*-[a-z]*f|"
    r"branch\s+.*-D|filter-branch|rebase)\b",
    re.IGNORECASE,
)


def _validate_dev_command(command: str, args: List[str]) -> Optional[str]:
    """Enforce non-destructive scope for git/python/pytest."""
    joined = " ".join(str(a) for a in args)
    if command == "git":
        sub = ""
        i = 0
        while i < len(args):
            tok = str(args[i]).strip()
            if tok == "-C" and i + 1 < len(args):
                i += 2
                continue
            if not tok.startswith("-"):
                sub = tok.lower()
                break
            i += 1
        if not sub or sub not in _ALLOWED_GIT_SUBCOMMANDS:
            return f"Git subcommand '{sub or '(none)'}' is not in the safe developer whitelist."
        if _BLOCKED_GIT_RE.search(joined):
            return f"Destructive git operation blocked: {joined}"
    elif command in ("python", "python3", "py", "pytest"):
        if _DANGEROUS_SHELL_RE.search(joined):
            return f"Disallowed destructive operation in {command} arguments: {joined}"
    return None

# Shell-wrapper bodies are deliberately narrow: a model may ask for a simple
# PowerShell/cmd one-liner, but not for destructive or chainable shell payloads.
_SHELL_INJECTION_CHARS = (";", "&", "|", ">", "<", "`", "\n", "\r")
_DANGEROUS_SHELL_RE = re.compile(
    r"(?<!-)\b(?:remove-item|ri|rm|del|erase|rd|rmdir|stop-process|taskkill|format|"
    r"invoke-expression|iex|set-executionpolicy|shutdown|"
    r"restart-computer)\b",
    re.IGNORECASE,
)

_BLOCKED_START_TARGETS = {
    "cmd", "cmd.exe", "powershell", "powershell.exe", "pwsh", "pwsh.exe",
    "mshta", "mshta.exe", "wscript", "wscript.exe", "cscript", "cscript.exe",
    "rundll32", "rundll32.exe", "regsvr32", "regsvr32.exe", "certutil", "certutil.exe",
}
_BLOCKED_PS_FLAGS_RE = re.compile(
    r"(?:^|\s)(?:-encodedcommand|-enc|-ec)\b|\b(?:invoke-expression|iex)\b",
    re.IGNORECASE,
)


def _validate_start_process(body: str) -> Optional[str]:
    """Validate Start-Process / saps / start arguments against nested shells, LOLBins, and obfuscation."""
    import os
    if _BLOCKED_PS_FLAGS_RE.search(body):
        return f"Disallowed execution/obfuscation flag in Start-Process: {body}"
    low = body.lower()
    if "-windowstyle" in low and "hidden" in low:
        return f"Disallowed hidden-window Start-Process invocation: {body}"
    try:
        tokens = [_unquote_token(t) for t in shlex.split(body, posix=False)]
    except ValueError:
        tokens = body.split()
    for tok in tokens:
        base = os.path.basename(tok.strip().lower().strip("'\""))
        if base in _BLOCKED_START_TARGETS:
            return f"Disallowed nested shell or LOLBin target '{base}' in Start-Process"
    return None


def _unquote_token(token: str) -> str:
    """Remove the outer quotes kept by shlex.split(..., posix=False)."""
    if len(token) >= 2 and token[0] == token[-1] and token[0] in ("'", '"'):
        return token[1:-1]
    return token


def run_system_command(
    command: str,
    args: Optional[List[str]] = None,
    timeout: int = 15,
) -> str:
    """
    Execute a whitelisted system command with strict security validation.

    Use this tool when: The user asks to check system info, list files,
    search for files, or run any of the whitelisted commands.

    Args:
        command: The command to execute (must be in ALLOWED_COMMANDS list).
        args: Optional list of arguments/flags for the command.
              Each argument is validated against allowed flags.
        timeout: Maximum seconds before command is killed. Default 15, max 60.

    Returns:
        JSON string with keys:
          - success (bool): Whether the command executed successfully.
          - result (str): stdout output from the command.
          - error (str or null): stderr or validation error message.
          - returncode (int): Process exit code.

    Raises:
        No exceptions — all errors are returned in the JSON response.

    Example:
        >>> run_system_command("ls", ["-la"])
        '{"success": true, "result": "total 42\\ndrwxr-xr-x...", "error": null, "returncode": 0}'
        
        >>> run_system_command("rm", ["-rf", "/"])
        '{"success": false, "result": null, "error": "Command 'rm' is not in the whitelist", "returncode": -1}'
    """
    start = time.perf_counter()
    raw_cmd_str = str(command or "").strip()

    # Pre-parse obfuscation & smuggling guards
    if "^" in raw_cmd_str:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Disallowed caret obfuscation in command: {raw_cmd_str}",
            "returncode": -1,
        })
    if re.search(r"%[A-Za-z_][A-Za-z0-9_]*%", raw_cmd_str):
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Disallowed environment-variable command smuggling: {raw_cmd_str}",
            "returncode": -1,
        })
    if any(ch in raw_cmd_str for ch in _SHELL_INJECTION_CHARS):
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Disallowed shell metacharacter in command: {raw_cmd_str}",
            "returncode": -1,
        })

    # Models often emit `powershell -Command "..."` as one command string.
    # Parse it with Windows-style quoting before any whitelist/security check.
    try:
        parsed = shlex.split(raw_cmd_str, posix=False)
    except ValueError as exc:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Invalid command quoting: {exc}",
            "returncode": -1,
        })

    if parsed:
        parsed_args = [_unquote_token(token) for token in parsed[1:]]
        if args:
            parsed_args.extend(str(a) for a in args)
        command = _unquote_token(parsed[0])
        args = parsed_args
    else:
        command = raw_cmd_str
        args = [str(a) for a in (args or [])]

    # Check raw args for caret obfuscation or env smuggling as well
    for a in args:
        a_s = str(a)
        if "^" in a_s:
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Disallowed caret obfuscation in argument: {a_s}",
                "returncode": -1,
            })
        if re.search(r"%[A-Za-z_][A-Za-z0-9_]*%", a_s):
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Disallowed environment-variable smuggling in argument: {a_s}",
                "returncode": -1,
            })

    _CMD_BUILTINS = {
        "dir", "echo", "type", "set", "cls", "copy", "move",
        "mkdir", "md", "ren", "rename", "ver", "time", "date",
    }
    if command.lower() in _CMD_BUILTINS:
        args = ["/c", command] + args
        command = "cmd"

    if command.lower() in ("start-process", "saps", "start"):
        sp_err = _validate_start_process(" ".join(args))
        if sp_err:
            return json.dumps({
                "success": False,
                "result": None,
                "error": sp_err,
                "returncode": -1,
            })
        if command.lower() == "start":
            args = ["/c", "start", ""] + args
            command = "cmd"
        else:
            args = ["-NoProfile", "-Command", f"Start-Process {' '.join(args)}"]
            command = "powershell"

    # Shell wrappers can run arbitrary code; reject chained/destructive bodies
    # before the existing whitelist and flag validation runs.
    if command in ("powershell", "cmd"):
        for raw_arg in args:
            arg_str = str(raw_arg)
            if any(ch in arg_str for ch in _SHELL_INJECTION_CHARS):
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Disallowed shell metacharacter in command body: {arg_str}",
                    "returncode": -1,
                })
            if _DANGEROUS_SHELL_RE.search(arg_str):
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Disallowed command in shell body: {arg_str}",
                    "returncode": -1,
                })
            if re.search(r"\b(?:start-process|saps|start)\b", arg_str, re.IGNORECASE):
                sp_err = _validate_start_process(arg_str)
                if sp_err:
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": sp_err,
                        "returncode": -1,
                    })

    # Validate command is whitelisted
    if command not in ALLOWED_COMMANDS:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Command '{command}' is not in the whitelist. Allowed: {', '.join(sorted(ALLOWED_COMMANDS.keys()))}",
            "returncode": -1,
        })
    
    cmd_info = ALLOWED_COMMANDS[command]
    allowed_flags = cmd_info["flags"]
    args = args or []

    is_dev_cmd = command in ("git", "pytest", "python", "python3", "py")
    if is_dev_cmd:
        dev_err = _validate_dev_command(command, [str(a) for a in args])
        if dev_err:
            return json.dumps({
                "success": False,
                "result": None,
                "error": dev_err,
                "returncode": -1,
            })

    # Validate flags
    is_shell_wrapper = command in ("powershell", "cmd")
    for idx, arg in enumerate(args):
        arg_str = str(arg)
        # For powershell/cmd, validate leading switch flags (-Command/-c/-NoProfile or /c),
        # while allowing the script/command body that follows.
        if arg_str.startswith("-") or (command == "cmd" and arg_str.lower() == "/c"):
            if allowed_flags:
                flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags) or (
                    command == "powershell" and arg_str.lower() in ("-noprofile", "-executionpolicy")
                )
                if not flag_allowed:
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": f"Flag '{arg_str}' is not allowed for command '{command}'. Allowed: {', '.join(allowed_flags)}",
                        "returncode": -1,
                    })
        elif not is_shell_wrapper and allowed_flags:
            flag_allowed = any(arg_str.startswith(allowed) for allowed in allowed_flags)
            if not flag_allowed and idx == 0:
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Flag '{arg_str}' is not allowed for command '{command}'. Allowed: {', '.join(allowed_flags)}",
                    "returncode": -1,
                })

        # Block parent-directory path traversal; allow normal Windows drive paths (e.g. C:\...)
        if ".." in arg_str:
            return json.dumps({
                "success": False,
                "result": None,
                "error": f"Path traversal detected in argument: {arg_str}",
                "returncode": -1,
            })
        if not is_shell_wrapper and not is_dev_cmd and command != "explorer":
            if arg_str.startswith("/") or (":" in arg_str and not (len(arg_str) >= 2 and arg_str[0].isalpha() and arg_str[1] == ":")):
                return json.dumps({
                    "success": False,
                    "result": None,
                    "error": f"Path traversal detected in argument: {arg_str}",
                    "returncode": -1,
                })
    
    # Clamp timeout
    timeout = min(max(timeout, 1), 60)
    
    try:
        import os
        is_win_echo = sys.platform.startswith("win") and command == "echo"
        if is_win_echo:
            for arg in args:
                arg_s = str(arg)
                if any(ch in arg_s for ch in ("&", "|", ">", "<", ";", "`", "\n", "\r")):
                    return json.dumps({
                        "success": False,
                        "result": None,
                        "error": f"Disallowed shell metacharacter in echo argument: {arg_s}",
                        "returncode": -1,
                    })
            cmd_list = ["cmd", "/c", "echo"] + [str(a) for a in args]
        elif command == "pytest":
            cmd_list = [sys.executable, "-m", "pytest"] + [str(a) for a in args]
        elif command in ("python", "python3", "py"):
            cmd_list = [sys.executable] + [str(a) for a in args]
        else:
            cmd_list = [command] + [str(a) for a in args]
        safe_env = {
            k: os.environ[k]
            for k in (
                "PATH", "SYSTEMROOT", "WINDIR", "COMSPEC", "TEMP", "TMP",
                "USERPROFILE", "APPDATA", "LOCALAPPDATA", "ProgramFiles",
                "ProgramFiles(x86)", "ProgramData", "HOMEDRIVE", "HOMEPATH",
            )
            if k in os.environ
        }
        creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)

        proc = subprocess.run(
            cmd_list,
            capture_output=True,
            text=True,
            timeout=timeout,
            env=safe_env,
            creationflags=creationflags,
        )
        
        duration_ms = (time.perf_counter() - start) * 1000
        
        return json.dumps({
            "success": proc.returncode == 0,
            "result": proc.stdout,
            "error": proc.stderr if proc.stderr else None,
            "returncode": proc.returncode,
            "duration_ms": round(duration_ms, 1),
        })
    
    except subprocess.TimeoutExpired:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Command timed out after {timeout}s",
            "returncode": -1,
        })
    except FileNotFoundError:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"Command '{command}' not found on this system",
            "returncode": -2,
        })
    except Exception as e:
        return json.dumps({
            "success": False,
            "result": None,
            "error": f"{type(e).__name__}: {e}",
            "returncode": -3,
        })
