import io
import json
import pandas as pd
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile
from sqlalchemy.orm import Session

from ..config import CURRENT_YEAR, SYNTHETIC_HISTORICAL_CSV
from ..database import get_db
from ..investigation import compute_risk_level
from ..ml_pipeline import load_or_train_model, predict_days_to_sell
from ..models import Vehicle
from ..schemas import UploadResponse
from ..seed import get_model_mae

router = APIRouter(prefix="/api/data", tags=["data"])

REQUIRED_COLUMNS = {
    "id",
    "make",
    "model",
    "year",
    "mileage",
    "category",
    "dealership_location",
    "listed_price",
    "comparable_market_median",
    "days_in_inventory",
}


@router.post("/upload", response_model=UploadResponse)
async def upload_inventory_csv(
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    if not file.filename or not file.filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    content = await file.read()
    try:
        df = pd.read_csv(io.BytesIO(content))
    except Exception as exc:
        raise HTTPException(status_code=400, detail=f"Could not parse CSV: {exc}") from exc

    df.columns = [c.strip().lower() for c in df.columns]
    missing_cols = REQUIRED_COLUMNS - set(df.columns)
    if missing_cols:
        raise HTTPException(
            status_code=400,
            detail=f"CSV missing required columns: {', '.join(sorted(missing_cols))}",
        )

    if df.empty:
        raise HTTPException(status_code=400, detail="Uploaded CSV contains no rows.")

    # Fill optional telemetry columns safely
    if "listing_completeness" not in df.columns:
        df["listing_completeness"] = 85.0
    if "photo_count" not in df.columns:
        df["photo_count"] = 8
    if "avg_brightness" not in df.columns:
        df["avg_brightness"] = 135.0
    if "avg_blur_score" not in df.columns:
        df["avg_blur_score"] = 210.0

    hist_df = pd.read_csv(SYNTHETIC_HISTORICAL_CSV) if SYNTHETIC_HISTORICAL_CSV.exists() else pd.DataFrame()
    pipeline, metrics = load_or_train_model(hist_df)
    mae = float(metrics.get("mae", get_model_mae(db)))

    preds = predict_days_to_sell(pipeline, mae, df)

    added = 0
    updated = 0
    errors = []

    for idx, (row, pred) in enumerate(zip(df.to_dict(orient="records"), preds)):
        try:
            vid = str(row["id"]).strip()
            if not vid:
                errors.append(f"Row {idx + 1}: empty id")
                continue

            days_inv = int(row["days_in_inventory"])
            pred_days = float(pred["predicted_days_to_sell"])
            days_beyond = round(days_inv - pred_days, 1)
            risk_level, _ = compute_risk_level(days_inv, pred_days)

            existing = db.query(Vehicle).filter(Vehicle.id == vid).first()
            if existing:
                existing.make = str(row["make"])
                existing.model = str(row["model"])
                existing.year = int(row["year"])
                existing.mileage = int(row["mileage"])
                existing.category = str(row["category"])
                existing.dealership_location = str(row["dealership_location"])
                existing.listed_price = float(row["listed_price"])
                existing.comparable_market_median = float(row["comparable_market_median"])
                existing.days_in_inventory = days_inv
                existing.predicted_days_to_sell = pred_days
                existing.prediction_lower = pred["prediction_lower"]
                existing.prediction_upper = pred["prediction_upper"]
                existing.days_beyond_prediction = days_beyond
                existing.risk_level = risk_level
                existing.listing_completeness = float(row["listing_completeness"])
                existing.photo_count = int(row["photo_count"])
                existing.avg_brightness = float(row["avg_brightness"])
                existing.avg_blur_score = float(row["avg_blur_score"])
                updated += 1
            else:
                v = Vehicle(
                    id=vid,
                    vin=str(row.get("vin") or f"UPLOAD{CURRENT_YEAR}{idx:07d}")[:17],
                    make=str(row["make"]),
                    model=str(row["model"]),
                    trim=str(row.get("trim") or "Standard"),
                    year=int(row["year"]),
                    mileage=int(row["mileage"]),
                    category=str(row["category"]),
                    color=str(row.get("color") or "Graphite Silver"),
                    dealership_location=str(row["dealership_location"]),
                    listed_price=float(row["listed_price"]),
                    comparable_market_median=float(row["comparable_market_median"]),
                    days_in_inventory=days_inv,
                    predicted_days_to_sell=pred_days,
                    prediction_lower=pred["prediction_lower"],
                    prediction_upper=pred["prediction_upper"],
                    days_beyond_prediction=days_beyond,
                    risk_level=risk_level,
                    investigation_status="Action Pending" if risk_level in ("High", "Critical") else "Not Started",
                    listing_completeness=float(row["listing_completeness"]),
                    missing_specs_json=json.dumps([]),
                    description_word_count=int(row.get("description_word_count") or 90),
                    has_service_history=bool(row.get("has_service_history", True)),
                    has_carfax_badge=bool(row.get("has_carfax_badge", True)),
                    photo_count=int(row["photo_count"]),
                    avg_brightness=float(row["avg_brightness"]),
                    avg_blur_score=float(row["avg_blur_score"]),
                    blurry_photo_count=0,
                    low_brightness_count=0,
                    historical_days_to_sell=int(row["historical_days_to_sell"])
                    if pd.notna(row.get("historical_days_to_sell"))
                    else None,
                )
                db.add(v)
                added += 1
        except Exception as exc:
            errors.append(f"Row {idx + 1}: {exc}")

    db.commit()
    return {
        "rows_processed": len(df),
        "vehicles_added": added,
        "vehicles_updated": updated,
        "errors": errors,
    }
