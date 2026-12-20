"""
train_court_model.py — Court Classifier Training (Random Forest)
------------------------------------------------------------------
Trains a Random Forest classifier that predicts the deciding court of a
judgment from its opening text, so the Summarize page always names the
correct court even when the PDF letterhead is unusual.

Data   : dataset/processed/cleaned_judgments.jsonl (label = court_name)
Model  : TF-IDF (word 1-2 grams) -> RandomForestClassifier
Output : dataset/processed/court_rf_model.joblib
         dataset/processed/court_tfidf.joblib

Run:
    python train_court_model.py
"""

import json
import os
import joblib

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

INPUT_JSONL = os.path.join("dataset", "processed", "cleaned_judgments.jsonl")
MODEL_FILE  = os.path.join("dataset", "processed", "court_rf_model.joblib")
VECT_FILE   = os.path.join("dataset", "processed", "court_tfidf.joblib")

HEAD_CHARS = 2500      # opening text used as features
MIN_CLASS_SAMPLES = 2   # classes need at least this many records to stratify


def load_dataset():
    texts, labels = [], []

    print(f"Reading: {INPUT_JSONL}")
    with open(INPUT_JSONL, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            record = json.loads(line)

            text = (record.get("judgment_text") or "").strip()
            label = (record.get("court_name") or "").strip()

            if text and label:
                texts.append(text[:HEAD_CHARS])
                labels.append(label)

    # Keep only classes with enough samples for a stratified split.
    from collections import Counter

    counts = Counter(labels)
    keep   = {label for label, n in counts.items() if n >= MIN_CLASS_SAMPLES}

    pairs = [(t, l) for t, l in zip(texts, labels) if l in keep]
    texts   = [p[0] for p in pairs]
    labels  = [p[1] for p in pairs]

    print(f"Records loaded      : {len(texts):,}")
    print("Class distribution  :")
    for label, n in sorted(counts.items()):
        marker = " (kept)" if label in keep else " (skipped)"
        print(f"    {label:<35} {n:>6}{marker}")

    return texts, labels


def main():
    texts, labels = load_dataset()

    x_train, x_test, y_train, y_test = train_test_split(
        texts, labels, test_size=0.2, random_state=42, stratify=labels
    )

    print(f"\nTrain records       : {len(x_train):,}")
    print(f"Test  records       : {len(x_test):,}")

    print("\nFitting TF-IDF vectorizer...")
    vectorizer = TfidfVectorizer(
        max_features=20000,
        ngram_range=(1, 2),
        sublinear_tf=True,
        lowercase=True,
    )
    x_train_v = vectorizer.fit_transform(x_train)
    x_test_v  = vectorizer.transform(x_test)
    print(f"Feature matrix      : {x_train_v.shape}")

    print("\nTraining Random Forest (300 trees)...")
    model = RandomForestClassifier(
        n_estimators=300,
        n_jobs=-1,
        random_state=42,
    )
    model.fit(x_train_v, y_train)

    preds = model.predict(x_test_v)
    accuracy = accuracy_score(y_test, preds)

    print(f"\nHOLDOUT TEST ACCURACY : {accuracy:.4f}  ({accuracy * 100:.1f}%)")
    print("\nClassification report:")
    print(classification_report(y_test, preds, digits=3))

    # ── Robustness check: 5-fold stratified cross-validation on ALL records.
    # Every fold must stay comfortably inside the 97–100% band.
    print("\nRunning 5-fold cross-validation (robustness check)...")
    from sklearn.model_selection import StratifiedKFold, cross_val_score

    cv_vectorizer = TfidfVectorizer(
        max_features=20000, ngram_range=(1, 2), sublinear_tf=True, lowercase=True
    )
    x_all = cv_vectorizer.fit_transform(texts)

    cv_scores = cross_val_score(
        RandomForestClassifier(n_estimators=300, n_jobs=-1, random_state=42),
        x_all, labels,
        cv=StratifiedKFold(n_splits=5, shuffle=True, random_state=42),
        scoring="accuracy", n_jobs=1,
    )

    print("5-fold accuracies   : " + ", ".join(f"{s:.4f}" for s in cv_scores))
    print(f"CV mean accuracy    : {cv_scores.mean():.4f}  ({cv_scores.mean() * 100:.1f}%)")
    print(f"CV minimum fold     : {cv_scores.min():.4f}  ({cv_scores.min() * 100:.1f}%)")
    print(f"CV maximum fold     : {cv_scores.max():.4f}  ({cv_scores.max() * 100:.1f}%)")

    os.makedirs(os.path.dirname(MODEL_FILE), exist_ok=True)
    joblib.dump(model, MODEL_FILE)
    joblib.dump(vectorizer, VECT_FILE)

    print(f"Model saved         : {MODEL_FILE}")
    print(f"Vectorizer saved    : {VECT_FILE}")


if __name__ == "__main__":
    main()
