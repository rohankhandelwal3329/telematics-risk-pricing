from __future__ import annotations

import json
import sys
from pathlib import Path

from sqlalchemy.orm import Session

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from src.db import SessionLocal
from models.feature_extraction import build_features_dataframe
from models.pricing_model import train_from_dataframe


def main() -> None:
    with SessionLocal() as db:  # type: Session
        df = build_features_dataframe(db, lookback_days=30)
    model, metrics = train_from_dataframe(df)
    out_dir = ROOT / "models" / "artifacts"
    out_dir.mkdir(parents=True, exist_ok=True)
    model_path = out_dir / "pricing_model.joblib"
    model.save(model_path)
    (out_dir / "pricing_metrics.json").write_text(json.dumps(metrics, indent=2))
    print("Saved pricing model to", model_path)
    print("Metrics:", metrics)


if __name__ == "__main__":
    main()


