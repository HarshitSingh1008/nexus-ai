"""
NEXUS AI — Hardware Auto-Profiler & Diagnostics (OpenJarvis pattern).
Detects CPU, system RAM, GPU/VRAM, Ollama/llama.cpp availability, installed models,
and audio I/O devices, then recommends local Q4 quantizations suited to hardware.
"""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
import logging
import os
from pathlib import Path
import platform
import shutil
import subprocess
from typing import Any, Dict, List, Optional

import httpx

from nexus_config.runtime_spec import (
    NexusRuntimeSpec,
    describe_primitives,
    load_runtime_spec,
    render_runtime_toml,
    resolve_toml_path,
)

logger = logging.getLogger("nexus.hardware")


@dataclass(slots=True)
class GpuInfo:
    vendor: str = ""
    name: str = ""
    vram_gb: float = 0.0
    compute_capability: str = ""
    count: int = 0


@dataclass(slots=True)
class HardwareInfo:
    platform: str = ""
    cpu_brand: str = ""
    cpu_count: int = 1
    ram_gb: float = 0.0
    available_ram_gb: float = 0.0
    gpu: Optional[GpuInfo] = None


@dataclass(slots=True)
class HardwareRecommendation:
    tier: str
    engine: str
    fast_model: str
    deep_model: str
    vision_model: str
    stt_model: str
    quantization: str
    notes: str


@dataclass(slots=True)
class EngineProbe:
    name: str
    url: str
    healthy: bool = False
    models: List[str] = field(default_factory=list)
    error: str = ""


@dataclass(slots=True)
class AudioDeviceSummary:
    available: bool = False
    input_devices: List[str] = field(default_factory=list)
    output_devices: List[str] = field(default_factory=list)
    default_input: str = ""
    default_output: str = ""
    error: str = ""


@dataclass(slots=True)
class CheckResult:
    name: str
    status: str  # "ok" | "warn" | "fail" | "info"
    summary: str
    details: str = ""


@dataclass(slots=True)
class DoctorReport:
    hardware: HardwareInfo
    recommendation: HardwareRecommendation
    engines: Dict[str, EngineProbe]
    audio: AudioDeviceSummary
    config_path: str
    config_valid: bool
    config_error: str
    primitives: Dict[str, Dict[str, Any]]
    checks: List[CheckResult]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "hardware": {
                "platform": self.hardware.platform,
                "cpu_brand": self.hardware.cpu_brand,
                "cpu_count": self.hardware.cpu_count,
                "ram_gb": self.hardware.ram_gb,
                "available_ram_gb": self.hardware.available_ram_gb,
                "gpu": asdict(self.hardware.gpu) if self.hardware.gpu else None,
            },
            "recommendation": asdict(self.recommendation),
            "engines": {k: asdict(v) for k, v in self.engines.items()},
            "audio": asdict(self.audio),
            "config_path": self.config_path,
            "config_valid": self.config_valid,
            "config_error": self.config_error,
            "primitives": self.primitives,
            "checks": [asdict(c) for c in self.checks],
        }


def _run_cmd(cmd: List[str], timeout: float = 5.0) -> str:
    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            timeout=timeout,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0),
        )
        return proc.stdout.strip()
    except (FileNotFoundError, subprocess.TimeoutExpired, OSError):
        return ""


def _detect_cpu_brand() -> str:
    sys_name = platform.system()
    if sys_name == "Windows":
        brand = platform.processor().strip()
        if not brand:
            raw = _run_cmd(["wmic", "cpu", "get", "name"])
            lines = [ln.strip() for ln in raw.splitlines() if ln.strip() and ln.strip().lower() != "name"]
            if lines:
                return lines[0]
        return brand or os.environ.get("PROCESSOR_IDENTIFIER", "x86_64 CPU")
    if sys_name == "Darwin":
        return _run_cmd(["sysctl", "-n", "machdep.cpu.brand_string"]) or platform.machine()
    try:
        for line in Path("/proc/cpuinfo").read_text(encoding="utf-8", errors="ignore").splitlines():
            if "model name" in line:
                return line.split(":", 1)[1].strip()
    except OSError:
        pass
    return platform.processor() or platform.machine() or "CPU"


def _detect_ram_gb() -> tuple[float, float]:
    try:
        import psutil

        vm = psutil.virtual_memory()
        return round(vm.total / (1024**3), 1), round(vm.available / (1024**3), 1)
    except Exception:
        pass
    return 0.0, 0.0


