from __future__ import annotations

import json
import os
from pathlib import Path

import joblib


_PRICING_MODEL = None  # lazy-loaded pricing artifact


def _pricing_model_enabled() -> bool:
    flag = os.getenv("TELEMATICS_USE_ML", "1")
    return flag != "0"


def _load_pricing_model_if_available() -> None:
    global _PRICING_MODEL
    if _PRICING_MODEL is not None:
        return
    if not _pricing_model_enabled():
        return
    path = Path("models/artifacts/pricing_model.joblib")
    if path.exists():
        try:
            _PRICING_MODEL = joblib.load(path)
        except Exception:
            _PRICING_MODEL = None


def premium_factor_from_score(risk_score: float) -> float:
    _load_pricing_model_if_available()
    if _PRICING_MODEL is not None:
        try:
            import numpy as np
            factor = float(_PRICING_MODEL.predict_factor(np.array([float(risk_score)]))[0])
            return float(max(0.6, min(1.5, factor)))
        except Exception:
            pass
    # Heuristic fallback: Linear mapping with caps; 0 -> 0.7x, 100 -> 1.3x
    factor = 0.7 + 0.006 * max(0.0, min(100.0, risk_score))
    return float(max(0.6, min(1.5, factor)))


def compute_premium(base_premium: float, risk_score: float) -> float:
    return round(base_premium * premium_factor_from_score(risk_score), 2)


