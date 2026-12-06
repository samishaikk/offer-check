import json
from datetime import datetime, timezone
from pathlib import Path

import joblib
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, precision_recall_fscore_support, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline

from detection.normalize import normalize_text
from scripts.evaluate_golden import load_golden

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "raw" / "fake_job_postings.csv"
MODEL_DIR = ROOT / "models"
VERSION = "2026.12.1"
TEXT_COLUMNS = ["title", "company_profile", "description", "requirements", "benefits"]
THRESHOLD = 0.5


def load_dataset() -> tuple[pd.Series, pd.Series]:
    df = pd.read_csv(DATA)
    text = df[TEXT_COLUMNS].fillna("").astype(str).agg(" ".join, axis=1).map(normalize_text)
    return text, df["fraudulent"].astype(int)


def build_pipeline() -> Pipeline:
    return Pipeline(
        [
            (
                "tfidf",
                TfidfVectorizer(
                    lowercase=True,
                    ngram_range=(1, 2),
                    min_df=2,
                    max_features=50_000,
                    sublinear_tf=True,
                ),
            ),
            ("clf", LogisticRegression(class_weight="balanced", max_iter=1000)),
        ]
    )


def top_words(model: Pipeline, n: int = 15) -> tuple[list[str], list[str]]:
    vocab = model.named_steps["tfidf"].get_feature_names_out()
    coefs = model.named_steps["clf"].coef_[0]
    order = coefs.argsort()
    return [str(vocab[i]) for i in order[::-1][:n]], [str(vocab[i]) for i in order[:n]]


def evaluate_on_golden(model: Pipeline) -> dict:
    golden = load_golden()
    texts = [normalize_text(m["text"]) for m in golden]
    labels = [1 if m["label"] == "scam" else 0 for m in golden]
    proba = model.predict_proba(texts)[:, 1]

    print("\nGolden set (real Indian messages), sorted by model probability:")
    for msg, p in sorted(zip(golden, proba), key=lambda pair: -pair[1]):
        print(f"  {msg['id']:<12}{msg['label']:<9}{p:.2f}")

    caught = sum(1 for p, y in zip(proba, labels) if y == 1 and p >= THRESHOLD)
    flagged = sum(1 for p, y in zip(proba, labels) if y == 0 and p >= THRESHOLD)
    return {
        "auc": round(float(roc_auc_score(labels, proba)), 3),
        "scams_caught_at_0_5": f"{caught}/{sum(labels)}",
        "genuine_flagged_at_0_5": f"{flagged}/{len(labels) - sum(labels)}",
    }


def main() -> None:
    X, y = load_dataset()
    print(f"Dataset: {len(y)} postings, {int(y.sum())} fake ({y.mean():.1%})")

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, stratify=y, random_state=42
    )
    model = build_pipeline().fit(X_train, y_train)

    proba = model.predict_proba(X_test)[:, 1]
    pred = (proba >= THRESHOLD).astype(int)
    print("\nHeld-out test split (same dataset):")
    print(classification_report(y_test, pred, target_names=["real", "fake"], digits=3))
    precision, recall, f1, _ = precision_recall_fscore_support(y_test, pred, average="binary")

    golden = evaluate_on_golden(model)
    scam_words, real_words = top_words(model)
    print("\nWords pushing towards FAKE:", ", ".join(scam_words))
    print("Words pushing towards REAL:", ", ".join(real_words))

    metrics = {
        "version": VERSION,
        "trained_at": datetime.now(timezone.utc).isoformat(),
        "dataset": "EMSCAD fake_job_postings.csv",
        "train_size": int(len(y_train)),
        "test_size": int(len(y_test)),
        "test_precision": round(float(precision), 3),
        "test_recall": round(float(recall), 3),
        "test_f1": round(float(f1), 3),
        "test_auc": round(float(roc_auc_score(y_test, proba)), 3),
        "golden": golden,
        "top_fake_words": scam_words,
        "top_real_words": real_words,
    }

    MODEL_DIR.mkdir(exist_ok=True)
    model_path = MODEL_DIR / f"scam_model_{VERSION}.joblib"
    joblib.dump(model, model_path)
    (MODEL_DIR / f"scam_model_{VERSION}.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")
    print(f"\nSaved {model_path.relative_to(ROOT)} ({model_path.stat().st_size / 1_000_000:.1f} MB)")


if __name__ == "__main__":
    main()