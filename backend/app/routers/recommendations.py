from datetime import datetime, timezone
from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session

from ..database import get_db
from ..models import Recommendation, Vehicle
from ..schemas import RecommendationCreate, RecommendationOut, RecommendationUpdate

router = APIRouter(prefix="/api/recommendations", tags=["recommendations"])


def _serialize_rec(r: Recommendation) -> dict:
    return {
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


@router.get("", response_model=List[RecommendationOut])
def list_recommendations(
    status: Optional[str] = Query(default=None),
    priority: Optional[str] = Query(default=None),
    vehicle_id: Optional[str] = Query(default=None),
    db: Session = Depends(get_db),
):
    query = db.query(Recommendation)
    if status and status != "All":
        query = query.filter(Recommendation.status == status)
    if priority and priority != "All":
        query = query.filter(Recommendation.priority == priority)
    if vehicle_id:
        query = query.filter(Recommendation.vehicle_id == vehicle_id)

    recs = query.order_by(Recommendation.created_at.desc(), Recommendation.id.desc()).all()
    return [_serialize_rec(r) for r in recs]


@router.post("", response_model=RecommendationOut, status_code=201)
def create_recommendation(payload: RecommendationCreate, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.id == payload.vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail=f"Vehicle {payload.vehicle_id} not found")

    rec = Recommendation(
        vehicle_id=payload.vehicle_id,
        action_type=payload.action_type,
        priority=payload.priority,
        reason=payload.reason,
        assigned_to=payload.assigned_to or "Unassigned",
        status="Pending",
        notes=payload.notes or "",
    )
    db.add(rec)

    if vehicle.investigation_status in ("Not Started", "In Review"):
        vehicle.investigation_status = "Action Pending"

    db.commit()
    db.refresh(rec)
    return _serialize_rec(rec)


@router.patch("/{rec_id}", response_model=RecommendationOut)
def update_recommendation(
    rec_id: int,
    payload: RecommendationUpdate,
    db: Session = Depends(get_db),
):
    rec = db.query(Recommendation).filter(Recommendation.id == rec_id).first()
    if not rec:
        raise HTTPException(status_code=404, detail=f"Recommendation {rec_id} not found")

    if payload.status is not None:
        rec.status = payload.status
    if payload.priority is not None:
        rec.priority = payload.priority
    if payload.assigned_to is not None:
        rec.assigned_to = payload.assigned_to
    if payload.notes is not None:
        rec.notes = payload.notes

    rec.updated_at = datetime.now(timezone.utc)

    # Sync vehicle investigation status based on active recommendations
    if rec.vehicle:
        if rec.status in ("Approved", "In Progress"):
            rec.vehicle.investigation_status = "Action Taken"
        elif rec.status == "Completed":
            remaining = (
                db.query(Recommendation)
                .filter(
                    Recommendation.vehicle_id == rec.vehicle_id,
                    Recommendation.id != rec.id,
                    Recommendation.status.in_(["Pending", "Approved", "In Progress"]),
                )
                .count()
            )
            rec.vehicle.investigation_status = "Resolved" if remaining == 0 else "Action Taken"

    db.commit()
    db.refresh(rec)
    return _serialize_rec(rec)
