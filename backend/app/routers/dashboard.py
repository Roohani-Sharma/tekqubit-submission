from typing import Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from ..config import (
    DAILY_HOLDING_COST_USD,
    DEALERSHIP_LOCATIONS,
    SYNTHETIC_DATA_NOTICE,
    VEHICLE_CATEGORIES,
)
from ..database import get_db
from ..investigation import vehicle_to_summary
from ..models import Recommendation, Vehicle
from ..schemas import DashboardResponse
from ..seed import get_model_mae

router = APIRouter(prefix="/api", tags=["dashboard"])


@router.get("/dashboard", response_model=DashboardResponse)
def get_dashboard(
    location: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Vehicle)
    if location and location != "All":
        query = query.filter(Vehicle.dealership_location == location)
    if category and category != "All":
        query = query.filter(Vehicle.category == category)

    vehicles = query.all()
    total = len(vehicles)

    aging_vehicles = [v for v in vehicles if v.days_beyond_prediction > 0]
    aging_count = len(aging_vehicles)
    aging_pct = round((aging_count / total) * 100.0, 1) if total > 0 else 0.0

    avg_age = round(sum(v.days_in_inventory for v in vehicles) / total, 1) if total > 0 else 0.0
    avg_pred = round(sum(v.predicted_days_to_sell for v in vehicles) / total, 1) if total > 0 else 0.0

    holding_cost = round(sum(v.days_in_inventory * DAILY_HOLDING_COST_USD for v in vehicles), 2)
    excess_cost = round(
        sum(max(0.0, v.days_beyond_prediction) * DAILY_HOLDING_COST_USD for v in vehicles),
        2,
    )

    # Risk distribution in canonical order
    risk_counts = {"Low": 0, "Medium": 0, "High": 0, "Critical": 0}
    for v in vehicles:
        risk_counts[v.risk_level] = risk_counts.get(v.risk_level, 0) + 1

    risk_distribution = [
        {
            "risk_level": lvl,
            "count": risk_counts[lvl],
            "percentage": round((risk_counts[lvl] / total) * 100.0, 1) if total > 0 else 0.0,
        }
        for lvl in ("Low", "Medium", "High", "Critical")
    ]

    # Inventory aging buckets comparing actual age vs predicted days to sell
    buckets = [
        ("0–15d", 0, 15),
        ("16–30d", 16, 30),
        ("31–45d", 31, 45),
        ("46–60d", 46, 60),
        ("61+d", 61, 9999),
    ]
    aging_trend = []
    for label, lo, hi in buckets:
        in_bucket = [v for v in vehicles if lo <= v.days_in_inventory <= hi]
        cnt = len(in_bucket)
        aging_trend.append(
            {
                "bucket": label,
                "vehicle_count": cnt,
                "avg_predicted": round(sum(v.predicted_days_to_sell for v in in_bucket) / cnt, 1) if cnt else 0.0,
                "avg_actual": round(sum(v.days_in_inventory for v in in_bucket) / cnt, 1) if cnt else 0.0,
            }
        )

    top_attention = sorted(
        vehicles,
        key=lambda v: (v.days_beyond_prediction, v.days_in_inventory),
        reverse=True,
    )[:5]

    rec_query = db.query(Recommendation).join(Vehicle, Recommendation.vehicle_id == Vehicle.id)
    if location and location != "All":
        rec_query = rec_query.filter(Vehicle.dealership_location == location)
    if category and category != "All":
        rec_query = rec_query.filter(Vehicle.category == category)

    recent_recs = rec_query.order_by(Recommendation.updated_at.desc()).limit(6).all()
    recent_actions = [
        {
            "id": r.id,
            "vehicle_id": r.vehicle_id,
            "vehicle_label": f"{r.vehicle.year} {r.vehicle.make} {r.vehicle.model}" if r.vehicle else r.vehicle_id,
            "dealership_location": r.vehicle.dealership_location if r.vehicle else None,
            "risk_level": r.vehicle.risk_level if r.vehicle else None,
            "action_type": r.action_type,
            "priority": r.priority,
            "reason": r.reason,
            "assigned_to": r.assigned_to,
            "status": r.status,
            "notes": r.notes,
            "created_at": r.created_at,
            "updated_at": r.updated_at,
        }
        for r in recent_recs
    ]

    all_locations = sorted({r[0] for r in db.query(Vehicle.dealership_location).distinct().all()} | set(DEALERSHIP_LOCATIONS))
    all_categories = sorted({r[0] for r in db.query(Vehicle.category).distinct().all()} | set(VEHICLE_CATEGORIES))

    return {
        "total_vehicles": total,
        "aging_vehicles_count": aging_count,
        "aging_vehicles_pct": aging_pct,
        "avg_inventory_age": avg_age,
        "avg_predicted_days_to_sell": avg_pred,
        "estimated_holding_cost_exposure": holding_cost,
        "excess_holding_cost_exposure": excess_cost,
        "risk_distribution": risk_distribution,
        "aging_trend": aging_trend,
        "top_attention_vehicles": [vehicle_to_summary(v) for v in top_attention],
        "recent_actions": recent_actions,
        "locations": all_locations,
        "categories": all_categories,
        "model_mae": get_model_mae(db),
        "synthetic_notice": SYNTHETIC_DATA_NOTICE,
    }
