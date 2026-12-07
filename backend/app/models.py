from datetime import datetime, timezone
from sqlalchemy import (
    Boolean,
    Column,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
)
from sqlalchemy.orm import relationship

from .database import Base


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class Vehicle(Base):
    """Used vehicle inventory entity (PostgreSQL-migration-ready schema)."""

    __tablename__ = "vehicles"

    id = Column(String(32), primary_key=True, index=True)
    vin = Column(String(32), unique=True, nullable=False, index=True)
    make = Column(String(64), nullable=False, index=True)
    model = Column(String(64), nullable=False, index=True)
    trim = Column(String(64), nullable=False, default="Base")
    year = Column(Integer, nullable=False, index=True)
    mileage = Column(Integer, nullable=False)
    category = Column(String(32), nullable=False, index=True)
    color = Column(String(32), nullable=False, default="Silver")
    dealership_location = Column(String(64), nullable=False, index=True)

    listed_price = Column(Float, nullable=False)
    comparable_market_median = Column(Float, nullable=False)
    days_in_inventory = Column(Integer, nullable=False, index=True)

    predicted_days_to_sell = Column(Float, nullable=False)
    prediction_lower = Column(Float, nullable=False)
    prediction_upper = Column(Float, nullable=False)
    days_beyond_prediction = Column(Float, nullable=False, index=True)

    risk_level = Column(String(16), nullable=False, index=True)
    investigation_status = Column(String(32), nullable=False, default="Not Started")

    listing_completeness = Column(Float, nullable=False)
    missing_specs_json = Column(Text, nullable=False, default="[]")
    description_word_count = Column(Integer, nullable=False, default=0)
    has_service_history = Column(Boolean, nullable=False, default=True)
    has_carfax_badge = Column(Boolean, nullable=False, default=True)

    photo_count = Column(Integer, nullable=False, default=0)
    avg_brightness = Column(Float, nullable=False, default=0.0)
    avg_blur_score = Column(Float, nullable=False, default=0.0)
    blurry_photo_count = Column(Integer, nullable=False, default=0)
    low_brightness_count = Column(Integer, nullable=False, default=0)

    historical_days_to_sell = Column(Integer, nullable=True)
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)

    images = relationship(
        "VehicleImage",
        back_populates="vehicle",
        cascade="all, delete-orphan",
    )
    recommendations = relationship(
        "Recommendation",
        back_populates="vehicle",
        cascade="all, delete-orphan",
    )


class VehicleImage(Base):
    """Per-photo OpenCV quality telemetry for a vehicle."""

    __tablename__ = "vehicle_images"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(String(32), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    filename = Column(String(255), nullable=False)
    url_path = Column(String(255), nullable=False)
    angle_label = Column(String(64), nullable=False, default="Exterior Front")
    brightness = Column(Float, nullable=False)
    blur_score = Column(Float, nullable=False)
    width = Column(Integer, nullable=False)
    height = Column(Integer, nullable=False)
    is_blurry = Column(Boolean, nullable=False, default=False)
    is_low_brightness = Column(Boolean, nullable=False, default=False)

    vehicle = relationship("Vehicle", back_populates="images")


class Recommendation(Base):
    """Human-in-the-loop dealership action recommendations."""

    __tablename__ = "recommendations"

    id = Column(Integer, primary_key=True, autoincrement=True)
    vehicle_id = Column(String(32), ForeignKey("vehicles.id", ondelete="CASCADE"), nullable=False, index=True)
    action_type = Column(String(128), nullable=False)
    priority = Column(String(16), nullable=False, index=True)
    reason = Column(Text, nullable=False)
    assigned_to = Column(String(128), nullable=False, default="Unassigned")
    status = Column(String(32), nullable=False, default="Pending", index=True)
    notes = Column(Text, nullable=False, default="")
    created_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
    updated_at = Column(DateTime(timezone=True), default=utc_now, onupdate=utc_now, nullable=False)

    vehicle = relationship("Vehicle", back_populates="recommendations")


class ModelMetadata(Base):
    """Tracks trained ML model performance and evaluation metrics."""

    __tablename__ = "model_metadata"

    id = Column(Integer, primary_key=True, autoincrement=True)
    model_name = Column(String(128), nullable=False)
    mae = Column(Float, nullable=False)
    rmse = Column(Float, nullable=False)
    r2_score = Column(Float, nullable=False)
    train_size = Column(Integer, nullable=False)
    test_size = Column(Integer, nullable=False)
    feature_importances_json = Column(Text, nullable=False, default="[]")
    is_synthetic = Column(Boolean, nullable=False, default=True)
    trained_at = Column(DateTime(timezone=True), default=utc_now, nullable=False)
