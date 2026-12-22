"""Where trained model files live. Kept separate so ML code does not depend on Django views."""
from pathlib import Path

from django.conf import settings


def models_dir() -> Path:
    path = Path(settings.ML_MODELS_DIR)
    path.mkdir(parents=True, exist_ok=True)
    return path


REVENUE_MODEL_FILE = "revenue_model.joblib"
REVENUE_METRICS_FILE = "revenue_metrics.json"
SENTIMENT_MODEL_FILE = "sentiment_model.joblib"
SENTIMENT_METRICS_FILE = "sentiment_metrics.json"
