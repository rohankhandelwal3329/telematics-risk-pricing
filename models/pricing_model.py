from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from src.pricing import premium_factor_from_score


class PricingModel:
    def __init__(self):
        self.use_iso = True
        self.iso = IsotonicRegression(out_of_bounds="clip")
        self.lin = LinearRegression()

    def fit(self, risk_scores: np.ndarray, premium_factors: np.ndarray) -> None:
        # Try monotonic mapping; fall back to linear if degenerate
        try:
            self.iso.fit(risk_scores, premium_factors)
            self.use_iso = True
        except Exception:
            self.lin.fit(risk_scores.reshape(-1, 1), premium_factors)
            self.use_iso = False

    def predict_factor(self, risk_scores: np.ndarray) -> np.ndarray:
        if self.use_iso:
            return self.iso.predict(risk_scores)
        return self.lin.predict(risk_scores.reshape(-1, 1))

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        if self.use_iso:
            joblib.dump({"type": "iso", "model": self.iso}, path)
        else:
            joblib.dump({"type": "lin", "model": self.lin}, path)
        meta = {"target": "premium_factor", "input": "risk_score"}
        path.with_suffix(".json").write_text(json.dumps(meta, indent=2))

    @classmethod
    def load(cls, path: Path) -> "PricingModel":
        payload = joblib.load(path)
        m = cls()
        if payload.get("type") == "iso":
            m.iso = payload["model"]
            m.use_iso = True
        else:
            m.lin = payload["model"]
            m.use_iso = False
        return m


def train_from_dataframe(df: pd.DataFrame) -> Tuple[PricingModel, Dict[str, float]]:
    # Build targets using current mapping as a teacher
    risk = df["risk_score_stored"].fillna(0.0).to_numpy()
    teacher = np.array([premium_factor_from_score(float(s)) for s in risk])
    X_train, X_test, y_train, y_test = train_test_split(risk, teacher, test_size=0.25, random_state=42)
    model = PricingModel()
    model.fit(X_train, y_train)
    pred = model.predict_factor(X_test)
    metrics = {
        "r2": float(r2_score(y_test, pred)),
        "mae": float(mean_absolute_error(y_test, pred)),
    }
    return model, metrics


