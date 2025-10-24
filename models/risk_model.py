from __future__ import annotations

import json
from pathlib import Path
from typing import Dict, Tuple

import joblib
import numpy as np
import pandas as pd
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import train_test_split

from src.risk import compute_risk_score_from_features


FEATURE_COLS = [
    "avg_speed",
    "speeding_rate",
    "harsh_brake_rate",
    "harsh_accel_rate",
    "night_rate",
    "num_events",
]


class RiskModel:
    def __init__(self):
        self.model = GradientBoostingRegressor(random_state=42)

    def fit(self, X: pd.DataFrame, y: pd.Series) -> None:
        self.model.fit(X[FEATURE_COLS], y)

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        preds = self.model.predict(X[FEATURE_COLS])
        return np.clip(preds, 0.0, 100.0)

    def save(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        joblib.dump(self.model, path)
        meta = {"feature_cols": FEATURE_COLS}
        path.with_suffix(".json").write_text(json.dumps(meta, indent=2))

    @classmethod
    def load(cls, path: Path) -> "RiskModel":
        m = cls()
        m.model = joblib.load(path)
        return m


def train_from_dataframe(df: pd.DataFrame) -> Tuple[RiskModel, Dict[str, float]]:
    # Use stored risk score if available; otherwise, use heuristic as proxy
    y = df.get("risk_score_stored")
    if y is None or y.isna().all():
        y = df.apply(lambda r: compute_risk_score_from_features(r.to_dict()), axis=1)

    X = df[FEATURE_COLS]
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.25, random_state=42)
    model = RiskModel()
    model.fit(X_train, y_train)
    pred = model.predict(X_test)
    metrics = {
        "r2": float(r2_score(y_test, pred)),
        "mae": float(mean_absolute_error(y_test, pred)),
    }
    return model, metrics


