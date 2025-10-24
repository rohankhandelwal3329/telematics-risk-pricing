from __future__ import annotations

from datetime import datetime, timedelta
from typing import Dict, Iterable, List

import pandas as pd
from sqlalchemy.orm import Session

from src.db import Driver, TripEvent


def get_all_driver_ids(db: Session) -> List[int]:
    return [d.id for d in db.query(Driver.id).order_by(Driver.id.asc()).all()]


def aggregate_features_for_driver(db: Session, driver_id: int, lookback_days: int = 30) -> Dict[str, float]:
    since = datetime.utcnow() - timedelta(days=lookback_days)
    events: List[TripEvent] = (
        db.query(TripEvent)
        .filter(TripEvent.driver_id == driver_id, TripEvent.timestamp >= since)
        .all()
    )
    num = len(events)
    if num == 0:
        return {
            "driver_id": driver_id,
            "num_events": 0.0,
            "avg_speed": 0.0,
            "speeding_rate": 0.0,
            "harsh_brake_rate": 0.0,
            "harsh_accel_rate": 0.0,
            "night_rate": 0.0,
        }

    avg_speed = sum(e.speed_kph or 0.0 for e in events) / max(1, num)
    speeding_rate = sum(1 for e in events if e.speeding) / num
    harsh_brake_rate = sum(1 for e in events if e.harsh_brake) / num
    harsh_accel_rate = sum(1 for e in events if e.harsh_accel) / num
    night_rate = sum(1 for e in events if e.nighttime) / num

    return {
        "driver_id": driver_id,
        "num_events": float(num),
        "avg_speed": float(avg_speed),
        "speeding_rate": float(speeding_rate),
        "harsh_brake_rate": float(harsh_brake_rate),
        "harsh_accel_rate": float(harsh_accel_rate),
        "night_rate": float(night_rate),
    }


def build_features_dataframe(db: Session, lookback_days: int = 30) -> pd.DataFrame:
    rows: List[Dict[str, float]] = []
    for did in get_all_driver_ids(db):
        feats = aggregate_features_for_driver(db, did, lookback_days=lookback_days)
        driver = db.get(Driver, did)
        feats["base_premium"] = float(driver.base_premium)
        feats["current_premium"] = float(driver.current_premium)
        feats["risk_score_stored"] = float(driver.risk_score)
        rows.append(feats)
    return pd.DataFrame(rows)


