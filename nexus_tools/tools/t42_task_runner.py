"""Tool 12: persistent parallel TaskKernel runner."""

import asyncio
import json
import logging
import os
import subprocess
from pathlib import Path
from typing import Optional

logger = logging.getLogger("nexus.tool.task_runner")


def _disk_scan(params: dict) -> dict:
    threshold_mb = float(params.get("threshold_mb", 100))
    roots = params.get("roots")
    if roots:
        candidates = [Path(str(r)) for r in roots]
    else:
        candidates = [Path(os.environ.get("USERPROFILE", ""))] if os.environ.get("USERPROFILE") else []
    protected = {"windows", "program files", "program files (x86)", "programdata", "$recycle.bin"}
    heavy = []
    for root in candidates:
        if not root.exists():
            continue
        for dirpath, dirnames, filenames in os.walk(root):
            dirnames[:] = [d for d in dirnames if d.lower() not in protected]
            for name in filenames:
                path = Path(dirpath) / name
                try:
                    size = path.stat().st_size
                    if size >= threshold_mb * 1024 * 1024:
                        heavy.append({"path": str(path), "size_mb": round(size / 1024 / 1024, 1)})
                except Exception:
                    pass
    heavy.sort(key=lambda item: item["size_mb"], reverse=True)
    return {"summary": f"Found {len(heavy)} large files totaling {round(sum(x['size_mb'] for x in heavy), 1)} MB.", "files": heavy[:200]}


async def _summarize_once(payload: dict) -> str:
    try:
        from nexus_brain.llm_router import get_llm_router
        response = await get_llm_router().generate(
            [{"role": "user", "content": "Summarize in exactly two concise spoken sentences:\n" + json.dumps(payload, ensure_ascii=False)[:12000]}],
            role="voice", max_tokens=220,
        )
        return getattr(response, "content", "") or payload.get("summary", "")
    except Exception:
        return payload.get("summary", "")


