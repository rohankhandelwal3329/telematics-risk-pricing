## Telematics Integration in Auto Insurance - Overview

This proof-of-concept implements a telematics-driven, usage-based insurance stack:

- Data ingestion of GPS and accelerometer-derived events
- Near real-time aggregation and heuristic risk scoring
- Dynamic pricing tied to risk score
- Simple simulator to generate synthetic events

### Architecture

- API: FastAPI app (`src/app.py`) exposes endpoints to create drivers, ingest events, compute scores and premiums.
- Storage: SQLite via SQLAlchemy ORM (`src/db.py`).
- Risk: Feature aggregation and interpretable scoring (`src/risk.py`).
- Pricing: Deterministic premium factor mapping (`src/pricing.py`).
- Scripts: PowerShell scripts to run API and simulate (`bin/`).

### Next Steps

- Replace heuristic score with ML (tree-based baseline) trained on features
- Add authentication and per-tenant isolation
- Stream ingestion (Kafka) and time-window aggregations
- Dashboard UI for drivers and ops


