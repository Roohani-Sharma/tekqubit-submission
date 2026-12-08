from typing import List, Optional
from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import or_
from sqlalchemy.orm import Session

from ..database import get_db
from ..investigation import (
    generate_explanation,
    investigate_vehicle,
    vehicle_to_detail,
    vehicle_to_summary,
)
from ..models import Vehicle
from ..schemas import (
    ExplanationResponse,
    InvestigationResponse,
    VehicleDetail,
    VehicleSummary,
)
from ..seed import get_model_mae

router = APIRouter(prefix="/api/vehicles", tags=["vehicles"])


@router.get("", response_model=List[VehicleSummary])
def list_vehicles(
    search: Optional[str] = Query(default=None),
    risk_level: Optional[str] = Query(default=None),
    location: Optional[str] = Query(default=None),
    category: Optional[str] = Query(default=None),
    investigation_status: Optional[str] = Query(default=None),
    sort_by: str = Query(default="days_in_inventory"),
    sort_dir: str = Query(default="desc"),
    db: Session = Depends(get_db),
):
    query = db.query(Vehicle)

    if search and search.strip():
        term = f"%{search.strip()}%"
        query = query.filter(
            or_(
                Vehicle.id.ilike(term),
                Vehicle.make.ilike(term),
                Vehicle.model.ilike(term),
                Vehicle.vin.ilike(term),
            )
        )
    if risk_level and risk_level != "All":
        query = query.filter(Vehicle.risk_level == risk_level)
    if location and location != "All":
        query = query.filter(Vehicle.dealership_location == location)
    if category and category != "All":
        query = query.filter(Vehicle.category == category)
    if investigation_status and investigation_status != "All":
        query = query.filter(Vehicle.investigation_status == investigation_status)

    sort_map = {
        "days_in_inventory": Vehicle.days_in_inventory,
        "days_beyond_prediction": Vehicle.days_beyond_prediction,
        "predicted_days_to_sell": Vehicle.predicted_days_to_sell,
        "listed_price": Vehicle.listed_price,
        "mileage": Vehicle.mileage,
        "year": Vehicle.year,
        "id": Vehicle.id,
    }
    col = sort_map.get(sort_by, Vehicle.days_in_inventory)
    query = query.order_by(col.asc() if sort_dir.lower() == "asc" else col.desc())

    vehicles = query.all()
    return [vehicle_to_summary(v) for v in vehicles]


@router.get("/{vehicle_id}", response_model=VehicleDetail)
def get_vehicle(vehicle_id: str, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    return vehicle_to_detail(vehicle)


@router.get("/{vehicle_id}/investigation", response_model=InvestigationResponse)
def get_vehicle_investigation(vehicle_id: str, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    if vehicle.investigation_status == "Not Started":
        vehicle.investigation_status = "In Review"
        db.commit()
    mae = get_model_mae(db)
    return investigate_vehicle(db, vehicle, mae)


@router.get("/{vehicle_id}/explanation", response_model=ExplanationResponse)
def get_vehicle_explanation(vehicle_id: str, db: Session = Depends(get_db)):
    vehicle = db.query(Vehicle).filter(Vehicle.id == vehicle_id).first()
    if not vehicle:
        raise HTTPException(status_code=404, detail=f"Vehicle {vehicle_id} not found")
    mae = get_model_mae(db)
    return generate_explanation(db, vehicle, mae)
