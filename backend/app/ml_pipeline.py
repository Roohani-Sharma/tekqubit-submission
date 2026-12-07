from typing import Dict, List, Tuple
import joblib
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.ensemble import GradientBoostingRegressor
from sklearn.metrics import mean_absolute_error, root_mean_squared_error, r2_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

from .config import CURRENT_YEAR, MODEL_PATH

NUMERIC_FEATURES = [
    "vehicle_age",
    "mileage",
    "price_diff_pct",
    "listing_completeness",
    "photo_count",
    "avg_brightness",
    "avg_blur_score",
]

CATEGORICAL_FEATURES = [
    "make",
    "category",
    "dealership_location",
]

FEATURE_COLUMNS = NUMERIC_FEATURES + CATEGORICAL_FEATURES
TARGET_COLUMN = "historical_days_to_sell"


def prepare_feature_frame(df: pd.DataFrame) -> pd.DataFrame:
    """Ensure required ML feature columns exist without leaking days_in_inventory."""
    frame = df.copy()
    if "vehicle_age" not in frame.columns and "year" in frame.columns:
        frame["vehicle_age"] = CURRENT_YEAR - frame["year"].astype(int)
    if "price_diff_pct" not in frame.columns:
        frame["price_diff_pct"] = (
            (frame["listed_price"] - frame["comparable_market_median"])
            / frame["comparable_market_median"].replace(0, 1)
            * 100.0
        )
    return frame[FEATURE_COLUMNS]


def train_and_evaluate_model(historical_df: pd.DataFrame) -> Tuple[Pipeline, Dict]:
    """
    Train a Scikit-learn GradientBoostingRegressor exclusively on historical sold records
    using an 80/20 train/test split to prevent data leakage, evaluated with MAE, RMSE, and R2.
    """
    X = prepare_feature_frame(historical_df)
    y = historical_df[TARGET_COLUMN].astype(float)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    preprocessor = ColumnTransformer(
        transformers=[
            ("num", StandardScaler(), NUMERIC_FEATURES),
            ("cat", OneHotEncoder(handle_unknown="ignore", sparse_output=False), CATEGORICAL_FEATURES),
        ]
    )

    regressor = GradientBoostingRegressor(
        n_estimators=140,
        learning_rate=0.06,
        max_depth=3,
        min_samples_leaf=4,
        random_state=42,
    )

    pipeline = Pipeline(
        steps=[
            ("preprocessor", preprocessor),
            ("regressor", regressor),
        ]
    )

    pipeline.fit(X_train, y_train)
    y_pred_test = pipeline.predict(X_test)

    mae = float(mean_absolute_error(y_test, y_pred_test))
    rmse = float(root_mean_squared_error(y_test, y_pred_test))
    r2 = float(r2_score(y_test, y_pred_test))

    # Extract readable grouped feature importances
    ohe_names = list(
        pipeline.named_steps["preprocessor"]
        .named_transformers_["cat"]
        .get_feature_names_out(CATEGORICAL_FEATURES)
    )
    all_names = NUMERIC_FEATURES + ohe_names
    raw_importances = pipeline.named_steps["regressor"].feature_importances_

    grouped: Dict[str, float] = {}
    for name, imp in zip(all_names, raw_importances):
        base = name
        for cat in CATEGORICAL_FEATURES:
            if name.startswith(f"{cat}_"):
                base = cat
                break
        grouped[base] = grouped.get(base, 0.0) + float(imp)

    feature_importances = [
        {"feature": k.replace("_", " ").title(), "importance": round(v * 100.0, 1)}
        for k, v in sorted(grouped.items(), key=lambda x: x[1], reverse=True)
    ]

    metrics = {
        "model_name": "GradientBoostingRegressor (Scikit-learn)",
        "mae": round(mae, 2),
        "rmse": round(rmse, 2),
        "r2_score": round(r2, 3),
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "feature_importances": feature_importances,
        "is_synthetic": True,
    }

    MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
    joblib.dump({"pipeline": pipeline, "metrics": metrics}, MODEL_PATH)
    return pipeline, metrics


def load_or_train_model(historical_df: pd.DataFrame) -> Tuple[Pipeline, Dict]:
    """Load persisted model artifact or train if missing."""
    if MODEL_PATH.exists():
        bundle = joblib.load(MODEL_PATH)
        return bundle["pipeline"], bundle["metrics"]
    return train_and_evaluate_model(historical_df)


def predict_days_to_sell(
    pipeline: Pipeline,
    mae: float,
    vehicles_df: pd.DataFrame,
) -> List[Dict]:
    """Predict expected days to sell and uncertainty interval (±1.25 * MAE) for active inventory."""
    X = prepare_feature_frame(vehicles_df)
    preds = pipeline.predict(X)
    margin = max(2.5, round(mae * 1.25, 1))

    results = []
    for pred in preds:
        p = round(float(np.clip(pred, 7.0, 90.0)), 1)
        results.append(
            {
                "predicted_days_to_sell": p,
                "prediction_lower": round(max(5.0, p - margin), 1),
                "prediction_upper": round(p + margin, 1),
            }
        )
    return results
