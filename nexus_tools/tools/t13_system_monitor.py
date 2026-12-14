"""
NEXUS AI v4.0 — Tool 13: System monitoring via psutil.
Hardware: Intel i3 7th Gen · 12GB RAM · Ollama + Groq API

Provides real-time system metrics: CPU, RAM, disk, network, and process info.
"""

import json
import logging
import os
import sys
import time
from pathlib import Path
from typing import List, Dict, Any

logger = logging.getLogger("nexus.tool.system_monitor")


def _get_startup_apps() -> List[Dict[str, Any]]:
    """Read Windows Run registry keys and Task Manager enabled state (OpenUltron pc_control)."""
    if sys.platform != "win32":
        return []
    import winreg

    out: List[Dict[str, Any]] = []
    run_keys = [
        ("HKCU", r"Software\Microsoft\Windows\CurrentVersion\Run"),
        ("HKLM", r"Software\Microsoft\Windows\CurrentVersion\Run"),
    ]
    approved_key = r"Software\Microsoft\Windows\CurrentVersion\Explorer\StartupApproved\Run"
    for scope, key in run_keys:
        hive = winreg.HKEY_CURRENT_USER if scope == "HKCU" else winreg.HKEY_LOCAL_MACHINE
        try:
            with winreg.OpenKey(hive, key) as k:
                idx = 0
                while True:
                    try:
                        name, _cmd, _ = winreg.EnumValue(k, idx)
                    except OSError:
                        break
                    idx += 1
                    enabled = True
                    try:
                        with winreg.OpenKey(hive, approved_key) as ak:
                            raw_val = winreg.QueryValueEx(ak, name)[0]
                            if isinstance(raw_val, (bytes, bytearray)) and raw_val:
                                enabled = raw_val[0] != 3
                    except OSError:
                        pass
                    out.append({"name": name, "enabled": enabled, "scope": scope})
        except OSError:
            pass
    return out


def _scan_dir_size_fast(path: Path, max_files: int = 25000) -> int:
    total = 0
    seen = 0
    try:
        for root, _dirs, files in os.walk(path):
            for f in files:
                seen += 1
                try:
                    total += os.path.getsize(os.path.join(root, f))
                except OSError:
                    pass
                if seen >= max_files:
                    return total
    except OSError:
        pass
    return total


def _get_disk_hogs() -> List[Dict[str, Any]]:
    """Return user & temp folders ranked by descending cleanable/large size."""
    home = Path.home()
    candidates = [
        ("Downloads", home / "Downloads"),
        ("User Temp (%TEMP%)", Path(os.environ.get("TEMP", ""))),
        ("Desktop", home / "Desktop"),
        ("Videos", home / "Videos"),
        ("Pictures", home / "Pictures"),
        ("Documents", home / "Documents"),
        ("Local App Cache", home / "AppData" / "Local" / "Temp"),
        ("npm/pip/uv Cache", home / "AppData" / "Local" / "pip" / "cache"),
        ("Windows Temp", Path(r"C:\Windows\Temp")),
    ]
    rows: List[Dict[str, Any]] = []
    for label, p in candidates:
        if not str(p) or not p.exists():
            continue
        b = _scan_dir_size_fast(p)
        rows.append(
            {
                "location": label,
                "path": str(p),
                "size_mb": round(b / (1024**2), 1),
                "size_gb": round(b / (1024**3), 2),
            }
        )
    rows.sort(key=lambda r: -r["size_mb"])
    return rows


