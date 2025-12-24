# Bunny Ryzen APU Control

FastAPI + React/Vite app to configure every RyzenAdj option, save/edit profiles, and apply them.

## What it does
- Exposes all `ryzenadj` flags via a web UI.
- Saves profiles to SQLite and lets you apply them instantly.
- Preview the exact command before you apply.

## Requirements
- `ryzenadj` installed on the host (`/usr/bin/ryzenadj` + `/usr/lib/libryzenadj.so`).
- Docker + docker compose.
- Running with enough privileges to access SMU (the compose file uses `privileged: true`).

## Run with Docker
```bash
cd /home/gaymer/bunny_ryzen_apu_control
mkdir -p data
sudo docker compose up --build
```

UI: http://localhost:5173
API: http://localhost:8000

## Run locally (no Docker)
Backend:
```bash
cd /home/gaymer/bunny_ryzen_apu_control/backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
RYZEN_DB_PATH=../data/app.db uvicorn app.main:app --reload
```

Frontend:
```bash
cd /home/gaymer/bunny_ryzen_apu_control/frontend
npm install
npm run dev -- --host 0.0.0.0 --port 5173
```

## Notes
- Leave any value empty to skip it.
- `enable_oc` and `disable_oc` cannot both be set.
- If the container can't access the SMU, run the backend directly on the host or ensure privileged mode works on your kernel.
