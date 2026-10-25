"""
US Accidents Machine Learning Training Script
RoadSafe: AI-Powered Road Damage Detection & Accident Risk Assessment

Trains Scikit-learn models (Random Forest & Logistic Regression) to classify accident severity
from historical roadway, atmospheric, and infrastructural variables.
"""

import os
import sys
import json
import argparse
from pathlib import Path
import joblib
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report, roc_auc_score, confusion_matrix, f1_score

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from ml.data.prepare_us_accidents import prepare_us_accidents


def train_accident_models(
    clean_csv: str,
    models_out: str = str(PROJECT_ROOT / "ml" / "artifacts" / "models" / "accident_models.pkl"),
    report_out: str = str(PROJECT_ROOT / "ml" / "artifacts" / "reports" / "accident_training_report.json"),
    test_size: float = 0.2,
    random_state: int = 42
) -> dict:
    csv_file = Path(clean_csv)
    if not csv_file.exists():
        print(f"Cleaned dataset not found at {clean_csv}. Running preparation pipeline first...")
        prepare_us_accidents(
            csv_path=str(PROJECT_ROOT / "data" / "us_accidents" / "US_Accidents_March23.csv"),
            output_path=str(csv_file),
            sample_size=10000
        )

    print(f"Loading data from: {csv_file}")
    df = pd.read_csv(csv_file)

    # Exclude targets from X
    target_col = "High_Severity"
    ignore_cols = ["Severity", "High_Severity", "ID"]
    feature_cols = [c for c in df.columns if c not in ignore_cols]

    X = df[feature_cols]
    y = df[target_col]

    print(f"Dataset Shape: {X.shape[0]} rows, {X.shape[1]} features")
    print(f"Target distribution:\n{y.value_counts(normalize=True).round(3)}")

    # Stratified split to preserve class imbalance ratios
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=test_size, random_state=random_state, stratify=y
    )

    # Preprocessing: StandardScaler
    scaler = StandardScaler()
    X_train_scaled = scaler.fit_transform(X_train)
    X_test_scaled = scaler.transform(X_test)

    # Model 1: Logistic Regression baseline
    print("\n[1/2] Training Logistic Regression Classifier (class_weight='balanced')...")
    log_reg = LogisticRegression(class_weight="balanced", max_iter=1000, random_state=random_state)
    log_reg.fit(X_train_scaled, y_train)
    y_pred_lr = log_reg.predict(X_test_scaled)
    y_prob_lr = log_reg.predict_proba(X_test_scaled)[:, 1]

    # Model 2: Random Forest Classifier
    print("[2/2] Training Random Forest Classifier (n_estimators=100, class_weight='balanced')...")
    rf = RandomForestClassifier(
        n_estimators=100,
        max_depth=12,
        class_weight="balanced",
        random_state=random_state,
        n_jobs=-1
    )
    rf.fit(X_train, y_train)
    y_pred_rf = rf.predict(X_test)
    y_prob_rf = rf.predict_proba(X_test)[:, 1]

    # Evaluation Metrics
    def compute_metrics(y_true, y_pred, y_prob):
        return {
            "f1_macro": round(float(f1_score(y_true, y_pred, average="macro")), 4),
            "f1_high_severity": round(float(f1_score(y_true, y_pred, pos_label=1)), 4),
            "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
            "confusion_matrix": confusion_matrix(y_true, y_pred).tolist(),
            "classification_report": classification_report(y_true, y_pred, output_dict=True)
        }

    metrics_lr = compute_metrics(y_test, y_pred_lr, y_prob_lr)
    metrics_rf = compute_metrics(y_test, y_pred_rf, y_prob_rf)

    # Feature Importance from Random Forest
    importances = rf.feature_importances_
    sorted_idx = np.argsort(importances)[::-1]
    top_features = [
        {"feature": feature_cols[idx], "importance": round(float(importances[idx]), 4)}
        for idx in sorted_idx[:10]
    ]

    print("\nTop 5 Most Informative Features (Random Forest):")
    for feat in top_features[:5]:
        print(f"  - {feat['feature']}: {feat['importance']:.4f}")

    print(f"\nRandom Forest ROC-AUC:      {metrics_rf['roc_auc']:.4f}")
    print(f"Random Forest F1 (Macro):   {metrics_rf['f1_macro']:.4f}")
    print(f"Logistic Regression ROC-AUC:{metrics_lr['roc_auc']:.4f}")

    # Save artifacts
    artifacts = {
        "scaler": scaler,
        "logistic_regression": log_reg,
        "random_forest": rf,
        "feature_cols": feature_cols,
        "target": target_col
    }

    out_models_path = Path(models_out)
    out_models_path.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump(artifacts, out_models_path)
    print(f"\nSaved trained model bundle to: {out_models_path}")

    report = {
        "dataset_rows": len(df),
        "train_rows": len(X_train),
        "test_rows": len(X_test),
        "feature_names": feature_cols,
        "logistic_regression": metrics_lr,
        "random_forest": metrics_rf,
        "top_feature_importances": top_features,
        "model_artifact": str(out_models_path),
        "target_definition": "High_Severity = 1 (Severity >= 3), 0 (Severity <= 2)"
    }

    out_report_path = Path(report_out)
    out_report_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_report_path, "w") as f:
        json.dump(report, f, indent=2)
    print(f"Saved evaluation metrics report to: {out_report_path}\n")

    return report


def main():
    parser = argparse.ArgumentParser(description="Train accident severity machine learning models.")
    parser.add_argument("--data", default=str(PROJECT_ROOT / "ml" / "artifacts" / "us_accidents_clean.csv"), help="Cleaned CSV.")
    parser.add_argument("--output", default=str(PROJECT_ROOT / "ml" / "artifacts" / "models" / "accident_models.pkl"), help="Trained model path.")
    args = parser.parse_args()

    train_accident_models(clean_csv=args.data, models_out=args.output)


if __name__ == "__main__":
    main()