def _detect_nvidia_gpu() -> Optional[GpuInfo]:
    if not shutil.which("nvidia-smi"):
        return None
    raw = _run_cmd(
        ["nvidia-smi", "--query-gpu=name,memory.total,count,compute_cap", "--format=csv,noheader,nounits"]
    )
    if not raw:
        return None
    try:
        parts = [p.strip() for p in raw.splitlines()[0].split(",")]
        name = parts[0]
        vram_mb = float(parts[1])
        count = int(parts[2]) if len(parts) > 2 else 1
        cap = parts[3] if len(parts) > 3 else ""
        return GpuInfo(
            vendor="nvidia",
            name=name,
            vram_gb=round(vram_mb / 1024.0, 1),
            compute_capability=cap,
            count=max(count, 1),
        )
    except (IndexError, ValueError):
        return None


def _detect_amd_gpu() -> Optional[GpuInfo]:
    if not shutil.which("rocm-smi"):
        return None
    raw = _run_cmd(["rocm-smi", "--showproductname"])
    if not raw:
        return None
    return GpuInfo(vendor="amd", name=raw.splitlines()[0], vram_gb=0.0, count=1)


def detect_hardware() -> HardwareInfo:
    """Auto-detect CPU, system RAM, and GPU/VRAM with graceful fallbacks."""
    total_gb, avail_gb = _detect_ram_gb()
    gpu = _detect_nvidia_gpu() or _detect_amd_gpu()
    return HardwareInfo(
        platform=platform.system().lower(),
        cpu_brand=_detect_cpu_brand(),
        cpu_count=os.cpu_count() or 1,
        ram_gb=total_gb,
        available_ram_gb=avail_gb,
        gpu=gpu,
    )


def recommend_profile(hw: HardwareInfo) -> HardwareRecommendation:
    """
    Recommend local models and quantization matching hardware constraints.
    Explicitly handles 4 GB VRAM laptops (e.g. GTX 1650 Ti) and 12 GB CPU-only machines.
    """
    gpu = hw.gpu
    if gpu is not None and gpu.vram_gb >= 8.0:
        return HardwareRecommendation(
            tier=f"gpu_{int(gpu.vram_gb)}gb",
            engine="ollama",
            fast_model="qwen3.5:4b",
            deep_model="qwen3.5:9b",
            vision_model="qwen2.5vl:7b",
            stt_model="small.en",
            quantization="Q4_K_M (GPU offload)",
            notes=f"Detected {gpu.name} ({gpu.vram_gb} GB VRAM); full GPU offload recommended.",
        )

    if gpu is not None and gpu.vram_gb >= 3.5:
        return HardwareRecommendation(
            tier="gpu_4gb_vram",
            engine="ollama",
            fast_model="qwen3.5:2b",
            deep_model="qwen3.5:4b",
            vision_model="qwen2.5vl:3b",
            stt_model="small.en",
            quantization="Q4_K_M (4 GB VRAM budget)",
            notes=(
                f"Detected {gpu.name} ({gpu.vram_gb} GB VRAM); use 2B fast + 3B/4B Q4_K_M "
                "deep models to stay safely under 4 GB VRAM."
            ),
        )

    if hw.ram_gb >= 10.0:
        return HardwareRecommendation(
            tier="cpu_12gb",
            engine="ollama",
            fast_model="qwen3.5:2b",
            deep_model="qwen3.5:4b",
            vision_model="moondream:1.8b",
            stt_model="base.en",
            quantization="Q4_K_M / Q4_0 (CPU INT8/AVX)",
            notes=(
                f"CPU-only runtime ({hw.ram_gb:.1f} GB RAM); use qwen3.5:2b fast lane, "
                "base.en CPU INT8 STT, and lazy model loading."
            ),
        )

    return HardwareRecommendation(
        tier="cpu_low_ram",
        engine="llamacpp",
        fast_model="qwen2.5:1.5b-instruct-q4_K_M",
        deep_model="qwen3.5:2b",
        vision_model="moondream:1.8b",
        stt_model="tiny.en",
        quantization="Q4_K_M / Q3_K_M (low-RAM)",
        notes=f"Low-RAM system ({hw.ram_gb:.1f} GB); keep model footprint <1.5 GB and enable tiny.en STT.",
    )


