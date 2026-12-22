"""AI-004: review sentiment classification (TF-IDF + Logistic Regression, trained by us)."""
import json
import re
from functools import lru_cache

import joblib
import numpy as np
from sklearn.dummy import DummyClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from .paths import SENTIMENT_METRICS_FILE, SENTIMENT_MODEL_FILE, models_dir

LABELS = ["NEGATIVE", "NEUTRAL", "POSITIVE"]
SEED = 42


def clean_text(text):
    text = (text or "").lower()
    text = re.sub(r"http\S+", " ", text)
    return re.sub(r"\s+", " ", text).strip()


def build_pipeline():
    return Pipeline([
        ("tfidf", TfidfVectorizer(preprocessor=clean_text, ngram_range=(1, 2), min_df=2, sublinear_tf=True)),
        ("clf", LogisticRegression(max_iter=1000, class_weight="balanced", random_state=SEED)),
    ])


def train_and_evaluate(texts, labels, *, data_source, test_size=0.2):
    """Stratified hold-out evaluation with a majority-class baseline. Returns (fitted_pipeline, metrics)."""
    labels = [str(l).strip().upper() for l in labels]
    bad = set(labels) - set(LABELS)
    if bad:
        raise ValueError(f"Unknown labels: {sorted(bad)}. Expected {LABELS}.")
    x_tr, x_te, y_tr, y_te = train_test_split(texts, labels, test_size=test_size,
                                              random_state=SEED, stratify=labels)
    baseline = DummyClassifier(strategy="most_frequent").fit(x_tr, y_tr)
    model = build_pipeline().fit(x_tr, y_tr)
    pred = model.predict(x_te)
    report = classification_report(y_te, pred, labels=LABELS, output_dict=True, zero_division=0)
    metrics = {
        "data_source": data_source,
        "random_seed": SEED,
        "n_train": len(x_tr), "n_test": len(x_te),
        "accuracy": round(float(accuracy_score(y_te, pred)), 4),
        "macro_f1": round(float(f1_score(y_te, pred, average="macro")), 4),
        "baseline_majority_accuracy": round(float(accuracy_score(y_te, baseline.predict(x_te))), 4),
        "per_class": {k: {m: round(float(v), 4) for m, v in report[k].items()} for k in LABELS},
        "confusion_matrix": {"labels": LABELS, "matrix": confusion_matrix(y_te, pred, labels=LABELS).tolist()},
    }
    if data_source != "real":
        metrics["warning"] = ("Trained on SYNTHETIC text. Scores reflect templated language and must not be "
                              "presented as real-world performance.")
    final = build_pipeline().fit(texts, labels)  # refit on all data for serving
    return final, metrics


def save(model, metrics):
    d = models_dir()
    joblib.dump(model, d / SENTIMENT_MODEL_FILE)
    (d / SENTIMENT_METRICS_FILE).write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    _load.cache_clear()


@lru_cache(maxsize=1)
def _load(mtime_key):
    path = models_dir() / SENTIMENT_MODEL_FILE
    return joblib.load(path) if path.exists() else None


def load_model():
    path = models_dir() / SENTIMENT_MODEL_FILE
    return _load(path.stat().st_mtime_ns if path.exists() else 0)


def load_metrics():
    path = models_dir() / SENTIMENT_METRICS_FILE
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else None


def classify_text(text):
    """Never raises. Empty text or a missing model gives UNCLASSIFIED."""
    unclassified = {"label": "UNCLASSIFIED", "confidence": None}
    if not text or not str(text).strip():
        return unclassified
    try:
        model = load_model()
        if model is None:
            return unclassified
        proba = model.predict_proba([str(text)])[0]
        idx = int(np.argmax(proba))
        return {"label": str(model.classes_[idx]), "confidence": round(float(proba[idx]), 4)}
    except Exception:
        return unclassified
