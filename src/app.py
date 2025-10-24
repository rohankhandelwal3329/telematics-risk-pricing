from __future__ import annotations

from datetime import datetime, timedelta
from typing import List

from fastapi import Depends, FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .db import Driver, TripEvent, get_db, init_db
from .pricing import compute_premium, premium_factor_from_score
from .risk import compute_driver_risk_score
from .schemas import DriverCreate, DriverOut, EventIn, EventOut, PremiumOut, ScoreOut, TimeseriesOut, TimePoint
from .utils import floor_dt


app = FastAPI(title="Telematics Insurance API", version="0.1.0")


@app.on_event("startup")
def on_startup():
    init_db()
    app.mount("/static", StaticFiles(directory="src/static"), name="static")


@app.post("/drivers", response_model=DriverOut)
def create_driver(payload: DriverCreate, db: Session = Depends(get_db)):
    driver = Driver(name=payload.name, base_premium=payload.base_premium, current_premium=payload.base_premium)
    db.add(driver)
    db.commit()
    db.refresh(driver)
    return driver


@app.get("/drivers", response_model=List[DriverOut])
def list_drivers(db: Session = Depends(get_db)):
    return db.query(Driver).order_by(Driver.id.asc()).all()


@app.get("/drivers/{driver_id}", response_model=DriverOut)
def get_driver(driver_id: int, db: Session = Depends(get_db)):
    driver = db.get(Driver, driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    return driver


@app.post("/events", response_model=EventOut)
def ingest_event(payload: EventIn, db: Session = Depends(get_db)):
    driver = db.get(Driver, payload.driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")

    evt = TripEvent(
        driver_id=payload.driver_id,
        timestamp=payload.timestamp or datetime.utcnow(),
        latitude=payload.latitude,
        longitude=payload.longitude,
        speed_kph=payload.speed_kph,
        acceleration_mps2=payload.acceleration_mps2,
        event_type=payload.event_type,
        harsh_brake=bool(payload.harsh_brake) if payload.harsh_brake is not None else False,
        harsh_accel=bool(payload.harsh_accel) if payload.harsh_accel is not None else False,
        speeding=bool(payload.speeding) if payload.speeding is not None else bool((payload.speed_kph or 0) > 120),
        nighttime=bool(payload.nighttime) if payload.nighttime is not None else False,
    )
    db.add(evt)
    db.commit()
    db.refresh(evt)
    return evt


@app.get("/drivers/{driver_id}/events", response_model=List[EventOut])
def list_events(driver_id: int, limit: int = 100, db: Session = Depends(get_db)):
    driver = db.get(Driver, driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    q = db.query(TripEvent).filter(TripEvent.driver_id == driver_id).order_by(TripEvent.timestamp.desc()).limit(limit)
    return list(reversed(q.all()))


@app.post("/drivers/{driver_id}/recompute", response_model=PremiumOut)
def recompute(driver_id: int, lookback_days: int = 30, db: Session = Depends(get_db)):
    driver = db.get(Driver, driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    score, _feats = compute_driver_risk_score(db, driver_id=driver_id, lookback_days=lookback_days)
    driver.risk_score = score
    driver.current_premium = compute_premium(driver.base_premium, score)
    db.commit()
    return PremiumOut(
        driver_id=driver_id,
        base_premium=driver.base_premium,
        risk_score=driver.risk_score,
        premium_factor=premium_factor_from_score(driver.risk_score),
        current_premium=driver.current_premium,
    )


@app.get("/drivers/{driver_id}/score", response_model=ScoreOut)
def get_score(driver_id: int, lookback_days: int = 30, db: Session = Depends(get_db)):
    driver = db.get(Driver, driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    score, _feats = compute_driver_risk_score(db, driver_id=driver_id, lookback_days=lookback_days)
    driver.risk_score = score
    db.commit()
    return ScoreOut(driver_id=driver_id, risk_score=score, lookback_days=lookback_days)


@app.get("/drivers/{driver_id}/premium", response_model=PremiumOut)
def get_premium(driver_id: int, db: Session = Depends(get_db)):
    driver = db.get(Driver, driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    factor = premium_factor_from_score(driver.risk_score)
    current = compute_premium(driver.base_premium, driver.risk_score)
    driver.current_premium = current
    db.commit()
    return PremiumOut(
        driver_id=driver_id,
        base_premium=driver.base_premium,
        risk_score=driver.risk_score,
        premium_factor=factor,
        current_premium=current,
    )


@app.get("/drivers/{driver_id}/timeseries", response_model=TimeseriesOut)
def get_timeseries(driver_id: int, hours: int = 24, bucket_minutes: int = 60, db: Session = Depends(get_db)):
    driver = db.get(Driver, driver_id)
    if not driver:
        raise HTTPException(status_code=404, detail="Driver not found")
    since = datetime.utcnow() - timedelta(hours=hours)
    events = (
        db.query(TripEvent)
        .filter(TripEvent.driver_id == driver_id, TripEvent.timestamp >= since)
        .order_by(TripEvent.timestamp.asc())
        .all()
    )
    if not events:
        return TimeseriesOut(driver_id=driver_id, points=[])

    from datetime import timedelta as _td

    bucket = _td(minutes=bucket_minutes)
    buckets = {}
    for e in events:
        key = floor_dt(e.timestamp, bucket)
        buckets.setdefault(key, []).append(e)

    points: list[TimePoint] = []
    for ts, es in sorted(buckets.items(), key=lambda kv: kv[0]):
        n = max(1, len(es))
        avg_speed = sum((ev.speed_kph or 0.0) for ev in es) / n
        speeding_rate = sum(1 for ev in es if ev.speeding) / n
        harsh_brake_rate = sum(1 for ev in es if ev.harsh_brake) / n
        harsh_accel_rate = sum(1 for ev in es if ev.harsh_accel) / n
        night_rate = sum(1 for ev in es if ev.nighttime) / n

        from .risk import compute_risk_score_from_features
        from .pricing import compute_premium as _cp

        feats = {
            "avg_speed": avg_speed,
            "speeding_rate": speeding_rate,
            "harsh_brake_rate": harsh_brake_rate,
            "harsh_accel_rate": harsh_accel_rate,
            "night_rate": night_rate,
        }
        score = compute_risk_score_from_features(feats)
        premium = _cp(driver.base_premium, score)

        points.append(
            TimePoint(
                ts=ts,
                avg_speed=avg_speed,
                speeding_rate=speeding_rate,
                harsh_brake_rate=harsh_brake_rate,
                harsh_accel_rate=harsh_accel_rate,
                night_rate=night_rate,
                risk_score=score,
                premium=premium,
            )
        )

    return TimeseriesOut(driver_id=driver_id, points=points)
@app.get("/", include_in_schema=False)
def dashboard_index():
    return FileResponse("src/static/index.html")