def probe_engine(name: str, url: str, *, timeout: float = 1.5) -> EngineProbe:
    """Check whether Ollama or llama.cpp endpoint responds locally."""
    endpoint = f"{url.rstrip('/')}/api/tags" if name == "ollama" else f"{url.rstrip('/')}/v1/models"
    try:
        resp = httpx.get(endpoint, timeout=timeout)
        if resp.status_code >= 400:
            return EngineProbe(name=name, url=url, healthy=False, error=f"HTTP {resp.status_code}")
        data = resp.json()
        models: List[str] = []
        if name == "ollama":
            models = [m.get("name", "") for m in data.get("models", []) if m.get("name")]
        else:
            models = [m.get("id", "") for m in data.get("data", []) if m.get("id")]
        return EngineProbe(name=name, url=url, healthy=True, models=models)
    except Exception as exc:
        return EngineProbe(name=name, url=url, healthy=False, error=str(exc))


def detect_audio_devices() -> AudioDeviceSummary:
    """Inspect system microphones and speakers safely."""
    try:
        import sounddevice as sd

        devices = sd.query_devices()
        inputs: List[str] = []
        outputs: List[str] = []
        for dev in devices:
            name = str(dev.get("name", "")).strip()
            if not name:
                continue
            if int(dev.get("max_input_channels", 0)) > 0 and name not in inputs:
                inputs.append(name)
            if int(dev.get("max_output_channels", 0)) > 0 and name not in outputs:
                outputs.append(name)

        default_in = ""
        default_out = ""
        try:
            in_idx, out_idx = sd.default.device
            if isinstance(in_idx, int) and 0 <= in_idx < len(devices):
                default_in = str(devices[in_idx].get("name", ""))
            if isinstance(out_idx, int) and 0 <= out_idx < len(devices):
                default_out = str(devices[out_idx].get("name", ""))
        except Exception:
            pass

        return AudioDeviceSummary(
            available=bool(inputs or outputs),
            input_devices=inputs,
            output_devices=outputs,
            default_input=default_in,
            default_output=default_out,
        )
    except Exception as exc:
        return AudioDeviceSummary(available=False, error=str(exc))


def run_doctor_report(
    *,
    config_path: Optional[Path] = None,
    probe_local_engines: bool = True,
) -> DoctorReport:
    """Collect hardware, backend, config, and audio diagnostics."""
    hw = detect_hardware()
    rec = recommend_profile(hw)

    resolved_path = resolve_toml_path(config_path)
    config_valid = True
    config_error = ""
    try:
        spec = load_runtime_spec(resolved_path)
    except Exception as exc:
        spec = NexusRuntimeSpec()
        config_valid = False
        config_error = str(exc)

    engines: Dict[str, EngineProbe] = {}
    if probe_local_engines:
        engines["ollama"] = probe_engine("ollama", spec.engine.ollama_url)
        engines["llamacpp"] = probe_engine("llamacpp", spec.engine.llamacpp_url)
    else:
        engines["ollama"] = EngineProbe(name="ollama", url=spec.engine.ollama_url)
        engines["llamacpp"] = EngineProbe(name="llamacpp", url=spec.engine.llamacpp_url)

    audio = detect_audio_devices()
    checks: List[CheckResult] = [
        CheckResult(
            name="Runtime Spec (nexus.toml)",
            status="ok" if config_valid else "fail",
            summary=str(resolved_path) if resolved_path else "Using built-in defaults",
            details=config_error,
        ),
        CheckResult(
            name="CPU & Memory",
            status="ok" if hw.ram_gb == 0.0 or hw.ram_gb >= 8.0 else "warn",
            summary=f"{hw.cpu_brand} | {hw.cpu_count} cores | {hw.ram_gb:.1f} GB RAM ({hw.available_ram_gb:.1f} GB free)",
        ),
        CheckResult(
            name="GPU / VRAM",
            status="ok" if hw.gpu else "info",
            summary=(
                f"{hw.gpu.name} ({hw.gpu.vram_gb:.1f} GB VRAM)"
                if hw.gpu
                else "CPU-only mode (no discrete GPU detected)"
            ),
        ),
    ]

    ollama_probe = engines["ollama"]
    checks.append(
        CheckResult(
            name="Ollama Backend",
            status="ok" if ollama_probe.healthy else "warn",
            summary=(
                f"Reachable ({len(ollama_probe.models)} model(s): {', '.join(ollama_probe.models[:4]) or 'none pulled'})"
                if ollama_probe.healthy
                else f"Not reachable at {ollama_probe.url}"
            ),
            details="" if ollama_probe.healthy else ollama_probe.error,
        )
    )

    checks.append(
        CheckResult(
            name="Audio Devices (Mic / Speaker)",
            status="ok" if (audio.input_devices and audio.output_devices) else "warn",
            summary=(
                f"{len(audio.input_devices)} mic(s), {len(audio.output_devices)} speaker(s)"
                if audio.available
                else "No active PortAudio devices detected"
            ),
            details=audio.error,
        )
    )

    checks.append(
        CheckResult(
            name="Privacy & Security",
            status="ok",
            summary=(
                f"local_first={spec.privacy.local_first}, "
                f"scrub_secrets={spec.privacy.scrub_secrets_before_cloud}, "
                f"vision_gate={spec.privacy.vision_privacy_gate}"
            ),
        )
    )

    return DoctorReport(
        hardware=hw,
        recommendation=rec,
        engines=engines,
        audio=audio,
        config_path=str(resolved_path) if resolved_path else "(defaults)",
        config_valid=config_valid,
        config_error=config_error,
        primitives=describe_primitives(spec),
        checks=checks,
    )


