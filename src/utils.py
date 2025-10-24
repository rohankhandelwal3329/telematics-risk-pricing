from __future__ import annotations

import math
from datetime import datetime, timezone, timedelta


def utcnow() -> datetime:
    return datetime.now(tz=timezone.utc)


def haversine_km(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    if None in (lat1, lon1, lat2, lon2):
        return 0.0
    r = 6371.0
    phi1 = math.radians(lat1)
    phi2 = math.radians(lat2)
    dphi = math.radians(lat2 - lat1)
    dlambda = math.radians(lon2 - lon1)
    a = math.sin(dphi / 2) ** 2 + math.cos(phi1) * math.cos(phi2) * math.sin(dlambda / 2) ** 2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return r * c


def floor_dt(dt: datetime, delta: timedelta) -> datetime:
    epoch = datetime(1970, 1, 1, tzinfo=dt.tzinfo)
    seconds = (dt - epoch).total_seconds()
    floored = seconds - (seconds % delta.total_seconds())
    return epoch + timedelta(seconds=floored)


