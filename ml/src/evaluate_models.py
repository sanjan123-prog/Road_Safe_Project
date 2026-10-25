"""
Machine Learning Model Evaluation Script
RoadSafe: AI-Powered Road Damage Detection & Accident Risk Assessment

Evaluates trained US Accidents classifiers on hold-out data and generates comprehensive metrics.
"""

import os
import sys
import json
import argparse
from pathlib import Path
import joblib
import pandas as pd
from sklearn.metrics import accuracy_score, precision_score, recall_score, f1_score, roc_auc_score, confusion_matrix

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent


def evaluate_accident_models(
    models_path: str = str(PROJECT_ROOT / "ml" / "artifacts" / "models" / "accident_models.pkl"),
    data_path: str = str(PROJECT_ROOT / "ml" / "artifacts" / "us_accidents_clean.csv"),
    output_report: str = str(PROJECT_ROOT / "ml" / "artifacts" / "reports" / "accident_model_evaluation.json")
) -> dict:
    models_file = Path(models_path)
    if not models_file.exists():
        raise FileNotFoundError(f"Trained model artifacts not found at: {models_path}. Run train_accident_model.py first.")

    data_file = Path(data_path)
    if not data_file.exists():
        raise FileNotFoundError(f"Cleaned data not found at: {data_path}. Run prepare_us_accidents.py first.")

    artifacts = joblib.load(models_file)
    scaler = artifacts["scaler"]
    log_reg = artifacts["logistic_regression"]
    rf = artifacts["random_forest"]
    feature_cols = artifacts["feature_cols"]

    df = pd.read_csv(data_file)
    X = df[feature_cols]
    y = df["High_Severity"]

    X_scaled = scaler.transform(X)

    # Predictions
    y_pred_rf = rf.predict(X)
    y_prob_rf = rf.predict_proba(X)[:, 1]

    y_pred_lr = log_reg.predict(X_scaled)
    y_prob_lr = log_reg.predict_proba(X_scaled)[:, 1]

    def get_full_metrics(y_true, y_pred, y_prob, model_name):
        return {
            "model_name": model_name,
            "accuracy": round(float(accuracy_score(y_true, y_pred)), 4),
            "precision_macro": round(float(precision_score(y_true, y_pred, average="macro")), 4),
            "recall_macro": round(float(recall_score(y_true, y_pred, average="macro")), 4),
            "f1_macro": round(float(f1_score(y_true, y_pred, average="macro")), 4),
            "roc_auc": round(float(roc_auc_score(y_true, y_prob)), 4),
            "confusion_matrix": confusion_matrix(y_true, y_pred).tolist()
        }

    report = {
        "evaluation_dataset_rows": len(df),
        "target": "High_Severity",
        "random_forest": get_full_metrics(y, y_pred_rf, y_prob_rf, "Random Forest Classifier"),
        "logistic_regression": get_full_metrics(y, y_pred_lr, y_prob_lr, "Logistic Regression"),
        "note": "Evaluated on US Accidents sample. Classifies crash severity based on atmospheric & road attributes."
    }

    out_path = Path(output_report)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with open(out_path, "w") as f:
        json.dump(report, f, indent=2)

    print("\n==========================================")
    print("      Model Evaluation Results Summary    ")
    print("==========================================")
    print(f"Random Forest ROC-AUC:        {report['random_forest']['roc_auc']:.4f}")
    print(f"Random Forest F1 (Macro):     {report['random_forest']['f1_macro']:.4f}")
    print(f"Logistic Regression ROC-AUC:  {report['logistic_regression']['roc_auc']:.4f}")
    print(f"Report saved to:              {out_path}\n")

    return report


def main():
    parser = argparse.ArgumentParser(description="Evaluate trained accident severity models.")
    parser.add_argument("--models", default=str(PROJECT_ROOT / "ml" / "artifacts" / "models" / "accident_models.pkl"), help="Path to models pkl.")
    parser.add_argument("--data", default=str(PROJECT_ROOT / "ml" / "artifacts" / "us_accidents_clean.csv"), help="Cleaned CSV.")
    parser.add_argument("--output", default=str(PROJECT_ROOT / "ml" / "artifacts" / "reports" / "accident_model_evaluation.json"), help="Output report JSON.")
    args = parser.parse_args()

    evaluate_accident_models(args.models, args.data, args.output)


if __name__ == "__main__":
    main()
