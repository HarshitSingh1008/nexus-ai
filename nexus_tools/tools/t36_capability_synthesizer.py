"""
NEXUS AI v4.0 — Tool 36: Self-Healing Capability Synthesizer
Generates, validates, and hot-registers new Python tools whenever a capability is missing.
"""

import asyncio
import json
from typing import Optional
from langchain_core.tools import tool


@tool
def capability_synthesizer(
    task: str,
    failure_reason: str = "Missing built-in tool or capability for this task",
) -> str:
    """
    Self-heal by generating, validating, and registering a new Python tool for an unsupported task.

    Use this tool when: Existing tools cannot perform a requested task or fail due to a missing capability.

    Args:
        task: Clear description of the task/capability needed.
        failure_reason: Error or gap description explaining what is missing.

    Returns:
        JSON string with keys: success, result (including synthesized tool_name), error.
    """
    from nexus_tools.capability_synthesizer import get_capability_synthesizer
    from nexus_tools.registry import get_tool_registry

    synth = get_capability_synthesizer()
    registry = get_tool_registry()
    synth.set_registry(registry)
    tools_list = ", ".join(registry.list_tools())

    async def _run():
        return await synth.synthesize(
            task=task,
            failure_reason=failure_reason,
            tools_list=tools_list,
        )

    try:
        try:
            loop = asyncio.get_running_loop()
        except RuntimeError:
            loop = None

        if loop and loop.is_running():
            import concurrent.futures
            with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                res = pool.submit(lambda: asyncio.run(_run())).result(timeout=60)
        else:
            res = asyncio.run(_run())

        if res.success:
            return json.dumps({
                "success": True,
                "result": {
                    "tool_name": res.tool_name,
                    "registered": res.registered,
                    "path": str(res.tool_path) if res.tool_path else "",
                    "message": f"Synthesized and registered '{res.tool_name}'. You can now call it via run_specialized_tool(name='{res.tool_name}', args={{...}}).",
                },
                "error": None,
            })
        return json.dumps({
            "success": False,
            "result": None,
            "error": "; ".join(a.get("error", "") for a in res.attempts) or "Synthesis failed",
        })
    except Exception as e:
        return json.dumps({"success": False, "result": None, "error": str(e)})
