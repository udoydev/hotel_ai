"""AI-003: daily revenue forecasting trained by us (baseline vs Linear Regression vs Random Forest).

Data: a bookings CSV in the public 'Hotel Booking Demand' layout (Antonio, Almeida & Nunes, 2019).
Revenue attributed to each ARRIVAL date = ADR x nights, for non-cancelled bookings.
Evaluation uses a chronological split (the last 20% of days are the test set)."""
import json
from datetime import timedelta

import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder

from .paths import REVENUE_METRICS_FILE, REVENUE_MODEL_FILE, models_dir

SEED = 42
LAGS = (7, 14, 28)
HISTORY_NEEDED = max(LAGS)
REQUIRED_COLUMNS = ["is_canceled", "arrival_date_year", "arrival_date_month",
                    "arrival_date_day_of_month", "stays_in_weekend_nights", "stays_in_week_nights", "adr"]
CAT_FEATURES = ["dow", "month"]
NUM_FEATURES = ["day_of_year", "lag_7", "lag_14", "lag_28", "roll_mean_7", "roll_mean_28"]
FEATURES = CAT_FEATURES + NUM_FEATURES


def daily_revenue_from_bookings(df, hotel=None):
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"CSV is missing required columns: {missing}")
    if hotel and "hotel" in df.columns:
        df = df[df["hotel"] == hotel]
    df = df[df["is_canceled"] == 0].copy()
    if df.empty:
        raise ValueError("No non-cancelled bookings found after filtering.")
    df["arrival"] = pd.to_datetime(
        df["arrival_date_year"].astype(str) + "-" + df["arrival_date_month"].astype(str)
        + "-" + df["arrival_date_day_of_month"].astype(str), format="%Y-%B-%d")
    df["nights"] = df["stays_in_weekend_nights"] + df["stays_in_week_nights"]
    df["revenue"] = df["adr"].clip(lower=0) * df["nights"]
    series = df.groupby("arrival")["revenue"].sum()
    full = pd.date_range(series.index.min(), series.index.max(), freq="D")
    return series.reindex(full, fill_value=0.0).astype(float)


def _row_features(date, history):
    """Features for `date` from the list `history` of past daily values (oldest first, ending the day before)."""
    h = np.asarray(history, dtype=float)
    return {
        "dow": int(date.dayofweek), "month": int(date.month), "day_of_year": int(date.dayofyear),
        "lag_7": h[-7], "lag_14": h[-14], "lag_28": h[-28],
        "roll_mean_7": h[-7:].mean(), "roll_mean_28": h[-28:].mean(),
    }


def make_feature_frame(series):
    rows, idx, target = [], [], []
    values = series.values
    for i in range(HISTORY_NEEDED, len(series)):
        rows.append(_row_features(series.index[i], values[:i]))
        idx.append(series.index[i])
        target.append(values[i])
    return pd.DataFrame(rows, index=idx), pd.Series(target, index=idx)


def _make_model(kind):
    pre = ColumnTransformer([("cat", OneHotEncoder(handle_unknown="ignore"), CAT_FEATURES)],
                            remainder="passthrough")
    reg = LinearRegression() if kind == "linear_regression" else RandomForestRegressor(
        n_estimators=300, min_samples_leaf=2, random_state=SEED, n_jobs=-1)
    return Pipeline([("pre", pre), ("reg", reg)])


def _scores(y_true, y_pred):
    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    nz = y_true != 0
    mape = float(np.mean(np.abs((y_true[nz] - y_pred[nz]) / y_true[nz])) * 100) if nz.any() else None
    return {
        "MAE": round(float(mean_absolute_error(y_true, y_pred)), 2),
        "RMSE": round(float(np.sqrt(mean_squared_error(y_true, y_pred))), 2),
        "R2": round(float(r2_score(y_true, y_pred)), 4),
        "MAPE_percent_nonzero_days": None if mape is None else round(mape, 2),
    }


def train_and_evaluate(series, *, data_source, source_name="", test_fraction=0.2):
    if len(series) < HISTORY_NEEDED + 60:
        raise ValueError("Need at least ~3 months of daily data to train and evaluate.")
    X, y = make_feature_frame(series)
    cut = int(len(X) * (1 - test_fraction))
    X_tr, X_te, y_tr, y_te = X.iloc[:cut], X.iloc[cut:], y.iloc[:cut], y.iloc[cut:]

    results = {"baseline_same_weekday_last_week": _scores(y_te, X_te["lag_7"])}
    fitted = {}
    for kind in ("linear_regression", "random_forest"):
        m = _make_model(kind).fit(X_tr[FEATURES], y_tr)
        results[kind] = _scores(y_te, m.predict(X_te[FEATURES]))
        fitted[kind] = m
    best = min(fitted, key=lambda k: results[k]["RMSE"])
    final = _make_model(best).fit(X[FEATURES], y)  # refit on all data for serving

    metrics = {
        "data_source": data_source, "source_name": source_name, "random_seed": SEED,
        "split": "chronological (last 20% of days held out)",
        "train_days": len(X_tr), "test_days": len(X_te),
        "date_range": [str(series.index.min().date()), str(series.index.max().date())],
        "test_results": results, "selected_model": best,
        "selected_beats_baseline_on_RMSE": results[best]["RMSE"] < results["baseline_same_weekday_last_week"]["RMSE"],
        "note": "One-step-ahead evaluation (true recent history is available). Multi-day forecasts are recursive and less accurate.",
    }
    if data_source != "real":
        metrics["warning"] = "Trained on SYNTHETIC data - metrics are a pipeline check, not evidence of real forecasting skill."
    artifact = {
        "model": final, "model_name": best, "features": FEATURES,
        "history_tail": [float(v) for v in series.values[-HISTORY_NEEDED:]],
        "last_date": str(series.index[-1].date()), "metrics": metrics,
    }
    return artifact, metrics


def save(artifact, metrics):
    d = models_dir()
    joblib.dump(artifact, d / REVENUE_MODEL_FILE)
    (d / REVENUE_METRICS_FILE).write_text(json.dumps(metrics, indent=2), encoding="utf-8")


def load_artifact():
    path = models_dir() / REVENUE_MODEL_FILE
    return joblib.load(path) if path.exists() else None


def load_metrics():
    path = models_dir() / REVENUE_METRICS_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def forecast(artifact, days):
    """Recursive multi-day forecast from the history stored with the model."""
    history = list(artifact["history_tail"])
    date = pd.Timestamp(artifact["last_date"])
    out = []
    for _ in range(days):
        date = date + timedelta(days=1)
        row = pd.DataFrame([_row_features(date, history)])[artifact["features"]]
        pred = max(float(artifact["model"].predict(row)[0]), 0.0)
        history.append(pred)
        out.append({"date": str(date.date()), "predicted_revenue": round(pred, 2)})
    return out
