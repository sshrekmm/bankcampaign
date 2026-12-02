from pathlib import Path
from typing import Any

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import accuracy_score, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

MODEL_PATH = Path(__file__).resolve().parent / "bankreach_random_forest_model.joblib"


def _detect_delimiter(csv_path: Path) -> str:
    """Detect whether a CSV file uses semicolon or comma as delimiter."""
    with csv_path.open("r", encoding="utf-8") as f:
        sample = f.read(4096)
    return ";" if sample.count(";") >= sample.count(",") else ","


def train_model_from_csv(csv_path: Path) -> dict[str, Any]:
    """
    Freshly train a RandomForestClassifier on the provided CSV dataset,
    compute test-set evaluation metrics, and save the updated model artifact.
    """
    delimiter = _detect_delimiter(csv_path)
    df = pd.read_csv(csv_path, sep=delimiter)

    if "y" not in df.columns:
        raise ValueError("CSV must contain target column 'y' ('yes'/'no' or 1/0).")

    # Normalize target to 0/1
    if pd.api.types.is_numeric_dtype(df["y"]):
        y = df["y"].astype(int)
    else:
        y = df["y"].astype(str).str.strip().str.lower().map({"yes": 1, "no": 0, "1": 1, "0": 0})

    if y.isna().any():
        raise ValueError("Target column 'y' contains unrecognized values (expected 'yes'/'no' or 1/0).")

    excluded_features = ["duration"] if "duration" in df.columns else []
    drop_cols = ["y"] + excluded_features
    X_raw = df.drop(columns=drop_cols)

    # One-hot encode categorical columns
    X_encoded = pd.get_dummies(X_raw)
    feature_columns = list(X_encoded.columns)

    # Stratified split when both classes have at least 2 samples
    stratify_arg = y if y.nunique() > 1 and y.value_counts().min() >= 2 else None
    X_train, X_test, y_train, y_test = train_test_split(
        X_encoded,
        y,
        test_size=0.2,
        random_state=42,
        stratify=stratify_arg,
    )

    clf = RandomForestClassifier(
        n_estimators=100,
        class_weight="balanced",
        random_state=42,
        n_jobs=-1,
    )
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    metrics = {
        "model_name": "Tuned Random Forest",
        "accuracy": round(float(accuracy_score(y_test, y_pred) * 100), 2),
        "precision": round(float(precision_score(y_test, y_pred, zero_division=0) * 100), 2),
        "recall": round(float(recall_score(y_test, y_pred, zero_division=0) * 100), 2),
        "f1_score": round(float(f1_score(y_test, y_pred, zero_division=0) * 100), 2),
        "metric_unit": "percentage",
        "note": f"Freshly trained on {len(df)} rows ({len(X_test)} test samples)",
    }

    artifact = {
        "model": clf,
        "feature_columns": feature_columns,
        "target_mapping": {"no": 0, "yes": 1},
        "excluded_features": excluded_features,
        "model_name": "Tuned Random Forest",
        "metrics": metrics,
    }
    joblib.dump(artifact, MODEL_PATH)
    return artifact
