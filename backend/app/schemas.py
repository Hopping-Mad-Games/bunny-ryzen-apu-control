from __future__ import annotations

from typing import Optional, Dict, Any
from pydantic import BaseModel, Field


class RyzenAdjConfig(BaseModel):
    # Power limits
    stapm_limit_mw: Optional[int] = Field(default=None, ge=0)
    fast_limit_mw: Optional[int] = Field(default=None, ge=0)
    slow_limit_mw: Optional[int] = Field(default=None, ge=0)
    slow_time_s: Optional[int] = Field(default=None, ge=0)
    stapm_time_s: Optional[int] = Field(default=None, ge=0)

    # Temperature limits
    tctl_temp_c: Optional[int] = Field(default=None, ge=0)
    apu_skin_temp_c: Optional[int] = Field(default=None, ge=0)
    dgpu_skin_temp_c: Optional[int] = Field(default=None, ge=0)
    skin_temp_limit_mw: Optional[int] = Field(default=None, ge=0)

    # Current limits
    vrm_current_ma: Optional[int] = Field(default=None, ge=0)
    vrmsoc_current_ma: Optional[int] = Field(default=None, ge=0)
    vrmgfx_current_ma: Optional[int] = Field(default=None, ge=0)
    vrmcvip_current_ma: Optional[int] = Field(default=None, ge=0)
    vrmmax_current_ma: Optional[int] = Field(default=None, ge=0)
    vrmsocmax_current_ma: Optional[int] = Field(default=None, ge=0)
    vrmgfxmax_current_ma: Optional[int] = Field(default=None, ge=0)
    psi0_current_ma: Optional[int] = Field(default=None, ge=0)
    psi3cpu_current_ma: Optional[int] = Field(default=None, ge=0)
    psi0soc_current_ma: Optional[int] = Field(default=None, ge=0)
    psi3gfx_current_ma: Optional[int] = Field(default=None, ge=0)

    # Clocks
    max_socclk_mhz: Optional[int] = Field(default=None, ge=0)
    min_socclk_mhz: Optional[int] = Field(default=None, ge=0)
    max_fclk_mhz: Optional[int] = Field(default=None, ge=0)
    min_fclk_mhz: Optional[int] = Field(default=None, ge=0)
    max_vcn_mhz: Optional[int] = Field(default=None, ge=0)
    min_vcn_mhz: Optional[int] = Field(default=None, ge=0)
    max_lclk_mhz: Optional[int] = Field(default=None, ge=0)
    min_lclk_mhz: Optional[int] = Field(default=None, ge=0)
    max_gfxclk_mhz: Optional[int] = Field(default=None, ge=0)
    min_gfxclk_mhz: Optional[int] = Field(default=None, ge=0)
    gfx_clk_mhz: Optional[int] = Field(default=None, ge=0)

    # APU limits
    apu_slow_limit_mw: Optional[int] = Field(default=None, ge=0)

    # OC (Renoir and up)
    enable_oc: bool = False
    disable_oc: bool = False
    oc_clk_mhz: Optional[int] = Field(default=None, ge=0)
    oc_volt_vid: Optional[int] = Field(default=None, ge=0)
    set_coall: Optional[int] = Field(default=None)
    set_coper: Optional[int] = Field(default=None)
    set_cogfx: Optional[int] = Field(default=None)

    # Other
    prochot_deassertion_ramp: Optional[int] = Field(default=None, ge=0)

    # Hidden toggles
    power_saving: bool = False
    max_performance: bool = False

    # Output
    show_info: bool = True
    dump_table: bool = False


class ApplyRequest(BaseModel):
    config: RyzenAdjConfig
    dry_run: bool = False


class ProfileCreate(BaseModel):
    name: str = Field(min_length=1, max_length=128)
    config: RyzenAdjConfig


class ProfileUpdate(BaseModel):
    name: Optional[str] = Field(default=None, min_length=1, max_length=128)
    config: Optional[RyzenAdjConfig] = None


class ProfileOut(BaseModel):
    id: int
    name: str
    config: Dict[str, Any]
    created_at: str
    updated_at: str


class HealthOut(BaseModel):
    status: str


class StateOut(BaseModel):
    config: Optional[Dict[str, Any]] = None
    last_profile_id: Optional[int] = None
    last_applied: Optional[Dict[str, Any]] = None
    source: str


class StateUpdate(BaseModel):
    config: Optional[RyzenAdjConfig] = None
    last_profile_id: Optional[int] = None
