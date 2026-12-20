"""
court_classifier.py — Trained Court Predictor
------------------------------------------------
Loads the TF-IDF + Random Forest model trained by train_court_model.py
and predicts the deciding court of a judgment from its opening text.

Used by the Summarize page when the user leaves the Court dropdown empty.
Prediction is only returned when the model is confident enough; otherwise
the caller falls back to letterhead/filename detection.
"""

import os
import threading
import joblib

MODEL_FILE = os.path.join("dataset", "processed", "court_rf_model.joblib")
VECT_FILE  = os.path.join("dataset", "processed", "court_tfidf.joblib")

HEAD_CHARS   = 2500   # same window used at training time
MIN_CONF     = 0.55   # required probability for the top class

_lock    = threading.Lock()
_loaded = None    # (vectorizer, model)


def _load():
    """Load model artifacts once; returns None when unavailable."""
    global _loaded

    if _loaded is not None:
        return _loaded

    with _lock:
        if _loaded is not None:
            return _loaded

        if not (os.path.exists(MODEL_FILE) and os.path.exists(VECT_FILE)):
            print("[court_classifier] Model artifacts missing — run train_court_model.py")
            return None

        try:
            model       = joblib.load(MODEL_FILE)
            vectorizer  = joblib.load(VECT_FILE)
            _loaded = (vectorizer, model)
            print("[court_classifier] Random Forest court model loaded.")
            return _loaded
        except Exception as exc:
            print(f"[court_classifier] Load failed: {exc}")
            return None


def predict_court(text: str, min_conf: float = MIN_CONF) -> str:
    """
    Predict the deciding court of a judgment.

    Returns the court name when the model is confident, else ''.
    """
    loaded = _load()

    if loaded is None:
        return ""

    vectorizer, model = loaded

    head = (text or "")[:HEAD_CHARS].strip()
    if not head:
        return ""

    try:
        features = vectorizer.transform([head])
        proba    = model.predict_proba(features)[0]
        best     = proba.argmax()
        conf     = float(proba[best])

        if conf < min_conf:
            return ""

        return str(model.classes_[best])
    except Exception as exc:
        print(f"[court_classifier] Predict failed: {exc}")
        return ""
