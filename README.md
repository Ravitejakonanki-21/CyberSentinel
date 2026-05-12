<div align="center">

<img src="docs/images/login.png" alt="CyberSentinel Login" width="480"/>

# 🛡 CyberSentinel

### AI-Powered Threat Intelligence Platform

[![CI/CD](https://github.com/Ravitejakonanki-21/CyberSentinel/actions/workflows/ci-cd.yml/badge.svg)](https://github.com/Ravitejakonanki-21/CyberSentinel/actions)
![Python](https://img.shields.io/badge/Python-3.11-3776AB?logo=python&logoColor=white)
![React](https://img.shields.io/badge/React-18-61dafb?logo=react&logoColor=black)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![MongoDB](https://img.shields.io/badge/MongoDB-Atlas-47A248?logo=mongodb&logoColor=white)
![Redis](https://img.shields.io/badge/Redis-Upstash-DC382D?logo=redis&logoColor=white)
![Docker](https://img.shields.io/badge/Docker-Compose-2496ED?logo=docker&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-22c55e)

> **CyberSentinel** is a production-ready, AI-powered cybersecurity analytics platform that ingests real-time threat data from VirusTotal + AbuseIPDB, runs ML anomaly detection, displays interactive dashboards, and auto-generates PDF SOC reports — all behind a 3-tier JWT RBAC system.

</div>

---

## 📸 Screenshots

### 🔐 Login Page — JWT Authentication
![Login Page](docs/images/login.png)

---

### 📊 Security Dashboard — Live Threat Intelligence
![Dashboard](docs/images/dashboard.png)

---

### 🧠 Advanced Analytics — ML Anomaly Detection
![Analytics](docs/images/analytics.png)

---

### 🏗 System Architecture
![Architecture](docs/images/architecture.png)

---

## ✨ Features

| Feature | Details |
|---|---|
| 🛡 **Threat Ingestion** | VirusTotal API v3 + AbuseIPDB, auto-fetch every 30 min via Celery beat |
| 🤖 **ML Anomaly Detection** | Isolation Forest (scikit-learn) trained on live threat telemetry |
| 📈 **Risk Scoring** | 5-factor weighted model: VT ratio, AbuseIPDB, geolocation, category, frequency |
| 🔍 **SHAP Explainability** | Feature contributions for every risk score — SOC-analyst-ready explanations |
| 📊 **Interactive Charts** | Area, Bar, Radar, Scatter charts (Recharts) — live data, no page refresh |
| 📄 **PDF Reports** | Auto-generated SOC reports (ReportLab) with stats, top threats, SHAP summaries |
| 🔐 **3-tier RBAC** | Guest (read-only) / User (scan + report) / Admin (full control) with JWT |
| ⚡ **Async Backend** | FastAPI + asyncio + Motor + aioredis — zero blocking I/O |
| 🔄 **Task Queue** | Celery + Redis (Upstash SSL) — periodic ingestion + anomaly detection jobs |
| 🐳 **Docker** | One command full-stack: `docker compose up --build` |
| 🚀 **CI/CD** | GitHub Actions → Bandit security scan → Render (API) + Vercel (frontend) |
| ☸️ **Kubernetes** | Production-grade K8s manifests (deployment + service + probes) |

---

## 🗂 Project Structure

```
CyberSentinel/
├── backend/
│   ├── main.py              ← FastAPI app + lifespan + middleware
│   ├── config.py            ← Pydantic BaseSettings (12-factor)
│   ├── database.py          ← Motor (MongoDB) + aioredis connections
│   ├── models/
│   │   ├── user.py          ← User schema + RBAC roles
│   │   ├── threat.py        ← Threat + severity models
│   │   └── report.py        ← PDF report models
│   ├── routes/
│   │   ├── auth.py          ← Register, login, refresh, logout
│   │   ├── threats.py       ← List, scan, get, delete
│   │   ├── analytics.py     ← Trends, anomalies, risk-map
│   │   └── reports.py       ← Generate, list, download PDF
│   ├── services/
│   │   ├── threat_ingestion.py  ← VirusTotal + AbuseIPDB parsers
│   │   ├── ml_engine.py         ← Score + annotate threats
│   │   └── report_generator.py  ← ReportLab PDF builder
│   ├── ml/
│   │   ├── anomaly_detector.py  ← Isolation Forest + persistence
│   │   ├── risk_scorer.py       ← 5-factor weighted model
│   │   └── shap_explainer.py    ← Feature attribution
│   ├── tasks/
│   │   └── celery_tasks.py      ← Periodic ingestion + ML jobs
│   ├── middleware/
│   │   ├── auth_middleware.py   ← JWT validation + require_role()
│   │   └── rate_limiter.py      ← Redis sliding-window 100 req/min
│   ├── tests/
│   │   ├── conftest.py          ← In-memory MongoDB + fake Redis
│   │   ├── test_auth.py         ← Auth endpoint tests
│   │   ├── test_threats.py      ← Threat endpoint tests
│   │   └── test_ml.py           ← ML unit tests (scorer, SHAP, IForest)
│   ├── requirements.txt
│   ├── Dockerfile               ← Multi-stage Python 3.11-slim
│   └── .env.example
├── frontend/
│   └── src/
│       ├── components/
│       │   ├── Dashboard.jsx    ← KPI summary cards
│       │   ├── TrendChart.jsx   ← Area + line threat trends
│       │   ├── RiskHeatmap.jsx  ← Bar chart by category
│       │   ├── ThreatTable.jsx  ← Paginated table + on-demand scan
│       │   └── ReportPanel.jsx  ← Generate + download reports
│       ├── pages/
│       │   ├── Login.jsx        ← JWT auth + show/hide password
│       │   ├── Home.jsx         ← Main dashboard + sidebar nav
│       │   ├── Analytics.jsx    ← Radar + scatter + anomaly list
│       │   └── Admin.jsx        ← User management panel
│       ├── context/AuthContext.jsx  ← JWT state + auto-refresh
│       └── services/api.js          ← Axios + interceptors
├── docker-compose.yml       ← Full-stack: backend + celery + redis + mongo + frontend
├── kubernetes/
│   ├── deployment.yaml      ← K8s deployments (2 replicas each)
│   └── service.yaml         ← ClusterIP + LoadBalancer
├── .github/workflows/
│   └── ci-cd.yml            ← Test → Bandit → Docker → Deploy
└── docs/images/             ← README screenshots
```

---

## 🚀 Quick Start

### Option 1 — Docker Compose (Recommended)

```bash
git clone https://github.com/Ravitejakonanki-21/CyberSentinel.git
cd CyberSentinel

cp backend/.env.example backend/.env
# (Optional) Add your VirusTotal / AbuseIPDB API keys in .env

docker compose up --build
```

| Service | URL |
|---|---|
| 🖥 React Dashboard | http://localhost:3000 |
| ⚡ FastAPI + Swagger | http://localhost:8000/docs |
| 🩺 Health Check | http://localhost:8000/health |
| 🗄 MongoDB | localhost:27017 |
| 🔴 Redis | localhost:6379 |

---

### Option 2 — Local Dev

```bash
# ── Backend ────────────────────────────────────────────────
cd backend
cp .env.example .env
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000

# ── Celery worker (new terminal) ──────────────────────────
celery -A tasks.celery_tasks.celery_app worker --loglevel=info

# ── Frontend (new terminal) ───────────────────────────────
cd frontend
npm install
npm run dev          # → http://localhost:5173
```

---

## 🔑 Environment Variables

```env
# ── Required ──────────────────────────────────────────────
SECRET_KEY=your-32-char-secret-key
MONGODB_URL=mongodb+srv://user:pass@cluster.mongodb.net
REDIS_URL=rediss://default:token@endpoint.upstash.io:6380

# ── Optional (demo data used without these) ───────────────
VIRUSTOTAL_API_KEY=your-vt-api-key
ABUSEIPDB_API_KEY=your-abuseipdb-key

# ── Defaults (configurable) ───────────────────────────────
ACCESS_TOKEN_EXPIRE_MINUTES=30
REFRESH_TOKEN_EXPIRE_DAYS=7
RATE_LIMIT_REQUESTS=100
THREAT_FETCH_INTERVAL_MINUTES=30
```

---

## 📡 API Reference

| Method | Endpoint | Role | Description |
|---|---|---|---|
| `POST` | `/api/v1/auth/register` | Public | Create account |
| `POST` | `/api/v1/auth/login` | Public | Get access + refresh tokens |
| `POST` | `/api/v1/auth/refresh` | Public | Refresh access token |
| `GET`  | `/api/v1/auth/me` | Any | Current user profile |
| `GET`  | `/api/v1/threats/` | Any | Paginated threat list |
| `POST` | `/api/v1/threats/scan` | User+ | On-demand IP/URL scan |
| `GET`  | `/api/v1/threats/{id}` | Any | Single threat detail |
| `DELETE`| `/api/v1/threats/{id}` | Admin | Delete threat |
| `GET`  | `/api/v1/analytics/summary` | Any | Dashboard KPI data |
| `GET`  | `/api/v1/analytics/trends` | Any | Threats over time |
| `GET`  | `/api/v1/analytics/anomalies` | Any | ML-detected anomalies |
| `GET`  | `/api/v1/analytics/risk-map` | Any | Risk by category |
| `POST` | `/api/v1/reports/generate` | User+ | Generate PDF report |
| `GET`  | `/api/v1/reports/` | Any | List all reports |
| `GET`  | `/api/v1/reports/{id}/download` | Any | Download PDF |

> Full interactive docs: **http://localhost:8000/docs** (Swagger UI)

---

## 🧪 Testing

```bash
cd backend
pytest tests/ -v --cov=. --cov-report=term-missing

# Expected output:
# test_auth.py::test_register_success       PASSED
# test_auth.py::test_login_success          PASSED
# test_auth.py::test_refresh_token          PASSED
# test_threats.py::test_scan_target         PASSED
# test_ml.py::test_risk_score_high_vt       PASSED
# test_ml.py::test_shap_contributions_sum   PASSED
# test_ml.py::test_anomaly_detector         PASSED
# Coverage: >85%
```

---

## 🤖 ML Engine Details

### Risk Scoring — 5-Factor Weighted Model

| Factor | Weight | Source |
|---|---|---|
| VirusTotal detection ratio | 35% | VT API |
| AbuseIPDB confidence score | 30% | AbuseIPDB API |
| Historical frequency | 15% | MongoDB |
| Category severity multiplier | 12% | Rule-based |
| Geolocation risk | 8% | Country code |

**Severity thresholds:** `critical ≥80` · `high ≥60` · `medium ≥40` · `low ≥20` · `info <20`

### SHAP Explainability
Every threat score includes a breakdown of contributions:
```json
{
  "vt_detection_ratio": 35.0,
  "abuse_confidence": 27.0,
  "category_weight": 11.4,
  "geo_risk": 8.0,
  "historical_freq": 0.0
}
```

### Anomaly Detection
- **Algorithm:** Isolation Forest (200 estimators, contamination=5%)
- **Features:** VT ratio, abuse score, risk score, historical frequency
- **Output:** `is_anomaly: bool` + `anomaly_score: float` stored on each threat
- **Trigger:** Auto-runs hourly via Celery beat + on each manual scan

---

## 🐳 Docker Services

```yaml
Services:
  backend       → FastAPI  (port 8000)
  celery-worker → Celery   (background jobs)
  celery-beat   → Scheduler (30-min threat fetch)
  frontend      → React/Nginx (port 3000)
  mongo         → MongoDB 7.0 (port 27017)
  redis         → Redis 7 Alpine (port 6379)
```

---

## 🚀 CI/CD Pipeline

```
push to main
    │
    ├── backend-test
    │   ├── Install Python deps
    │   ├── Bandit security scan
    │   └── pytest (>85% coverage)
    │
    ├── frontend-test
    │   ├── npm ci + eslint
    │   └── npm test + build
    │
    ├── docker-build (on pass)
    │   ├── Build + push backend image → ghcr.io
    │   └── Build + push frontend image → ghcr.io
    │
    ├── deploy-backend → Render (webhook)
    └── deploy-frontend → Vercel
```

---

## 🏗 Tech Stack

| Layer | Technology |
|---|---|
| **API** | FastAPI 0.115, Uvicorn, asyncio |
| **Database** | MongoDB Atlas (Motor async driver) |
| **Cache/Queue** | Redis / Upstash, Celery 5.4 |
| **ML** | scikit-learn, pandas, numpy, SHAP |
| **PDF** | ReportLab 4.2 |
| **Auth** | PyJWT, passlib[bcrypt] |
| **Frontend** | React 18, Vite, TailwindCSS, Recharts |
| **HTTP Client** | Axios + auto token refresh |
| **Testing** | pytest, pytest-asyncio, mongomock, fakeredis |
| **Security** | Bandit, rate limiter, TrustedHost middleware |
| **Deploy** | Docker, Render, Vercel, GitHub Actions |
| **Orchestration** | Kubernetes (deployment + service YAMLs) |

---

## 📄 License

MIT © 2026 [Ravitejakonanki-21](https://github.com/Ravitejakonanki-21)

---

<div align="center">
  <strong>Built with ⚡ FastAPI + 🤖 Scikit-learn + ⚛️ React</strong><br/>
  <em>CyberSentinel — Always Watching. Always Protecting.</em>
</div>
