# Universal Smart Price Comparison Platform

A full-stack, modular price comparison platform built with **React + Vite + TypeScript + Tailwind CSS + Recharts** and **Python + FastAPI + Async SQLAlchemy + PostgreSQL + Redis + Celery + Docker**.

> See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for the complete Phase 1 System Architecture, 13-table database design, retailer API compliance matrix, and scalability blueprint.

---

## Quick Start in VS Code

### Option A: Run Everything with Docker (Recommended — Includes PostgreSQL, Redis, Celery)
1. Extract the ZIP and open the `universal-smart-price-comparison` folder in **VS Code**.
2. Copy `.env.example` to `.env`:
   ```bash
   cp .env.example .env
   ```
3. Start all services from VS Code's integrated terminal:
   ```bash
   docker compose up --build
   ```
4. Open the app:
   - **Frontend**: http://localhost:5173
   - **Backend Swagger Docs**: http://localhost:8000/docs

---

### Option B: Run Locally in VS Code Without Docker (Fastest Local Dev Setup)

#### 1. Backend Setup (Terminal 1)
```bash
cd backend
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
cp ../.env.example .env
```
Edit `backend/.env` and set `DATABASE_URL=sqlite+aiosqlite:///./pricecomp.db` if you don't have local PostgreSQL running (the backend automatically falls back to an in-memory cache if Redis isn't running).

Initialize & seed the sandbox demo catalog, then start FastAPI:
```bash
python -m app.db.seed
uvicorn app.main:app --reload --port 8000
```

#### 2. Frontend Setup (Terminal 2)
```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Open http://localhost:5173 in your browser.

---

### Running Automated Tests
```bash
cd backend
pytest -v
```
