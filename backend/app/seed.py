import json
from datetime import datetime, timedelta, timezone
import pandas as pd
from sqlalchemy.orm import Session

from .config import SYNTHETIC_HISTORICAL_CSV, TEAM_MEMBERS
from .data_generator import generate_synthetic_datasets
from .investigation import compute_risk_level, investigate_vehicle
from .ml_pipeline import load_or_train_model, predict_days_to_sell, train_and_evaluate_model
from .models import ModelMetadata, Recommendation, Vehicle, VehicleImage


def get_model_mae(db: Session) -> float:
    meta = db.query(ModelMetadata).order_by(ModelMetadata.id.desc()).first()
    return float(meta.mae) if meta else 3.8


def seed_database_if_empty(db: Session) -> None:
    """Idempotently initialize synthetic datasets, ML model, vehicles, images, and initial recommendations."""
    existing_count = db.query(Vehicle).count()
    if existing_count > 0 and db.query(ModelMetadata).count() > 0:
        return

    inv_df, hist_df, images_by_vehicle = generate_synthetic_datasets(force_regen=False)

    # Train and evaluate ML model strictly on historical sold split
    pipeline, metrics = train_and_evaluate_model(hist_df)

    # Clear partial state if re-seeding
    db.query(Recommendation).delete()
    db.query(VehicleImage).delete()
    db.query(Vehicle).delete()
    db.query(ModelMetadata).delete()
    db.commit()

    db.add(
        ModelMetadata(
            model_name=metrics["model_name"],
            mae=metrics["mae"],
            rmse=metrics["rmse"],
            r2_score=metrics["r2_score"],
            train_size=metrics["train_size"],
            test_size=metrics["test_size"],
            feature_importances_json=json.dumps(metrics["feature_importances"]),
            is_synthetic=True,
        )
    )

    preds = predict_days_to_sell(pipeline, metrics["mae"], inv_df)

    vehicles_created = []
    for row, pred in zip(inv_df.to_dict(orient="records"), preds):
        days_inv = int(row["days_in_inventory"])
        pred_days = float(pred["predicted_days_to_sell"])
        days_beyond = round(days_inv - pred_days, 1)
        risk_level, _ = compute_risk_level(days_inv, pred_days)

        if risk_level == "Critical":
            inv_status = "Action Pending"
        elif risk_level == "High":
            inv_status = "In Review"
        elif risk_level == "Medium":
            inv_status = "Not Started"
        else:
            inv_status = "Resolved" if days_inv <= 12 else "Not Started"

        hist_val = row.get("historical_days_to_sell")
        hist_int = int(hist_val) if pd.notna(hist_val) else None

        v = Vehicle(
            id=row["id"],
            vin=row["vin"],
            make=row["make"],
            model=row["model"],
            trim=row["trim"],
            year=int(row["year"]),
            mileage=int(row["mileage"]),
            category=row["category"],
            color=row["color"],
            dealership_location=row["dealership_location"],
            listed_price=float(row["listed_price"]),
            comparable_market_median=float(row["comparable_market_median"]),
            days_in_inventory=days_inv,
            predicted_days_to_sell=pred_days,
            prediction_lower=pred["prediction_lower"],
            prediction_upper=pred["prediction_upper"],
            days_beyond_prediction=days_beyond,
            risk_level=risk_level,
            investigation_status=inv_status,
            listing_completeness=float(row["listing_completeness"]),
            missing_specs_json=row["missing_specs_json"],
            description_word_count=int(row["description_word_count"]),
            has_service_history=bool(row["has_service_history"]),
            has_carfax_badge=bool(row["has_carfax_badge"]),
            photo_count=int(row["photo_count"]),
            avg_brightness=float(row["avg_brightness"]),
            avg_blur_score=float(row["avg_blur_score"]),
            blurry_photo_count=int(row["blurry_photo_count"]),
            low_brightness_count=int(row["low_brightness_count"]),
            historical_days_to_sell=hist_int,
        )
        db.add(v)
        vehicles_created.append(v)

        for img_meta in images_by_vehicle.get(row["id"], []):
            db.add(
                VehicleImage(
                    vehicle_id=row["id"],
                    filename=img_meta["filename"],
                    url_path=img_meta["url_path"],
                    angle_label=img_meta["angle_label"],
                    brightness=img_meta["brightness"],
                    blur_score=img_meta["blur_score"],
                    width=img_meta["width"],
                    height=img_meta["height"],
                    is_blurry=img_meta["is_blurry"],
                    is_low_brightness=img_meta["is_low_brightness"],
                )
            )

    db.commit()

    # Seed realistic recommendations for aging vehicles + curated scenarios
    now = datetime.now(timezone.utc)
    aged_vehicles = (
        db.query(Vehicle)
        .filter(Vehicle.risk_level.in_(["Critical", "High"]))
        .order_by(Vehicle.days_beyond_prediction.desc())
        .limit(14)
        .all()
    )

    # Ensure INV-1024 and INV-1007 and INV-1042 have meaningful recommendations
    priority_ids = ["INV-1024", "INV-1007", "INV-1042"]
    extra = db.query(Vehicle).filter(Vehicle.id.in_(priority_ids)).all()
    seen = {v.id for v in aged_vehicles}
    for v in extra:
        if v.id not in seen:
            aged_vehicles.append(v)

    status_cycle = ["Pending", "Approved", "In Progress", "Completed", "Pending", "Approved"]
    for idx, v in enumerate(aged_vehicles):
        inv = investigate_vehicle(db, v, metrics["mae"])
        for act_idx, act in enumerate(inv["suggested_actions"][:2]):
            st = status_cycle[(idx + act_idx) % len(status_cycle)]
            if v.id == "INV-1024" and act_idx == 0:
                st = "Pending"
            created = now - timedelta(days=(idx % 6) + 1, hours=act_idx * 3)
            assignee = TEAM_MEMBERS[(idx + act_idx) % len(TEAM_MEMBERS)] if st != "Pending" else "Unassigned"
            note = (
                "Approved during morning inventory standup; awaiting DMS price update."
                if st == "Approved"
                else "Photo team scheduled lot reshoot for tomorrow morning daylight."
                if st == "In Progress"
                else "Updated listing specs and uploaded refreshed photos; monitoring inquiry lift."
                if st == "Completed"
                else ""
            )
            db.add(
                Recommendation(
                    vehicle_id=v.id,
                    action_type=act["action_type"],
                    priority=act["priority"],
                    reason=act["reason"],
                    assigned_to=assignee,
                    status=st,
                    notes=note,
                    created_at=created,
                    updated_at=created + timedelta(hours=2),
                )
            )

        if v.id != "INV-1024":
            v.investigation_status = "Action Taken" if idx % 3 == 0 else "Action Pending"

    db.commit()
