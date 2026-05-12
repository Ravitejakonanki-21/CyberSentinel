# Changelog

All notable changes to ThreatIntel Dashboard.

Format: [Semantic Versioning](https://semver.org/)

---

## [1.0.0] — 2026-05-12

### 🎉 Initial Release

#### Backend
- FastAPI application with async Motor + aioredis
- JWT authentication (access + refresh tokens)
- 3-tier RBAC: guest / user / admin
- Threat ingestion: VirusTotal v3 + AbuseIPDB APIs
- Celery beat: auto-fetch every 30 minutes
- ML engine: Isolation Forest anomaly detection
- 5-factor weighted risk scorer (0–100 scale)
- SHAP explainability for every risk score
- PDF report generation with ReportLab
- Rate limiting: 100 req/min per IP (Redis sliding window)
- Prometheus-ready structured logging

#### Frontend
- React 18 + Vite + TailwindCSS dark theme
- JWT auth with auto-refresh interceptor
- Dashboard: KPI cards + Recharts area/bar/radar charts
- Threat table: search, filter, sort, pagination
- On-demand scan input in threat table
- Report panel: generate, list, download PDFs
- Admin panel: user role management
- Analytics page: radar chart, scatter plot, anomaly list

#### DevOps
- Multi-stage Dockerfiles (Python 3.11-slim + Nginx)
- docker-compose with full local stack
- GitHub Actions CI/CD → Render + Vercel
- Kubernetes deployment + service YAMLs
- Bandit security scan in CI pipeline
- >85% backend test coverage (pytest)
