Models
======

Contents
--------
- feature_extraction.py: builds per-driver features from DB
- risk_model.py / train_risk.py: gradient boosting risk scorer
- pricing_model.py / train_pricing.py: monotonic mapping risk->premium factor

Train
-----
Run from project root (after API stored some events):

```powershell
python models/train_risk.py
python models/train_pricing.py
```

Artifacts are saved under `models/artifacts/`.


