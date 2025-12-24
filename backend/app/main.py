from __future__ import annotations

import json
import sqlite3
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .schemas import ApplyRequest, ProfileCreate, ProfileOut, ProfileUpdate, HealthOut, RyzenAdjConfig, StateOut, StateUpdate
from .storage import (
    init_db,
    list_profiles,
    get_profile,
    create_profile,
    update_profile,
    delete_profile,
    deserialize_profile,
    get_state,
    set_state,
)
from .ryzenadj import (
    OPTION_META,
    run_ryzenadj,
    command_preview,
    get_current_config,
    parse_apply_warnings,
    apply_rejections,
)
from .telemetry import read_telemetry


def _is_empty_config(config: dict | None) -> bool:
    if not config:
        return True
    defaults = {
        "enable_oc": False,
        "disable_oc": False,
        "power_saving": False,
        "max_performance": False,
        "show_info": True,
        "dump_table": False,
    }
    for key, value in config.items():
        if isinstance(value, bool):
            if key in defaults and value != defaults[key]:
                return False
            continue
        if value is not None:
            return False
    return True


def _get_unsupported_options() -> set[str]:
    raw = get_state("unsupported_options")
    if not raw:
        return set()
    try:
        return set(json.loads(raw))
    except json.JSONDecodeError:
        return set()


def _set_unsupported_options(keys: set[str]) -> None:
    set_state("unsupported_options", json.dumps(sorted(keys)))

app = FastAPI(title="Bunny Ryzen APU Control")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup() -> None:
    init_db()


@app.get("/api/health", response_model=HealthOut)
def health() -> HealthOut:
    return HealthOut(status="ok")


@app.get("/api/options")
def options() -> dict:
    unsupported = _get_unsupported_options()
    enriched = []
    for opt in OPTION_META:
        entry = dict(opt)
        entry["supported"] = opt["key"] not in unsupported
        enriched.append(entry)
    return {"options": enriched}


@app.get("/api/telemetry")
def telemetry() -> dict:
    return read_telemetry()


@app.get("/api/state", response_model=StateOut)
def get_app_state() -> StateOut:
    draft_raw = get_state("draft_config")
    applied_raw = get_state("last_applied_config")
    last_profile = get_state("last_profile_id")
    applied_payload = json.loads(applied_raw) if applied_raw else None
    if draft_raw:
        stored = json.loads(draft_raw)
        if not _is_empty_config(stored):
            return StateOut(
                config=stored,
                last_profile_id=int(last_profile) if last_profile else None,
                last_applied=applied_payload,
                source="draft",
            )
    if applied_payload and not _is_empty_config(applied_payload):
        return StateOut(
            config=applied_payload,
            last_profile_id=int(last_profile) if last_profile else None,
            last_applied=applied_payload,
            source="applied",
        )
    current = get_current_config()
    if current:
        payload = current.model_dump()
        set_state("draft_config", json.dumps(payload))
        return StateOut(
            config=payload,
            last_profile_id=int(last_profile) if last_profile else None,
            last_applied=applied_payload,
            source="ryzenadj",
        )
    return StateOut(config=None, last_profile_id=None, last_applied=applied_payload, source="empty")


@app.put("/api/state")
def set_app_state(payload: StateUpdate) -> dict:
    if payload.config is not None:
        set_state("draft_config", json.dumps(payload.config.model_dump()))
    if payload.last_profile_id is not None:
        set_state("last_profile_id", str(payload.last_profile_id))
    return {"saved": True}


@app.post("/api/apply")
def apply_config(req: ApplyRequest) -> dict:
    unsupported = _get_unsupported_options()
    if req.dry_run:
        try:
            preview = command_preview(req.config, unsupported)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        return {"dry_run": True, "command": preview}

    try:
        code, out, err, cmd = run_ryzenadj(req.config, unsupported)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    if code != 0:
        raise HTTPException(status_code=500, detail={"command": cmd, "stdout": out, "stderr": err})

    warnings, rejected = parse_apply_warnings(out, err)
    if rejected:
        unsupported = unsupported.union(rejected)
        _set_unsupported_options(unsupported)
    applied_config = apply_rejections(req.config.model_dump(), unsupported)

    set_state("last_applied_config", json.dumps(applied_config))
    set_state("draft_config", json.dumps(req.config.model_dump()))
    return {
        "command": cmd,
        "stdout": out,
        "stderr": err,
        "warnings": warnings,
        "rejected": list(rejected),
        "unsupported": sorted(unsupported),
    }


@app.get("/api/profiles", response_model=list[ProfileOut])
def profiles_list() -> list[ProfileOut]:
    rows = list_profiles()
    return [deserialize_profile(row) for row in rows]


@app.post("/api/profiles", response_model=ProfileOut)
def profiles_create(payload: ProfileCreate) -> ProfileOut:
    try:
        row = create_profile(payload.name, payload.config.model_dump())
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Profile name already exists")
    return deserialize_profile(row)


@app.get("/api/profiles/{profile_id}", response_model=ProfileOut)
def profiles_get(profile_id: int) -> ProfileOut:
    row = get_profile(profile_id)
    if not row:
        raise HTTPException(status_code=404, detail="Profile not found")
    return deserialize_profile(row)


@app.put("/api/profiles/{profile_id}", response_model=ProfileOut)
def profiles_update(profile_id: int, payload: ProfileUpdate) -> ProfileOut:
    try:
        row = update_profile(
            profile_id,
            name=payload.name,
            config=payload.config.model_dump() if payload.config else None,
        )
    except sqlite3.IntegrityError:
        raise HTTPException(status_code=409, detail="Profile name already exists")
    if not row:
        raise HTTPException(status_code=404, detail="Profile not found")
    return deserialize_profile(row)


@app.delete("/api/profiles/{profile_id}")
def profiles_delete(profile_id: int) -> dict:
    ok = delete_profile(profile_id)
    if not ok:
        raise HTTPException(status_code=404, detail="Profile not found")
    return {"deleted": True}


@app.post("/api/profiles/{profile_id}/apply")
def profiles_apply(profile_id: int) -> dict:
    row = get_profile(profile_id)
    if not row:
        raise HTTPException(status_code=404, detail="Profile not found")
    config = RyzenAdjConfig(**json.loads(row["config_json"]))
    unsupported = _get_unsupported_options()
    try:
        code, out, err, cmd = run_ryzenadj(config, unsupported)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))
    if code != 0:
        raise HTTPException(status_code=500, detail={"command": cmd, "stdout": out, "stderr": err})

    warnings, rejected = parse_apply_warnings(out, err)
    if rejected:
        unsupported = unsupported.union(rejected)
        _set_unsupported_options(unsupported)
    applied_config = apply_rejections(config.model_dump(), unsupported)

    set_state("last_applied_config", json.dumps(applied_config))
    set_state("draft_config", json.dumps(config.model_dump()))
    set_state("last_profile_id", str(profile_id))
    return {
        "command": cmd,
        "stdout": out,
        "stderr": err,
        "warnings": warnings,
        "rejected": list(rejected),
        "unsupported": sorted(unsupported),
    }