def format_doctor_report(report: DoctorReport) -> str:
    """Format a human-readable diagnostic report for `nexus doctor`."""
    tag_map = {"ok": "[OK]  ", "warn": "[WARN]", "fail": "[FAIL]", "info": "[INFO]"}
    lines = [
        "NEXUS AI System Doctor",
        "=" * 60,
    ]
    for chk in report.checks:
        tag = tag_map.get(chk.status, "[INFO]")
        lines.append(f"{tag} {chk.name}: {chk.summary}")
        if chk.details:
            lines.append(f"       -> {chk.details}")

    rec = report.recommendation
    lines.extend(
        [
            "",
            "Recommended Quantization Profile:",
            f"  Tier:         {rec.tier} ({rec.quantization})",
            f"  Engine:       {rec.engine}",
            f"  Fast Model:   {rec.fast_model}",
            f"  Deep Model:   {rec.deep_model}",
            f"  Vision Model: {rec.vision_model}",
            f"  STT Model:    {rec.stt_model}",
            f"  Note:         {rec.notes}",
            "",
            "5-Primitive Architecture: " + ", ".join(report.primitives.keys()),
        ]
    )
    return "\n".join(lines)


def build_recommended_spec(hw: Optional[HardwareInfo] = None, *, engine_override: Optional[str] = None) -> NexusRuntimeSpec:
    """Create a NexusRuntimeSpec tuned for detected hardware."""
    info = hw or detect_hardware()
    rec = recommend_profile(info)
    spec = NexusRuntimeSpec()
    spec.engine.default = engine_override or rec.engine  # type: ignore[assignment]
    spec.intelligence.fast_model = rec.fast_model
    spec.intelligence.deep_model = rec.deep_model
    spec.intelligence.vision_model = rec.vision_model
    spec.tools_and_memory.audio.stt_model = rec.stt_model
    return spec


def write_initial_config(
    output_path: Optional[Path] = None,
    *,
    force: bool = False,
    engine_override: Optional[str] = None,
) -> Path:
    """Detect hardware and write a validated nexus.toml config file."""
    target = output_path or (Path.cwd() / "nexus.toml")
    target = Path(target).expanduser()
    if target.exists() and not force:
        raise FileExistsError(f"{target} already exists (pass --force to overwrite)")

    hw = detect_hardware()
    spec = build_recommended_spec(hw, engine_override=engine_override)
    rec = recommend_profile(hw)
    hw_comment = (
        f"Hardware: {hw.cpu_brand} ({hw.cpu_count} cores, {hw.ram_gb:.1f} GB RAM)\n"
        f"GPU: {hw.gpu.name + ' (' + str(hw.gpu.vram_gb) + ' GB VRAM)' if hw.gpu else 'CPU-only'}\n"
        f"Profile: {rec.tier} ({rec.quantization})"
    )
    toml_text = render_runtime_toml(spec, hardware_comment=hw_comment)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(toml_text, encoding="utf-8")
    return target
