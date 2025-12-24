from __future__ import annotations

import os
import re
from datetime import datetime, timezone
from typing import Dict, Any, Optional

from .ryzenadj import get_current_config


CPU_SYSFS = "/sys/devices/system/cpu/cpu0/cpufreq"
AMDGPU_PM_INFO = "/sys/kernel/debug/dri/0/amdgpu_pm_info"


def _read_int(path: str) -> Optional[int]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return int(f.read().strip())
    except Exception:
        return None


def _read_text(path: str) -> Optional[str]:
    try:
        with open(path, "r", encoding="utf-8") as f:
            return f.read()
    except Exception:
        return None


def read_cpu_info() -> Dict[str, Any]:
    governor = None
    try:
        with open(os.path.join(CPU_SYSFS, "scaling_governor"), "r", encoding="utf-8") as f:
            governor = f.read().strip()
    except Exception:
        pass

    cur_khz = _read_int(os.path.join(CPU_SYSFS, "scaling_cur_freq"))
    min_khz = _read_int(os.path.join(CPU_SYSFS, "scaling_min_freq"))
    max_khz = _read_int(os.path.join(CPU_SYSFS, "scaling_max_freq"))

    def to_mhz(value: Optional[int]) -> Optional[float]:
        if value is None:
            return None
        return round(value / 1000.0, 1)

    return {
        "governor": governor,
        "cur_mhz": to_mhz(cur_khz),
        "min_mhz": to_mhz(min_khz),
        "max_mhz": to_mhz(max_khz),
    }


def parse_amdgpu_pm_info(text: str) -> Dict[str, Any]:
    data: Dict[str, Any] = {}
    for line in text.splitlines():
        line = line.strip()
        if not line:
            continue
        temp_match = re.search(r"Temperature:\s+([0-9.]+)\s*C", line)
        if temp_match:
            data["temp_c"] = float(temp_match.group(1))
            continue
        m = re.search(r"([0-9.]+)\s*MHz\s*\(([^)]+)\)", line)
        if m:
            value = float(m.group(1))
            label = m.group(2).strip().lower()
            data[label] = value
    return data


def read_gpu_info() -> Dict[str, Any]:
    raw = _read_text(AMDGPU_PM_INFO)
    if not raw:
        return {"available": False}
    parsed = parse_amdgpu_pm_info(raw)
    return {"available": True, "stats": parsed, "raw": raw}


def read_ryzenadj_info() -> Dict[str, Any]:
    config = get_current_config()
    return config.model_dump() if config else {}


def read_telemetry() -> Dict[str, Any]:
    return {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "ryzenadj": read_ryzenadj_info(),
        "cpu": read_cpu_info(),
        "gpu": read_gpu_info(),
    }

