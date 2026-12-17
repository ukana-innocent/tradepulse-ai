# TradePulse AI — Algorithmic Trading Journal, Risk Analytics & AI Strategy Audit

Full-stack FinTech platform built with **React**, **Python (FastAPI)**, **SQLAlchemy / PostgreSQL**, **Docker**, and **GitHub Actions CI/CD**. Designed to centralize execution logs, compute institutional risk metrics (win rate, profit factor, peak-to-trough max drawdown), and generate actionable AL and quantitative strategy audits.

## Key Features
- **Multi-Account Trading Ledger:** Create and manage multiple broker accounts and record closed trades via REST APIs.
- **Real-Time Quantitative Risk Engine:** Automatically calculates net PnL, win rate, profit factor, and peak-to-trough maximum drawdown percentage.
- **AI Strategy & Risk Audit:** Integrates OpenAI (GPT-4o-mini) with a deterministic quantitative fallback engine to flag drawdown risk, loss streaks, and instrument concentration.
- **Automated Testing & CI/CD:** Isolated `Pytest` integration tests and `GitHub Actions` workflows verifying backend tests and Docker builds on every push.
- **Containerized Architecture:** Multi-service `docker-compose.yml` orchestrating React (Nginx), FastAPI, and PostgreSQL.

## Tech Stack
- **Frontend:** React (Vite), JavaScript (ES6+)�, LUcide Icons, CSS
- **Backend:** Python 3.12, FastAPI, Uvicorn, Pydantic, SQLAlchemy
- **Database:** PostgreSQL (Production / Docker), SQLite (Local Dev & Testing)
- **DevOps & Testing:** Docker, Docker Compose, GitHub Actions, Pytest, Nginx

## System Architecture
```text
[React Dashboard (Port 5173 / 80)] --> [FastAPI REST API (Port 8000)] --> [PostgreSQL / SQLLite DB]
                                               |
                                               +--> [AI Risk & Strategy Audit Service]
```

## Quich Start (Docker Compose)
```bash
git clone https://github.com/ukana-innocent/tradepulse-ai.git
cd tradepulse-ai
docker-compose up --build
```

## Local Development Setup
### 1. Backend (FastAPI)
```bash
cd backend
python -m venv venv
source venv/bin/activate  # Windows: .\venv\Scripts\Activate.ps1
pip install -r requirements.txt
pytest -v                    # Run automated tests
uvicorn app.main:app --reload
```

### 2. Frontend (React)
```bash
cd frontend
npm install
npm run dev
```
