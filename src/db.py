from __future__ import annotations

import os
from datetime import datetime

from sqlalchemy import Boolean, Column, DateTime, Float, ForeignKey, Integer, String, create_engine, event as sa_event
from sqlalchemy.orm import declarative_base, relationship, scoped_session, sessionmaker


DATABASE_URL = os.getenv("TELEMATICS_DATABASE_URL", "sqlite:///./telematics.db")


engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if DATABASE_URL.startswith("sqlite") else {},
    pool_pre_ping=True,
)

SessionLocal = scoped_session(sessionmaker(autocommit=False, autoflush=False, bind=engine))

Base = declarative_base()


class Driver(Base):
    __tablename__ = "drivers"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(200), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    base_premium = Column(Float, default=100.0, nullable=False)
    current_premium = Column(Float, default=100.0, nullable=False)
    risk_score = Column(Float, default=50.0, nullable=False)  # 0 (low risk) - 100 (high risk)

    events = relationship("TripEvent", back_populates="driver", cascade="all, delete-orphan")


class TripEvent(Base):
    __tablename__ = "trip_events"

    id = Column(Integer, primary_key=True, index=True)
    driver_id = Column(Integer, ForeignKey("drivers.id"), index=True, nullable=False)

    timestamp = Column(DateTime, default=datetime.utcnow, index=True, nullable=False)
    latitude = Column(Float, nullable=True)
    longitude = Column(Float, nullable=True)
    speed_kph = Column(Float, nullable=True)
    acceleration_mps2 = Column(Float, nullable=True)

    # Derived/flags
    harsh_brake = Column(Boolean, default=False, nullable=False)
    harsh_accel = Column(Boolean, default=False, nullable=False)
    speeding = Column(Boolean, default=False, nullable=False)
    nighttime = Column(Boolean, default=False, nullable=False)

    event_type = Column(String(50), nullable=True)

    created_at = Column(DateTime, default=datetime.utcnow, nullable=False)

    driver = relationship("Driver", back_populates="events")


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


