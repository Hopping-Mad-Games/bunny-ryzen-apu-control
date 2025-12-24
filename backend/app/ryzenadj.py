from __future__ import annotations

from typing import List, Dict, Any, Tuple
import math
import shlex
import subprocess

from .schemas import RyzenAdjConfig


OPTION_META: List[Dict[str, Any]] = [
    # Power limits
    {
        "key": "stapm_limit_mw",
        "label": "STAPM Limit",
        "unit": "mW",
        "flag": "--stapm-limit",
        "group": "Power",
        "description": "Sustained power limit for the package (long-term target).",
        "default_5600u": None,
        "estimate_5600u": 15000,
    },
    {
        "key": "fast_limit_mw",
        "label": "PPT Fast Limit",
        "unit": "mW",
        "flag": "--fast-limit",
        "group": "Power",
        "description": "Short-burst package power limit (fast PPT).",
        "default_5600u": None,
        "estimate_5600u": 20000,
    },
    {
        "key": "slow_limit_mw",
        "label": "PPT Slow Limit",
        "unit": "mW",
        "flag": "--slow-limit",
        "group": "Power",
        "description": "Sustained package power limit (slow PPT).",
        "default_5600u": None,
        "estimate_5600u": 15000,
    },
    {
        "key": "slow_time_s",
        "label": "Slow PPT Time",
        "unit": "s",
        "flag": "--slow-time",
        "group": "Power",
        "description": "Time window for slow PPT averaging.",
        "default_5600u": None,
        "estimate_5600u": 5,
    },
    {
        "key": "stapm_time_s",
        "label": "STAPM Time",
        "unit": "s",
        "flag": "--stapm-time",
        "group": "Power",
        "description": "Time window for STAPM averaging.",
        "default_5600u": None,
        "estimate_5600u": 28,
    },

    # Temperature limits
    {
        "key": "tctl_temp_c",
        "label": "Tctl Temp Limit",
        "unit": "°C",
        "flag": "--tctl-temp",
        "group": "Thermals",
        "description": "CPU temperature limit (Tctl).",
        "default_5600u": None,
        "estimate_5600u": 85,
    },
    {
        "key": "apu_skin_temp_c",
        "label": "APU Skin Temp Limit",
        "unit": "°C",
        "flag": "--apu-skin-temp",
        "group": "Thermals",
        "description": "Skin temperature limit reported by the APU sensor.",
        "default_5600u": None,
        "estimate_5600u": 80,
    },
    {
        "key": "dgpu_skin_temp_c",
        "label": "dGPU Skin Temp Limit",
        "unit": "°C",
        "flag": "--dgpu-skin-temp",
        "group": "Thermals",
        "description": "Skin temperature limit for discrete GPU sensors (if present).",
        "default_5600u": None,
        "estimate_5600u": 0,
    },
    {
        "key": "skin_temp_limit_mw",
        "label": "Skin Temp Power Limit",
        "unit": "mW",
        "flag": "--skin-temp-limit",
        "group": "Thermals",
        "description": "Power cap applied when skin temperature limit is reached.",
        "default_5600u": None,
        "estimate_5600u": 15000,
    },

    # Current limits
    {
        "key": "vrm_current_ma",
        "label": "VRM Current (VDD)",
        "unit": "mA",
        "flag": "--vrm-current",
        "group": "Currents",
        "description": "Current limit for CPU core VRM (VDD).",
        "default_5600u": None,
        "estimate_5600u": 25000,
    },
    {
        "key": "vrmsoc_current_ma",
        "label": "VRM Current (SoC)",
        "unit": "mA",
        "flag": "--vrmsoc-current",
        "group": "Currents",
        "description": "Current limit for SoC VRM.",
        "default_5600u": None,
        "estimate_5600u": 12000,
    },
    {
        "key": "vrmgfx_current_ma",
        "label": "VRM Current (GFX)",
        "unit": "mA",
        "flag": "--vrmgfx-current",
        "group": "Currents",
        "description": "Current limit for GFX VRM.",
        "default_5600u": None,
        "estimate_5600u": 12000,
    },
    {
        "key": "vrmcvip_current_ma",
        "label": "VRM Current (CVIP)",
        "unit": "mA",
        "flag": "--vrmcvip-current",
        "group": "Currents",
        "description": "Current limit for CVIP domain (if supported).",
        "default_5600u": None,
        "estimate_5600u": 8000,
    },
    {
        "key": "vrmmax_current_ma",
        "label": "VRM Max Current (VDD)",
        "unit": "mA",
        "flag": "--vrmmax-current",
        "group": "Currents",
        "description": "Peak current ceiling for CPU core VRM.",
        "default_5600u": None,
        "estimate_5600u": 30000,
    },
    {
        "key": "vrmsocmax_current_ma",
        "label": "VRM Max Current (SoC)",
        "unit": "mA",
        "flag": "--vrmsocmax-current",
        "group": "Currents",
        "description": "Peak current ceiling for SoC VRM.",
        "default_5600u": None,
        "estimate_5600u": 15000,
    },
    {
        "key": "vrmgfxmax_current_ma",
        "label": "VRM Max Current (GFX)",
        "unit": "mA",
        "flag": "--vrmgfxmax_current",
        "group": "Currents",
        "description": "Peak current ceiling for GFX VRM.",
        "default_5600u": None,
        "estimate_5600u": 15000,
    },
    {
        "key": "psi0_current_ma",
        "label": "PSI0 VDD Current",
        "unit": "mA",
        "flag": "--psi0-current",
        "group": "Currents",
        "description": "PSI0 current limit for CPU core rail.",
        "default_5600u": None,
        "estimate_5600u": 8000,
    },
    {
        "key": "psi3cpu_current_ma",
        "label": "PSI3 CPU Current",
        "unit": "mA",
        "flag": "--psi3cpu_current",
        "group": "Currents",
        "description": "PSI3 current limit for CPU core rail.",
        "default_5600u": None,
        "estimate_5600u": 8000,
    },
    {
        "key": "psi0soc_current_ma",
        "label": "PSI0 SoC Current",
        "unit": "mA",
        "flag": "--psi0soc-current",
        "group": "Currents",
        "description": "PSI0 current limit for SoC rail.",
        "default_5600u": None,
        "estimate_5600u": 6000,
    },
    {
        "key": "psi3gfx_current_ma",
        "label": "PSI3 GFX Current",
        "unit": "mA",
        "flag": "--psi3gfx_current",
        "group": "Currents",
        "description": "PSI3 current limit for GFX rail.",
        "default_5600u": None,
        "estimate_5600u": 6000,
    },

    # Clocks
    {
        "key": "max_socclk_mhz",
        "label": "Max SoC Clock",
        "unit": "MHz",
        "flag": "--max-socclk-frequency",
        "group": "Clocks",
        "description": "Upper limit for SoC clock.",
        "default_5600u": None,
        "estimate_5600u": 1800,
    },
    {
        "key": "min_socclk_mhz",
        "label": "Min SoC Clock",
        "unit": "MHz",
        "flag": "--min-socclk-frequency",
        "group": "Clocks",
        "description": "Lower limit for SoC clock.",
        "default_5600u": None,
        "estimate_5600u": 400,
    },
    {
        "key": "max_fclk_mhz",
        "label": "Max FCLK",
        "unit": "MHz",
        "flag": "--max-fclk-frequency",
        "group": "Clocks",
        "description": "Upper limit for fabric clock.",
        "default_5600u": None,
        "estimate_5600u": 1600,
    },
    {
        "key": "min_fclk_mhz",
        "label": "Min FCLK",
        "unit": "MHz",
        "flag": "--min-fclk-frequency",
        "group": "Clocks",
        "description": "Lower limit for fabric clock.",
        "default_5600u": None,
        "estimate_5600u": 400,
    },
    {
        "key": "max_vcn_mhz",
        "label": "Max VCN",
        "unit": "MHz",
        "flag": "--max-vcn",
        "group": "Clocks",
        "description": "Upper limit for VCN clock.",
        "default_5600u": None,
        "estimate_5600u": 1200,
    },
    {
        "key": "min_vcn_mhz",
        "label": "Min VCN",
        "unit": "MHz",
        "flag": "--min-vcn",
        "group": "Clocks",
        "description": "Lower limit for VCN clock.",
        "default_5600u": None,
        "estimate_5600u": 300,
    },
    {
        "key": "max_lclk_mhz",
        "label": "Max LCLK",
        "unit": "MHz",
        "flag": "--max-lclk",
        "group": "Clocks",
        "description": "Upper limit for LCLK.",
        "default_5600u": None,
        "estimate_5600u": 1600,
    },
    {
        "key": "min_lclk_mhz",
        "label": "Min LCLK",
        "unit": "MHz",
        "flag": "--min-lclk",
        "group": "Clocks",
        "description": "Lower limit for LCLK.",
        "default_5600u": None,
        "estimate_5600u": 300,
    },
    {
        "key": "max_gfxclk_mhz",
        "label": "Max GFX Clock",
        "unit": "MHz",
        "flag": "--max-gfxclk",
        "group": "Clocks",
        "description": "Upper limit for iGPU clock.",
        "default_5600u": None,
        "estimate_5600u": 1800,
    },
    {
        "key": "min_gfxclk_mhz",
        "label": "Min GFX Clock",
        "unit": "MHz",
        "flag": "--min-gfxclk",
        "group": "Clocks",
        "description": "Lower limit for iGPU clock.",
        "default_5600u": None,
        "estimate_5600u": 200,
    },
    {
        "key": "gfx_clk_mhz",
        "label": "Forced GFX Clock",
        "unit": "MHz",
        "flag": "--gfx-clk",
        "group": "Clocks",
        "description": "Force a specific iGPU clock.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },

    # APU
    {
        "key": "apu_slow_limit_mw",
        "label": "APU PPT Slow Limit",
        "unit": "mW",
        "flag": "--apu-slow-limit",
        "group": "APU",
        "description": "APU-specific sustained PPT limit.",
        "default_5600u": None,
        "estimate_5600u": 15000,
    },

    # OC
    {
        "key": "enable_oc",
        "label": "Enable OC",
        "unit": None,
        "flag": "--enable-oc",
        "group": "OC",
        "type": "bool",
        "description": "Enable OC controls (if supported by the SMU).",
        "default_5600u": None,
        "estimate_5600u": False,
    },
    {
        "key": "disable_oc",
        "label": "Disable OC",
        "unit": None,
        "flag": "--disable-oc",
        "group": "OC",
        "type": "bool",
        "description": "Disable OC controls (if supported by the SMU).",
        "default_5600u": None,
        "estimate_5600u": False,
    },
    {
        "key": "oc_clk_mhz",
        "label": "Forced Core Clock",
        "unit": "MHz",
        "flag": "--oc-clk",
        "group": "OC",
        "description": "Force a specific CPU core clock.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },
    {
        "key": "oc_volt_vid",
        "label": "Forced Core VID",
        "unit": "VID",
        "flag": "--oc-volt",
        "group": "OC",
        "description": "Force a specific CPU VID.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },
    {
        "key": "set_coall",
        "label": "Curve Optimizer (All Core)",
        "unit": None,
        "flag": "--set-coall",
        "group": "OC",
        "description": "Apply curve optimizer offset to all cores.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },
    {
        "key": "set_coper",
        "label": "Curve Optimizer (Per Core)",
        "unit": None,
        "flag": "--set-coper",
        "group": "OC",
        "description": "Apply curve optimizer offsets per core.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },
    {
        "key": "set_cogfx",
        "label": "Curve Optimizer (iGPU)",
        "unit": None,
        "flag": "--set-cogfx",
        "group": "OC",
        "description": "Apply curve optimizer offset to the iGPU.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },

    # Other
    {
        "key": "prochot_deassertion_ramp",
        "label": "Prochot Deassertion Ramp",
        "unit": None,
        "flag": "--prochot-deassertion-ramp",
        "group": "Other",
        "description": "Delay/ramp behavior after PROCHOT deassertion.",
        "default_5600u": None,
        "estimate_5600u": 0,
    },

    # Hidden toggles
    {
        "key": "power_saving",
        "label": "Power Saving",
        "unit": None,
        "flag": "--power-saving",
        "group": "Hidden",
        "type": "bool",
        "description": "Enable SMU power saving preset.",
        "default_5600u": None,
        "estimate_5600u": False,
    },
    {
        "key": "max_performance",
        "label": "Max Performance",
        "unit": None,
        "flag": "--max-performance",
        "group": "Hidden",
        "type": "bool",
        "description": "Enable SMU maximum performance preset.",
        "default_5600u": None,
        "estimate_5600u": False,
    },

    # Output
    {
        "key": "show_info",
        "label": "Show Info",
        "unit": None,
        "flag": "-i",
        "group": "Output",
        "type": "bool",
        "description": "Include ryzenadj info output with the apply run.",
        "default_5600u": None,
        "estimate_5600u": True,
    },
    {
        "key": "dump_table",
        "label": "Dump Table",
        "unit": None,
        "flag": "--dump-table",
        "group": "Output",
        "type": "bool",
        "description": "Dump SMU table output (if supported).",
        "default_5600u": None,
        "estimate_5600u": False,
    },
]


FLAG_MAP: Dict[str, str] = {item["key"]: item["flag"] for item in OPTION_META}

REJECT_TOKEN_TO_KEY: Dict[str, str] = {
    "set_oc_clk": "oc_clk_mhz",
    "set_oc_volt": "oc_volt_vid",
    "set_enable_oc": "enable_oc",
    "set_disable_oc": "disable_oc",
    "set_coall": "set_coall",
    "set_coper": "set_coper",
    "set_cogfx": "set_cogfx",
    "set_gfx_clk": "gfx_clk_mhz",
}

INFO_PARAM_MAP: Dict[str, Dict[str, str]] = {
    "stapm-limit": {"key": "stapm_limit_mw", "scale": "mw"},
    "fast-limit": {"key": "fast_limit_mw", "scale": "mw"},
    "slow-limit": {"key": "slow_limit_mw", "scale": "mw"},
    "stapm-time": {"key": "stapm_time_s", "scale": "int"},
    "slow-time": {"key": "slow_time_s", "scale": "int"},
    "apu-slow-limit": {"key": "apu_slow_limit_mw", "scale": "mw"},
    "vrm-current": {"key": "vrm_current_ma", "scale": "ma"},
    "vrmsoc-current": {"key": "vrmsoc_current_ma", "scale": "ma"},
    "vrmmax-current": {"key": "vrmmax_current_ma", "scale": "ma"},
    "vrmsocmax-current": {"key": "vrmsocmax_current_ma", "scale": "ma"},
    "tctl-temp": {"key": "tctl_temp_c", "scale": "int"},
    "apu-skin-temp": {"key": "apu_skin_temp_c", "scale": "int"},
    "dgpu-skin-temp": {"key": "dgpu_skin_temp_c", "scale": "int"},
}


def build_command(config: RyzenAdjConfig, unsupported_keys: set[str] | None = None) -> List[str]:
    if config.enable_oc and config.disable_oc:
        raise ValueError("enable_oc and disable_oc cannot both be true")

    unsupported = unsupported_keys or set()
    cmd = ["ryzenadj"]
    data = config.model_dump()
    for key, value in data.items():
        if key in unsupported:
            continue
        if value is None:
            continue
        if isinstance(value, bool):
            if value:
                cmd.append(FLAG_MAP[key])
            continue
        cmd.extend([FLAG_MAP[key], str(value)])
    return cmd


def run_ryzenadj(config: RyzenAdjConfig, unsupported_keys: set[str] | None = None) -> Tuple[int, str, str, List[str]]:
    cmd = build_command(config, unsupported_keys)
    proc = subprocess.run(cmd, capture_output=True, text=True)
    return proc.returncode, proc.stdout, proc.stderr, cmd


def command_preview(config: RyzenAdjConfig, unsupported_keys: set[str] | None = None) -> str:
    cmd = build_command(config, unsupported_keys)
    return " ".join(shlex.quote(c) for c in cmd)


def parse_apply_warnings(stdout: str, stderr: str) -> Tuple[list[str], set[str]]:
    warnings: list[str] = []
    rejected: set[str] = set()
    combined = "\n".join([stdout or "", stderr or ""])
    for line in combined.splitlines():
        line = line.strip()
        if not line:
            continue
        if "rejected by SMU" in line:
            warnings.append(line)
            token = line.split()[0]
            key = REJECT_TOKEN_TO_KEY.get(token)
            if key:
                rejected.add(key)
    return warnings, rejected


def apply_rejections(config_dict: Dict[str, Any], rejected: set[str]) -> Dict[str, Any]:
    sanitized = dict(config_dict)
    for key in rejected:
        if isinstance(sanitized.get(key), bool):
            sanitized[key] = False
        else:
            sanitized[key] = None
    return sanitized


def _parse_info_output(text: str) -> Dict[str, int]:
    values: Dict[str, int] = {}
    for line in text.splitlines():
        if not line.startswith("|"):
            continue
        parts = [p.strip() for p in line.strip("|").split("|")]
        if len(parts) < 3:
            continue
        _name, value_str, param = parts[0], parts[1], parts[2]
        param = param.strip()
        if not param or "/" in param:
            continue
        mapping = INFO_PARAM_MAP.get(param)
        if not mapping:
            continue
        try:
            raw = float(value_str)
        except ValueError:
            continue
        if not math.isfinite(raw):
            continue
        scale = mapping["scale"]
        if scale == "mw":
            value = int(round(raw * 1000))
        elif scale == "ma":
            value = int(round(raw * 1000))
        else:
            value = int(round(raw))
        values[mapping["key"]] = value
    return values


def get_current_config() -> RyzenAdjConfig | None:
    proc = subprocess.run(["ryzenadj", "-i"], capture_output=True, text=True)
    if proc.returncode != 0:
        return None
    values = _parse_info_output(proc.stdout)
    if not values:
        return None
    return RyzenAdjConfig(**values)
