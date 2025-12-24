# Bunny Ryzen APU Control

Web UI + API to configure RyzenAdj flags, save tuning profiles, and apply them instantly.

## Screenshots
![Dashboard](docs/screenshots/dashboard.svg)
![Profile editor](docs/screenshots/profile-editor.svg)

## Highlights
- Full coverage of `ryzenadj` options with inline validation.
- Save, edit, and apply profiles backed by SQLite.
- Preview the exact command before you apply it.

## Requirements
- `ryzenadj` installed on the host (`/usr/bin/ryzenadj` + `/usr/lib/libryzenadj.so`).
- Docker + docker compose (for containerized run).
- Sufficient privileges to access the SMU (compose uses `privileged: true`).

## Quick start (Docker)
```bash
cd /home/gaymer/bunny_ryzen_apu_control
mkdir -p data
sudo docker compose up --build
```

UI: http://localhost:5173  
API: http://localhost:8000

## Local dev (no Docker)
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

## Configuration
- `RYZEN_DB_PATH` (backend): path to the SQLite DB (default `/data/app.db`).

## Project layout
- `backend/`: FastAPI service that runs `ryzenadj` and manages profiles.
- `frontend/`: React/Vite UI for editing and applying configs.
- `data/`: local database storage (created at runtime).

## Notes
- Leave any value empty to skip it.
- `enable_oc` and `disable_oc` cannot both be set.
- If the container cannot access the SMU, run the backend directly on the host or ensure privileged mode works on your kernel.
