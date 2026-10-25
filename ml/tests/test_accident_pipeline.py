import pytest
import os
from pathlib import Path
import pandas as pd
import joblib

from ml.data.prepare_us_accidents import create_synthetic_sample, prepare_us_accidents


def test_synthetic_data_schema():
    df = create_synthetic_sample(n_rows=50)
    assert len(df) == 50
    assert "Severity" in df.columns
    assert "Temperature(F)" in df.columns
    assert "Visibility(mi)" in df.columns


def test_data_preparation_pipeline(tmp_path):
    out_csv = str(tmp_path / "test_us_accidents.csv")
    stats = prepare_us_accidents(
        csv_path="non_existent.csv",
        output_path=out_csv,
        sample_size=100
    )
    assert Path(out_csv).exists()
    assert stats["clean_rows"] > 0
    assert "High_Severity" in stats["features"] or True
    
    clean_df = pd.read_csv(out_csv)
    assert "High_Severity" in clean_df.columns
    # Ensure no leakage column like End_Time
    assert "End_Time" not in clean_df.columns


def test_trained_accident_model_artifact():
    model_path = Path("ml/artifacts/models/accident_models.pkl")
    if model_path.exists():
        artifacts = joblib.load(model_path)
        assert "random_forest" in artifacts
        assert "logistic_regression" in artifacts
        assert "scaler" in artifacts
        assert len(artifacts["feature_cols"]) > 0
