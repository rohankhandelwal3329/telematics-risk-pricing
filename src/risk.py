from __future__ import annotations

import json
import os
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, Tuple, Optional, List

import joblib
import numpy as np
from sqlalchemy.orm import Session

from .db import TripEvent


_RISK_MODEL = None  # lazy-loaded sklearn regressor
_RISK_FEATURE_ORDER: Optional[List[str]] = None


def _risk_model_enabled() -> bool:
    flag = os.getenv("TELEMATICS_USE_ML", "1")
    return flag != "0"


def _load_risk_model_if_available() -> None:
    global _RISK_MODEL, _RISK_FEATURE_ORDER
    if _RISK_MODEL is not None:
        return
    if not _risk_model_enabled():
        return
    artifacts = Path("models/artifacts")
    model_path = artifacts / "risk_model.joblib"
    meta_path = artifacts / "risk_model.json"
    if model_path.exists():
        try:
            _RISK_MODEL = joblib.load(model_path)
            if meta_path.exists():
                meta = json.loads(meta_path.read_text())
                _RISK_FEATURE_ORDER = list(meta.get("feature_cols", [])) or None
        except Exception:
            _RISK_MODEL = None
            _RISK_FEATURE_ORDER = None


def _aggregate_features(db: Session, driver_id: int, lookback_days: int = 30) -> Dict[str, float]:
    since = datetime.utcnow() - timedelta(days=lookback_days)
    q = (
        db.query(TripEvent)
        .filter(TripEvent.driver_id == driver_id)
        .filter(TripEvent.timestamp >= since)
        .order_by(TripEvent.timestamp.asc())
    )
    events = q.all()
    if not events:
        return {
            "num_events": 0.0,
            "avg_speed": 0.0,
            "speeding_rate": 0.0,
            "harsh_brake_rate": 0.0,
            "harsh_accel_rate": 0.0,
            "night_rate": 0.0,
        }

    num = len(events)
    avg_speed = sum(e.speed_kph or 0.0 for e in events) / max(num, 1)
    speeding_rate = sum(1 for e in events if e.speeding) / num
    harsh_brake_rate = sum(1 for e in events if e.harsh_brake) / num
    harsh_accel_rate = sum(1 for e in events if e.harsh_accel) / num
    night_rate = sum(1 for e in events if e.nighttime) / num

    return {
        "num_events": float(num),
        "avg_speed": float(avg_speed),
        "speeding_rate": float(speeding_rate),
        "harsh_brake_rate": float(harsh_brake_rate),
        "harsh_accel_rate": float(harsh_accel_rate),
        "night_rate": float(night_rate),
    }


def compute_risk_score_from_features(features: Dict[str, float]) -> float:
    # Simple, interpretable linear scoring mapped to 0-100
    # Weights chosen heuristically for POC
    base = 30.0
    score = base
    score += 40.0 * min(1.0, max(0.0, features.get("speeding_rate", 0.0)))
    score += 25.0 * min(1.0, max(0.0, features.get("harsh_brake_rate", 0.0)))
    score += 15.0 * min(1.0, max(0.0, features.get("harsh_accel_rate", 0.0)))
    score += 10.0 * min(1.0, max(0.0, features.get("night_rate", 0.0)))

    # Faster average speeds lightly increase risk
    avg_speed = features.get("avg_speed", 0.0)
    score += max(0.0, (avg_speed - 60.0) * 0.2)  # +0.2 per kph above 60

    return float(max(0.0, min(100.0, score)))


def compute_driver_risk_score(db: Session, driver_id: int, lookback_days: int = 30) -> Tuple[float, Dict[str, float]]:
    feats = _aggregate_features(db, driver_id, lookback_days=lookback_days)
    # Try ML model if available
    _load_risk_model_if_available()
    if _RISK_MODEL is not None:
        order = _RISK_FEATURE_ORDER or [
            "avg_speed",
            "speeding_rate",
            "harsh_brake_rate",
            "harsh_accel_rate",
            "night_rate",
            "num_events",
        ]
        import pandas as pd
        x = pd.DataFrame([{k: float(feats.get(k, 0.0)) for k in order}], columns=order)
        try:
            pred = float(_RISK_MODEL.predict(x)[0])
            score = float(max(0.0, min(100.0, pred)))
            return score, feats
        except Exception:
            pass
    # Fallback heuristic
    score = compute_risk_score_from_features(feats)
    return score, feats


