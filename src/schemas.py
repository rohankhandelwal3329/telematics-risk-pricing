from __future__ import annotations

from datetime import datetime
from typing import Optional

from pydantic import BaseModel, Field


class DriverCreate(BaseModel):
    name: str = Field(..., min_length=1, max_length=200)
    base_premium: float = Field(100.0, ge=0)


class DriverOut(BaseModel):
    id: int
    name: str
    created_at: datetime
    base_premium: float
    current_premium: float
    risk_score: float

    class Config:
        from_attributes = True


class EventIn(BaseModel):
    driver_id: int
    timestamp: Optional[datetime] = None
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    speed_kph: Optional[float] = None
    acceleration_mps2: Optional[float] = None
    event_type: Optional[str] = None

    harsh_brake: Optional[bool] = None
    harsh_accel: Optional[bool] = None
    speeding: Optional[bool] = None
    nighttime: Optional[bool] = None


class EventOut(BaseModel):
    id: int
    driver_id: int
    timestamp: datetime
    latitude: Optional[float]
    longitude: Optional[float]
    speed_kph: Optional[float]
    acceleration_mps2: Optional[float]
    harsh_brake: bool
    harsh_accel: bool
    speeding: bool
    nighttime: bool
    event_type: Optional[str]

    class Config:
        from_attributes = True


class ScoreOut(BaseModel):
    driver_id: int
    risk_score: float
    lookback_days: int


class PremiumOut(BaseModel):
    driver_id: int
    base_premium: float
    risk_score: float
    premium_factor: float
    current_premium: float


class DriverSummary(BaseModel):
    driver: DriverOut
    recent_events: list[EventOut]


class TimePoint(BaseModel):
    ts: datetime
    avg_speed: float
    speeding_rate: float
    harsh_brake_rate: float
    harsh_accel_rate: float
    night_rate: float
    risk_score: float
    premium: float


class TimeseriesOut(BaseModel):
    driver_id: int
    points: list[TimePoint]


