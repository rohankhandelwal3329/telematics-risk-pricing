Telematics UBI POC - Quick Guide
================================

Repo contents
 - src/   FastAPI API, DB models, risk/pricing logic, dashboard
 - models/ ML training code + artifacts (risk_model.joblib, pricing_model.joblib)
 - bin/   PowerShell scripts to run API and simulate data
 - docs/  Overview and API reference
 - data/  Sample events

Prerequisites
 - Windows PowerShell
 - Python 3.11+

Setup and run
 1) Start API (creates venv, installs deps):
    ./bin/run_api.ps1 -Port 8000
 2) Open dashboard:
    http://localhost:8000/
 3) (Optional) Simulate data:
    ./bin/simulate.ps1 -BaseUrl "http://localhost:8000" -Events 200

Train ML models
 1) Ensure DB has multiple drivers and events (use simulator or UI)
 2) Train and save artifacts:
    python models/train_risk.py
    python models/train_pricing.py

ML toggle
 - Use ML (default): set TELEMATICS_USE_ML=1 or leave unset
 - Disable ML: TELEMATICS_USE_ML=0

Reset database
 - Stop API (Ctrl+C) then delete telematics.db

API reference
 - See docs/API.md

Notes
 - Artifacts are committed under models/artifacts/ for reproducible runs.


