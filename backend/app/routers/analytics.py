import csv
import io
import json
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy.orm import Session

from ..config import DEALERSHIP_LOCATIONS, SYNTHETIC_DATA_NOTICE, VEHICLE_CATEGORIES
from ..database import get_db
from ..models import ModelMetadata, Recommendation, Vehicle
from ..schemas import AnalyticsResponse

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsResponse)
def get_analytics(db: Session = Depends(get_db)):
    vehicles = db.query(Vehicle).all()
    recommendations = db.query(Recommendation).all()
    meta = db.query(ModelMetadata).order_by(ModelMetadata.id.desc()).first()

    # 1. Inventory aging distribution
    aging_buckets = [
        ("0–15d", 0, 15),
        ("16–30d", 16, 30),
        ("31–45d", 31, 45),
        ("46–60d", 46, 60),
        ("61–75d", 61, 75),
        ("76+d", 76, 9999),
    ]
    aging_distribution = []
    for label, lo, hi in aging_buckets:
        sub = [v for v in vehicles if lo <= v.days_in_inventory <= hi]
        aging_distribution.append(
            {
                "range": label,
                "total": len(sub),
                "aging_flagged": sum(1 for v in sub if v.days_beyond_prediction > 0),
            }
        )

    # 2. Average days to sell (predicted vs current lot age) by category
    categories = sorted({v.category for v in vehicles} | set(VEHICLE_CATEGORIES))
    avg_days_by_category = []
    for cat in categories:
        sub = [v for v in vehicles if v.category == cat]
        cnt = len(sub)
        avg_days_by_category.append(
            {
                "category": cat,
                "count": cnt,
                "avg_days_in_inventory": round(sum(v.days_in_inventory for v in sub) / cnt, 1) if cnt else 0.0,
                "avg_predicted_days": round(sum(v.predicted_days_to_sell for v in sub) / cnt, 1) if cnt else 0.0,
            }
        )

    # 3. High-risk (High + Critical) inventory by dealership
    locations = sorted({v.dealership_location for v in vehicles} | set(DEALERSHIP_LOCATIONS))
    high_risk_by_dealership = []
    for loc in locations:
        sub = [v for v in vehicles if v.dealership_location == loc]
        high_cnt = sum(1 for v in sub if v.risk_level == "High")
        crit_cnt = sum(1 for v in sub if v.risk_level == "Critical")
        med_cnt = sum(1 for v in sub if v.risk_level == "Medium")
        low_cnt = sum(1 for v in sub if v.risk_level == "Low")
        high_risk_by_dealership.append(
            {
                "dealership": loc,
                "total": len(sub),
                "low": low_cnt,
                "medium": med_cnt,
                "high": high_cnt,
                "critical": crit_cnt,
                "high_plus_critical": high_cnt + crit_cnt,
            }
        )

    # 4. Price-position analysis (bucketed price diff % vs avg days beyond prediction)
    price_bands = [
        ("< -3% (Value)", -999.0, -3.0),
        ("-3% to +3% (Market)", -3.0, 3.0),
        ("+3% to +7% (Above)", 3.0, 7.0),
        ("+7% to +11% (High)", 7.0, 11.0),
        ("> +11% (Premium)", 11.0, 999.0),
    ]
    price_position_analysis = []
    for label, lo, hi in price_bands:
        sub = []
        for v in vehicles:
            pct = ((v.listed_price - v.comparable_market_median) / max(v.comparable_market_median, 1.0)) * 100.0
            if lo <= pct < hi:
                sub.append((v, pct))
        cnt = len(sub)
        price_position_analysis.append(
            {
                "band": label,
                "vehicle_count": cnt,
                "avg_days_in_inventory": round(sum(v.days_in_inventory for v, _ in sub) / cnt, 1) if cnt else 0.0,
                "avg_days_beyond": round(sum(v.days_beyond_prediction for v, _ in sub) / cnt, 1) if cnt else 0.0,
            }
        )

    # 5. Recommendation completion & status breakdown
    statuses = ["Pending", "Approved", "In Progress", "Completed", "Rejected"]
    rec_total = len(recommendations)
    recommendation_completion = [
        {
            "status": st,
            "count": sum(1 for r in recommendations if r.status == st),
            "percentage": round(
                (sum(1 for r in recommendations if r.status == st) / rec_total) * 100.0, 1
            )
            if rec_total
            else 0.0,
        }
        for st in statuses
    ]

    # 6. Inventory movement over time (derived from lot entry cohorts / age windows over last 8 weeks)
    weeks = [
        ("Wk -7", 50, 999),
        ("Wk -6", 43, 49),
        ("Wk -5", 36, 42),
        ("Wk -4", 29, 35),
        ("Wk -3", 22, 28),
        ("Wk -2", 15, 21),
        ("Wk -1", 8, 14),
        ("Current", 0, 7),
    ]
    inventory_movement_over_time = []
    for label, lo, hi in weeks:
        cohort = [v for v in vehicles if lo <= v.days_in_inventory <= hi]
        healthy = sum(1 for v in cohort if v.risk_level in ("Low", "Medium"))
        at_risk = sum(1 for v in cohort if v.risk_level in ("High", "Critical"))
        inventory_movement_over_time.append(
            {
                "period": label,
                "arrivals_retained": len(cohort),
                "healthy_pace": healthy,
                "aging_at_risk": at_risk,
            }
        )

    feature_importances = []
    if meta:
        try:
            feature_importances = json.loads(meta.feature_importances_json or "[]")
        except json.JSONDecodeError:
            feature_importances = []

    model_info = (
        {
            "model_name": meta.model_name,
            "mae": meta.mae,
            "rmse": meta.rmse,
            "r2_score": meta.r2_score,
            "train_size": meta.train_size,
            "test_size": meta.test_size,
            "feature_importances": feature_importances,
            "is_synthetic": meta.is_synthetic,
        }
        if meta
        else {}
    )

    return {
        "aging_distribution": aging_distribution,
        "avg_days_by_category": avg_days_by_category,
        "high_risk_by_dealership": high_risk_by_dealership,
        "price_position_analysis": price_position_analysis,
        "recommendation_completion": recommendation_completion,
        "inventory_movement_over_time": inventory_movement_over_time,
        "model_info": model_info,
        "synthetic_notice": SYNTHETIC_DATA_NOTICE,
    }


