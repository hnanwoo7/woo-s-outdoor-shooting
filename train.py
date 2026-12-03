"""사용법: python train.py 서울_ASOS_시간자료.csv [추가CSV ...]"""
import csv
import io
import json
import math
import sys
from datetime import datetime
from pathlib import Path

import joblib
import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, r2_score
from sklearn.model_selection import GridSearchCV, TimeSeriesSplit

from daylight import features

ROOT = Path(__file__).resolve().parent


def observations(paths):
    hours = {}
    for path in paths:
        raw = Path(path).read_bytes()
        try:
            text = raw.decode("utf-8-sig")
        except UnicodeDecodeError:
            text = raw.decode("cp949")
        rows = csv.DictReader(io.StringIO(text))
        required = {"지점", "일시", "전운량(10분위)", "일사(MJ/m2)"}
        if not required.issubset(rows.fieldnames or []):
            raise ValueError(f"{path}: 필요한 열 {required}")
        for row in rows:
            if row["지점"].strip() != "108":
                continue
            try:
                end = datetime.fromisoformat(row["일시"])
                x = features(end, float(row["전운량(10분위)"]))
                y = float(row["일사(MJ/m2)"])
            except (TypeError, ValueError):
                continue
            if math.isfinite(y) and y >= 0:
                if end in hours and hours[end] != (x, y):
                    raise ValueError(f"같은 시각의 관측값 충돌: {end}")
                hours[end] = (x, y)
    return hours


def main(paths):
    hours = observations(paths)
    dates = sorted({stamp.date() for stamp in hours})
    if len(dates) < 10:
        raise ValueError("주간 관측일이 10일 이상 필요합니다. 여러 계절을 포함하세요.")
    stamps = sorted(hours)
    cutoff = dates[int(len(dates)*0.8)]
    split = next(i for i, t in enumerate(stamps) if t.date() >= cutoff)
    x = np.array([hours[t][0] for t in stamps])
    y = np.array([hours[t][1] for t in stamps])
    models = [(Ridge(), {"alpha": [0.01, 1, 10]}),
              (HistGradientBoostingRegressor(early_stopping=False, random_state=42),
               {"max_leaf_nodes": [7, 15], "l2_regularization": [0, 1]})]
    trials = []
    for estimator, grid in models:
        search = GridSearchCV(estimator, grid, scoring="neg_mean_absolute_error",
                              cv=TimeSeriesSplit(n_splits=3))
        search.fit(x[:split], y[:split])
        print(type(estimator).__name__, search.best_params_, "검증 MAE", -search.best_score_)
        trials.append(search)
    model = max(trials, key=lambda trial: trial.best_score_).best_estimator_
    pred = np.maximum(0, model.predict(x[split:]))
    print(json.dumps(dict(test_start=str(cutoff), train_rows=split, test_rows=len(y)-split,
                          r2=r2_score(y[split:], pred), mae=mean_absolute_error(y[split:], pred))))
    joblib.dump(model, ROOT / "daylight.joblib")


if __name__ == "__main__":
    main(sys.argv[1:])