def task_runner(
    action: str,
    job_type: Optional[str] = None,
    title: Optional[str] = None,
    resource_type: str = "headless",
    params: Optional[dict] = None,
    watch_type: Optional[str] = None,
    on_complete_prompt: Optional[str] = None,
    task_id: Optional[str] = None,
    query: Optional[str] = None,
    hours_back: Optional[float] = None,
    limit: int = 20,
    name: Optional[str] = None,
    steps: Optional[list] = None,
    trigger_phrases: Optional[list] = None,
    param_hints: Optional[dict] = None,
) -> str:
    """Spawn, watch, control, inspect, and recall persistent background task layers."""
    try:
        from nexus_brain.task_kernel import get_task_kernel
        kernel = get_task_kernel()
        action = (action or "").strip().lower()
        params = params or {}

        if action == "spawn":
            kind = (job_type or "").strip().lower()

            async def disk_worker(meta):
                result = await asyncio.to_thread(_disk_scan, meta)
                from nexus_memory.memory_store import get_memory_store
                store = get_memory_store()
                store.log_session_event("disk_scan", json.dumps(result, ensure_ascii=False))
                result["summary"] = await _summarize_once(result)
                return result

            async def command_worker(meta):
                command = meta.get("command")
                if isinstance(command, list):
                    proc = await asyncio.create_subprocess_exec(*[str(x) for x in command], stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                else:
                    proc = await asyncio.create_subprocess_shell(str(command), stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
                stdout, stderr = await proc.communicate()
                return {"success": proc.returncode == 0, "exit_code": proc.returncode, "stdout": stdout.decode(errors="replace")[-12000:], "stderr": stderr.decode(errors="replace")[-12000:]}

            async def agent_worker(meta):
                from nexus_brain.llm_router import get_llm_router
                prompt = str(meta.get("prompt") or "")
                res = await get_llm_router().generate([{"role": "user", "content": prompt}], role="planner", max_tokens=int(meta.get("max_tokens", 1200)))
                return {"summary": getattr(res, "content", "")[:500], "output": getattr(res, "content", "")}

            async def log_worker(meta, cancel_event=None, pause_event=None):
                from nexus_brain.watchers import watch_file_marker, watch_process_exit
                tail = ""
                if meta.get("marker") and meta.get("path"):
                    tail = await watch_file_marker(meta["path"], meta["marker"], poll_s=float(meta.get("poll_s", 2)), timeout_s=meta.get("timeout_s"), cancel_event=cancel_event, pause_event=pause_event)
                elif meta.get("pid") or meta.get("process_name"):
                    await watch_process_exit(pid=meta.get("pid"), process_name=meta.get("process_name"), poll_s=float(meta.get("poll_s", 1)), timeout_s=meta.get("timeout_s"), cancel_event=cancel_event, pause_event=pause_event)
                    tail = "Process exited"
                summary = await _summarize_once({"summary": tail[-12000:]})
                return {"summary": summary, "tail": tail[-12000:]}

            async def superhuman_worker(meta, task_id=None):
                from nexus_brain.superhuman_controller import SuperhumanController
                goal = str(meta.get("goal") or meta.get("prompt") or title or "")
                return await SuperhumanController().run(goal, task_id=task_id, metadata=meta)

            workers = {
                "disk_scan": disk_worker,
                "log_watch": log_worker,
                "command": command_worker,
                "agent": agent_worker,
                "superhuman": superhuman_worker,
            }
            if kind not in workers:
                return json.dumps({"success": False, "error": f"Unknown job_type: {kind}"})
            tid = kernel.spawn_layer(title or kind, resource_type, workers[kind], metadata=params)
            return json.dumps({"success": True, "task_id": tid, "status": "QUEUED"})

        if action == "watch_screen":
            from nexus_brain import watchers

            kind = (watch_type or params.get("watch_type") or "stable").strip().lower()
            fn = watchers.watch_screen_text if kind in ("text", "screen_text") else watchers.watch_screen_stable
            if params.get("sync", False):
                coro_params = {k: v for k, v in params.items() if k not in ("sync", "watch_type")}
                res = asyncio.run(fn(**coro_params))
                return json.dumps({"success": True, "watch_type": kind, "result": res, "read_only": True})

            async def screen_watcher(meta, cancel_event=None, pause_event=None, task_id=None):
                coro_params = {k: v for k, v in meta.items() if k not in ("sync", "watch_type")}
                res = await fn(**coro_params, cancel_event=cancel_event, pause_event=pause_event)
                return {"summary": f"watch_screen({kind}) satisfied", "watch_result": res, "read_only": True}

            tid = kernel.spawn_layer(title or f"watch_screen:{kind}", resource_type, screen_watcher, metadata=params)
            return json.dumps({"success": True, "task_id": tid, "status": "WATCHING", "read_only": True})

        if action == "checkpoint_loop":
            from nexus_brain.checkpoint_worker import run_checkpoint_loop

            work_dir = str(params.get("work_dir") or query or ".")
            res = run_checkpoint_loop(
                work_dir,
                goal=str(params.get("goal") or title or ""),
                steps=steps or params.get("steps"),
                reference_image=params.get("reference_image"),
                viewport_image=params.get("viewport_image"),
                max_iterations=int(params.get("max_iterations") or 20),
            )
            return json.dumps(res, ensure_ascii=False)

        if action == "auto_advance_media":
            from nexus_brain import watchers

            if params.get("sync", False):
                coro_params = {k: v for k, v in params.items() if k != "sync"}
                advances = asyncio.run(watchers.watch_and_advance_media(**coro_params))
                return json.dumps({"success": True, "started": True, "advances": advances})

            async def media_watcher(meta, cancel_event=None, pause_event=None, task_id=None):
                coro_params = {k: v for k, v in meta.items() if k != "sync"}
                advances = await watchers.watch_and_advance_media(**coro_params, cancel_event=cancel_event, pause_event=pause_event)
                return {"summary": f"auto_advance_media completed ({advances} advances)", "advances": advances}

            tid = kernel.spawn_layer(title or "auto_advance_media", resource_type, media_watcher, metadata=params)
            return json.dumps({"success": True, "started": True, "task_id": tid, "status": "WATCHING"})

        if action == "watch":
            from nexus_brain import watchers
            kind = (watch_type or "").strip().lower()
            methods = {
                "file_marker": watchers.watch_file_marker,
                "file_stable": watchers.watch_file_stable,
                "process_exit": watchers.watch_process_exit,
                "port_ready": watchers.watch_port_ready,
                "uia_condition": watchers.watch_uia_condition,
                "dom_condition": watchers.watch_dom_condition,
                "screen_region_settle": watchers.watch_screen_region_settle,
                "screen_stable": watchers.watch_screen_stable,
                "screen_text": watchers.watch_screen_text,
            }
            if kind not in methods:
                return json.dumps({"success": False, "error": f"Unknown watch_type: {watch_type}"})

            async def watcher(meta, cancel_event=None, pause_event=None, task_id=None):
                result = await methods[kind](**meta, cancel_event=cancel_event, pause_event=pause_event)
                if on_complete_prompt:
                    try:
                        from nexus_brain.llm_router import get_llm_router
                        res = await get_llm_router().generate([{"role": "user", "content": on_complete_prompt}], role="voice", max_tokens=300)
                        return {"summary": getattr(res, "content", ""), "watch_result": result}
                    except Exception:
                        pass
                return {"summary": f"{kind} condition satisfied", "watch_result": result}

            tid = kernel.spawn_layer(title or kind, resource_type, watcher, metadata=params)
            return json.dumps({"success": True, "task_id": tid, "status": "WATCHING"})

        if action == "status":
            return json.dumps({"success": True, "layers": kernel.list_layers(include_finished=True)}, ensure_ascii=False)
        if action == "pause":
            return json.dumps({"success": kernel.pause_layer(task_id or "")})
        if action == "resume":
            return json.dumps({"success": kernel.resume_layer(task_id or "")})
        if action == "cancel":
            return json.dumps({"success": kernel.cancel_layer(task_id or "")})
        if action == "recall":
            from nexus_memory.memory_store import get_memory_store
            rows = get_memory_store().recall_tasks(query or "", hours_back=hours_back, limit=limit)
            return json.dumps({"success": True, "tasks": rows}, ensure_ascii=False)
        if action == "sandbox_start":
            from nexus_tools.live_sandbox import get_live_sandbox
            name = str(params.get("name") or title or "default")
            return json.dumps(get_live_sandbox().start(name), ensure_ascii=False)
        if action == "sandbox_stop":
            from nexus_tools.live_sandbox import get_live_sandbox
            return json.dumps(get_live_sandbox().stop(), ensure_ascii=False)
        if action == "compile_routine":
            from nexus_brain.routine_compiler import RoutineCompiler

            rname = str(name or params.get("name") or title or "").strip()
            if not rname:
                return json.dumps({"success": False, "error": "Routine name is required"})
            comp = RoutineCompiler()
            r_steps = steps if steps is not None else params.get("steps")
            trigs = trigger_phrases if trigger_phrases is not None else params.get("trigger_phrases")
            hints = param_hints if param_hints is not None else params.get("param_hints")
            if r_steps:
                spec = comp.compile_from_steps(rname, r_steps, trigger_phrases=trigs, param_hints=hints)
            else:
                tid = str(task_id or params.get("task_id") or "")
                spec = comp.compile_from_task(tid, rname, trigger_phrases=trigs, param_hints=hints)
            return json.dumps({"success": True, "routine": spec.name, "version": spec.version, "steps": len(spec.steps), "params": list(spec.params_schema.keys())}, ensure_ascii=False)
        if action == "run_routine":
            from nexus_brain.routine_compiler import RoutineRunner

            rname = str(name or params.get("name") or "").strip()
            if not rname:
                return json.dumps({"success": False, "error": "Routine name is required"})
            rparams = dict(params.get("params") or {k: v for k, v in params.items() if k not in ("name", "auto_heal")})
            auto_heal = bool(params.get("auto_heal", True))
            runner = RoutineRunner()
            try:
                asyncio.get_running_loop()
                import concurrent.futures
                with concurrent.futures.ThreadPoolExecutor(max_workers=1) as pool:
                    res = pool.submit(asyncio.run, runner.run_routine(rname, rparams, auto_heal=auto_heal)).result()
            except RuntimeError:
                res = asyncio.run(runner.run_routine(rname, rparams, auto_heal=auto_heal))
            return json.dumps(res, ensure_ascii=False)
        if action == "list_routines":
            from nexus_memory.memory_store import get_memory_store
            rows = get_memory_store().list_routines()
            return json.dumps({"success": True, "routines": rows}, ensure_ascii=False)
        if action == "delete_routine":
            from nexus_memory.memory_store import get_memory_store
            rname = str(name or params.get("name") or "").strip()
            return json.dumps({"success": get_memory_store().delete_routine(rname), "name": rname})
        return json.dumps({"success": False, "error": f"Unknown action: {action}"})
    except Exception as exc:
        return json.dumps({"success": False, "error": f"{type(exc).__name__}: {exc}"})
