import cv2
import numpy as np
import pandas as pd

from app.image_analyzer import analyze_image_file, summarize_vehicle_images
from app.investigation import compute_risk_level
from app.ml_pipeline import FEATURE_COLUMNS, prepare_feature_frame


def test_compute_risk_level_boundaries():
    low_level, _ = compute_risk_level(days_in_inventory=20, predicted_days=22.0)
    assert low_level == "Low"

    med_level, _ = compute_risk_level(days_in_inventory=25, predicted_days=22.0)
    assert med_level == "Medium"

    high_level, _ = compute_risk_level(days_in_inventory=32, predicted_days=22.0)
    assert high_level == "High"

    crit_level, _ = compute_risk_level(days_in_inventory=45, predicted_days=24.0)
    assert crit_level == "Critical"


def test_prepare_feature_frame_prevents_days_in_inventory_leakage():
    df = pd.DataFrame(
        [
            {
                "year": 2022,
                "mileage": 31000,
                "listed_price": 30000.0,
                "comparable_market_median": 28000.0,
                "listing_completeness": 90.0,
                "photo_count": 8,
                "avg_brightness": 140.0,
                "avg_blur_score": 250.0,
                "make": "Toyota",
                "category": "SUV",
                "dealership_location": "Metro North",
                "days_in_inventory": 99,  # potential leakage column
            }
        ]
    )
    features = prepare_feature_frame(df)
    assert list(features.columns) == FEATURE_COLUMNS
    assert "days_in_inventory" not in features.columns
    assert round(float(features.iloc[0]["price_diff_pct"]), 2) == 7.14


def test_image_analyzer_detects_dark_and_sharp_images(tmp_path):
    # Sharp, bright synthetic checkerboard image
    bright_img = np.full((120, 160, 3), 180, dtype=np.uint8)
    bright_img[20:100:4, 20:140:4] = 40
    bright_path = tmp_path / "bright_sharp.jpg"
    cv2.imwrite(str(bright_path), bright_img)

    bright_metrics = analyze_image_file(bright_path)
    assert bright_metrics["width"] == 160
    assert bright_metrics["height"] == 120
    assert bright_metrics["is_low_brightness"] is False
    assert bright_metrics["is_blurry"] is False

    # Dark, flat (blurry) image
    dark_img = np.full((120, 160, 3), 35, dtype=np.uint8)
    dark_path = tmp_path / "dark_blur.jpg"
    cv2.imwrite(str(dark_path), dark_img)

    dark_metrics = analyze_image_file(dark_path)
    assert dark_metrics["is_low_brightness"] is True
    assert dark_metrics["is_blurry"] is True

    summary = summarize_vehicle_images([bright_metrics, dark_metrics])
    assert summary["photo_count"] == 2
    assert summary["blurry_photo_count"] == 1
    assert summary["low_brightness_count"] == 1

    # Empty image list and missing file handling
    empty_summary = summarize_vehicle_images([])
    assert empty_summary["photo_count"] == 0

    missing_metrics = analyze_image_file(tmp_path / "missing.jpg")
    assert missing_metrics["is_blurry"] is True
    assert missing_metrics["is_low_brightness"] is True