@router.get("/export")
def export_inventory_csv(db: Session = Depends(get_db)):
    vehicles = db.query(Vehicle).order_by(Vehicle.days_beyond_prediction.desc()).all()
    buf = io.StringIO()
    writer = csv.writer(buf)
    writer.writerow(
        [
            "Vehicle ID",
            "VIN",
            "Year",
            "Make",
            "Model",
            "Trim",
            "Category",
            "Mileage",
            "Dealership Location",
            "Listed Price (USD)",
            "Comparable Market Median (USD)",
            "Price Diff (%)",
            "Days in Inventory",
            "Predicted Days to Sell",
            "Days Beyond Prediction",
            "Risk Level",
            "Investigation Status",
            "Listing Completeness (%)",
            "Photo Count",
            "Avg Brightness (OpenCV)",
            "Avg Blur Score (OpenCV)",
            "Historical Days to Sell",
        ]
    )
    for v in vehicles:
        diff_pct = round(((v.listed_price - v.comparable_market_median) / max(v.comparable_market_median, 1.0)) * 100.0, 2)
        writer.writerow(
            [
                v.id,
                v.vin,
                v.year,
                v.make,
                v.model,
                v.trim,
                v.category,
                v.mileage,
                v.dealership_location,
                v.listed_price,
                v.comparable_market_median,
                diff_pct,
                v.days_in_inventory,
                v.predicted_days_to_sell,
                v.days_beyond_prediction,
                v.risk_level,
                v.investigation_status,
                v.listing_completeness,
                v.photo_count,
                v.avg_brightness,
                v.avg_blur_score,
                v.historical_days_to_sell if v.historical_days_to_sell is not None else "",
            ]
        )

    buf.seek(0)
    return StreamingResponse(
        iter([buf.getvalue()]),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=lotlens_inventory_report.csv"},
    )
