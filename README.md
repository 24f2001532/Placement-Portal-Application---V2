# Campus Placement Portal

A full-stack **campus placement management** application: companies post drives, students apply, and administrators approve companies and drives. The stack is a **Flask** REST API, **Vue 3** SPA (Vite), **SQLAlchemy** with SQLite by default, **JWT** authentication, and **Celery** with **Redis** for background jobs (CSV exports, scheduled reminders, and monthly reports).

---

## Table of contents

- [Features](#features)
- [Architecture](#architecture)
- [Prerequisites](#prerequisites)
- [Project structure](#project-structure)
- [Configuration](#configuration)
- [Getting started](#getting-started)
- [Running the application](#running-the-application)
- [API documentation](#api-documentation)
- [Default accounts & sample data](#default-accounts--sample-data)
- [Production notes](#production-notes)
- [License](#license)

---

## Features

| Area | Capabilities |
|------|----------------|
| **Auth** | Register (company / student), login, JWT-protected routes |
| **Admin** | Dashboard metrics, approve/reject companies and drives, toggle user active state |
| **Company** | Profile, create/manage placement drives, review applications, update application status, async CSV export of applications |
| **Student** | Profile, browse eligible drives, apply, async CSV export of applications |
| **Background jobs** | Daily interview reminders (scheduled), monthly company activity reports (scheduled), on-demand CSV exports |

---

## Architecture

```mermaid
flowchart LR
  subgraph client [Client]
    Vue[Vue 3 + Vite]
  end
  subgraph server [Backend]
    Flask[Flask API :5002]
    Celery[Celery worker + beat]
  end
  subgraph data [Data & broker]
    DB[(SQLite / DATABASE_URL)]
    Redis[(Redis)]
  end
  Vue -->|REST + JWT| Flask
  Flask --> DB
  Celery --> DB
  Celery --> Redis
  Flask -.->|task enqueue| Redis
```

- **Frontend**: `http://localhost:5173` (Vite dev server). API calls target `http://localhost:5002` (see `frontend/src` views and `auth` store).
- **Backend**: `http://localhost:5002` — blueprints under `/api/auth`, `/api/admin`, `/api/company`, `/api/student`.
- **Celery**: Broker and result backend default to `redis://127.0.0.1:6379/0`.

---

## Prerequisites

| Tool | Notes |
|------|--------|
| **Python** | 3.10+ recommended (matches typical Flask 3 / Celery 5 setups) |
| **Node.js** | 18+ recommended for Vite 5 |
| **Redis** | Required for Celery (exports and beat schedules). Install and run locally, or point env vars to a remote instance. |

---

## Project structure

```
mad2/
├── api.yaml              # OpenAPI 3 spec for the REST API
├── backend/
│   ├── app.py            # Flask app factory & entrypoint
│   ├── config.py         # Settings (env-based)
│   ├── extensions.py     # db, jwt
│   ├── models.py         # SQLAlchemy models
│   ├── tasks.py          # Celery app, schedules, export & report tasks
│   ├── create_db.py      # Create tables + default admin user
│   ├── requirements.txt
│   └── routes/           # auth, admin, company, student blueprints
└── frontend/
    ├── package.json
    ├── vite.config.js
    └── src/              # Vue views, router, Pinia store
```

---

## Configuration

Environment variables (all optional for local dev; defaults exist in `backend/config.py` and `backend/tasks.py`):

| Variable | Purpose | Default (development) |
|----------|---------|------------------------|
| `SECRET_KEY` | Flask session / signing | `my_dev_secret_key_123` |
| `JWT_SECRET_KEY` | JWT signing | `jwt_secret_key_123` |
| `DATABASE_URL` | SQLAlchemy URI | `sqlite:///placement_portal.db` (file under `backend/`) |
| `CELERY_BROKER_URL` | Celery message broker | `redis://127.0.0.1:6379/0` |
| `CELERY_RESULT_BACKEND` | Celery results | `redis://127.0.0.1:6379/0` |

For production, set strong secrets and a proper database URL; never commit `.env` (see `.gitignore`).

---

## Getting started

### 1. Clone and enter the repository

```bash
git clone <repo-url>
cd mad2
```

### 2. Backend (Python virtual environment)

**Windows (PowerShell or cmd):**

```powershell
cd backend
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

**macOS / Linux:**

```bash
cd backend
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 3. Start Redis

Ensure Redis is listening on `127.0.0.1:6379` (or update `CELERY_BROKER_URL` / `CELERY_RESULT_BACKEND`).

### 4. Initialize the database

From `backend/` with the virtual environment activated:

```bash
python create_db.py
```

This creates tables and a default **admin** user (see [Default accounts](#default-accounts--sample-data)).



### 5. Frontend dependencies

```bash
cd ../frontend
npm install
```

---

## Running the application

We need **four processes** in development: Flask, Celery worker, Celery beat (for schedules), and the Vite dev server.

### Option A: Manual commands

Use four terminals, all with `backend` venv activated for the Python commands.

**Terminal 1 — API**

```bash
cd backend
python app.py
```

**Terminal 2 — Celery worker** (uses the eventlet pool on Windows as in `run.ps1`)

```bash
cd backend
python -m celery -A tasks.celery worker --loglevel=info -P eventlet
```

**Terminal 3 — Celery beat**

```bash
cd backend
python -m celery -A tasks.celery beat --loglevel=info
```

**Terminal 4 — Frontend**

```bash
cd frontend
npm run dev
```

### Production build (frontend only)

```bash
cd frontend
npm run build
```

Serve the contents of `frontend/dist/` with your static host or reverse proxy; configure the API base URL if it is not `http://localhost:5002` (the codebase currently uses hardcoded URLs in Vue files).

---

## API documentation

The HTTP contract is described in **`api.yaml`** (OpenAPI 3.0). You can view or lint it with tools such as [Swagger Editor](https://editor.swagger.io/) or Redocly.

- Base URL (local): `http://localhost:5002`
- Authenticated requests: `Authorization: Bearer <access_token>` from `POST /api/auth/login`

---

## Default accounts & sample data

### Admin (`create_db.py`)

| Field | Value |
|-------|--------|
| Email | `admin@institute.edu` |
| Password | `Admin123!` |


---