def system_monitor(
    metric: str = "summary",
) -> str:
    """
    Get real-time system performance, startup apps, app usage, and disk storage hogs.
    
    Use this tool when: The user asks about CPU/RAM/disk usage, what takes the most storage,
    startup apps, temp file size, network connections, or today's app usage.
    
    Args:
        metric: Options:
                "summary" - Quick overview of key metrics (default)
                "all" - CPU, RAM, disk, network metrics
                "cpu" | "ram" | "disk" | "network" | "temperature" | "battery"
                "app_usage" - Per-app usage minutes on Windows (privacy-safe, no titles)
                "startup_apps" - Apps starting automatically with Windows
                "temp_files" - Count and MB of temp files older than 24h
                "disk_hogs" - Cleanable folders ranked largest-first in descending order
    
    Returns:
        JSON string with keys:
          - success (bool): Whether metrics were collected.
          - result (dict): The requested metrics.
          - error (str or null): Error message if failed.
    """
    time.perf_counter()
    
    try:
        import psutil
        
        metric_norm = (metric or "summary").strip().lower()
        if metric_norm in ("memory", "mem"):
            metric_norm = "ram"
        result = {}
        
        if metric_norm in ("all", "cpu", "summary"):
            cpu_percent = psutil.cpu_percent(interval=0.1, percpu=True)
            cpu_freq = psutil.cpu_freq()
            result["cpu"] = {
                "percent_per_core": cpu_percent,
                "percent_total": sum(cpu_percent) / len(cpu_percent) if cpu_percent else 0,
                "physical_cores": psutil.cpu_count(logical=False),
                "logical_cores": psutil.cpu_count(logical=True),
                "frequency_mhz": cpu_freq.current if cpu_freq else None,
                "load_avg_1min": psutil.getloadavg()[0] if hasattr(psutil, "getloadavg") else None,
            }
        
        if metric_norm in ("all", "ram", "summary"):
            mem = psutil.virtual_memory()
            swap = psutil.swap_memory()
            result["ram"] = {
                "total_gb": round(mem.total / (1024**3), 2),
                "available_gb": round(mem.available / (1024**3), 2),
                "used_gb": round(mem.used / (1024**3), 2),
                "percent_used": mem.percent,
                "swap_total_gb": round(swap.total / (1024**3), 2),
                "swap_used_gb": round(swap.used / (1024**3), 2),
                "swap_percent": swap.percent,
            }
        
        if metric_norm in ("all", "disk", "summary"):
            partitions = []
            for part in psutil.disk_partitions():
                try:
                    usage = psutil.disk_usage(part.mountpoint)
                    partitions.append({
                        "device": part.device,
                        "mountpoint": part.mountpoint,
                        "fstype": part.fstype,
                        "total_gb": round(usage.total / (1024**3), 2),
                        "used_gb": round(usage.used / (1024**3), 2),
                        "free_gb": round(usage.free / (1024**3), 2),
                        "percent_used": usage.percent,
                    })
                except (PermissionError, OSError):
                    continue
            result["disk"] = {
                "partitions": partitions,
                "io_counters": {
                    "read_mb": round(psutil.disk_io_counters().read_bytes / (1024**2), 1) if psutil.disk_io_counters() else 0,
                    "write_mb": round(psutil.disk_io_counters().write_bytes / (1024**2), 1) if psutil.disk_io_counters() else 0,
                } if psutil.disk_io_counters() else None,
            }
        
        if metric_norm in ("all", "network"):
            net = psutil.net_io_counters()
            connections = []
            for conn in psutil.net_connections(kind="inet")[:20]:
                try:
                    connections.append({
                        "fd": conn.fd,
                        "family": str(conn.family),
                        "type": str(conn.type),
                        "laddr": f"{conn.laddr.ip}:{conn.laddr.port}" if conn.laddr else "",
                        "raddr": f"{conn.raddr.ip}:{conn.raddr.port}" if conn.raddr else "",
                        "status": conn.status,
                        "pid": conn.pid,
                    })
                except Exception:
                    continue
            result["network"] = {
                "bytes_sent_mb": round(net.bytes_sent / (1024**2), 1),
                "bytes_recv_mb": round(net.bytes_recv / (1024**2), 1),
                "packets_sent": net.packets_sent,
                "packets_recv": net.packets_recv,
                "connections": connections[:10],
            }
        
        if metric_norm in ("app_usage", "apps", "usage"):
            from nexus_brain.app_tracker import usage

            return json.dumps({"success": True, "result": usage("today", 15), "error": None})

        if metric_norm in ("startup_apps", "startup"):
            return json.dumps({"success": True, "result": {"startup_apps": _get_startup_apps()}, "error": None})

        if metric_norm in ("temp_files", "temp"):
            cutoff = time.time() - 86400
            total = count = 0
            for td in (Path(os.environ.get("TEMP", "")), Path(r"C:\Windows\Temp")):
                if str(td) and td.exists():
                    for root, _dirs, files in os.walk(td):
                        for f in files:
                            try:
                                st = os.stat(os.path.join(root, f))
                                if st.st_mtime < cutoff:
                                    total += st.st_size
                                    count += 1
                            except OSError:
                                pass
            return json.dumps({
                "success": True,
                "result": {"old_temp_files": count, "reclaimable_mb": round(total / (1024**2), 1)},
                "error": None,
            })

        if metric_norm in ("disk_hogs", "storage_hogs", "cleanup_scan"):
            return json.dumps({"success": True, "result": {"top_folders_descending": _get_disk_hogs()}, "error": None})

        if metric_norm == "temperature":
            temps = {}
            try:
                for name, entries in psutil.sensors_temperatures().items():
                    temps[name] = [{"label": e.label, "current": e.current, "high": e.high, "critical": e.critical} for e in entries]
            except (AttributeError, PermissionError):
                temps = {"error": "Temperature sensors not available on this system"}
            result["temperature"] = temps
        
        if metric_norm in ("all", "battery"):
            bat_info: Dict[str, Any] = {"available": False, "percent": None, "power_plugged": None}
            try:
                bat = psutil.sensors_battery()
                if bat is not None:
                    secs = getattr(bat, "secsleft", None)
                    bat_info = {
                        "available": True,
                        "percent": round(float(bat.percent), 1),
                        "power_plugged": bool(bat.power_plugged) if bat.power_plugged is not None else None,
                        "secsleft_minutes": round(secs / 60) if isinstance(secs, (int, float)) and secs > 0 else None,
                    }
            except Exception:
                pass
            result["battery"] = bat_info

        if metric == "summary":
            # Only return key metrics
            result = {
                "cpu_percent": result.get("cpu", {}).get("percent_total", 0),
                "ram_percent": result.get("ram", {}).get("percent_used", 0),
                "ram_available_gb": result.get("ram", {}).get("available_gb", 0),
                "disk_usage": [{"mount": p["mountpoint"], "percent": p["percent_used"]} for p in result.get("disk", {}).get("partitions", [])],
            }
        
        return json.dumps({
            "success": True,
            "result": result,
            "error": None,
        })
    
    except ImportError:
        return json.dumps({
            "success": False, "result": None,
            "error": "psutil not installed. Install with: pip install psutil"
        })
    except Exception as e:
        logger.error(f"system_monitor error: {e}", exc_info=True)
        return json.dumps({
            "success": False, "result": None,
            "error": f"{type(e).__name__}: {e}"
        })