from datetime import datetime
from typing import List, Optional
from pydantic import BaseModel, Field


class VehicleImageOut(BaseModel):
    id: int
    filename: str
    url_path: str
    angle_label: str
    brightness: float
    blur_score: float
    width: int
    height: int
    is_blurry: bool
    is_low_brightness: bool

    model_config = {"from_attributes": True}


class VehicleSummary(BaseModel):
    id: str
    vin: str
    make: str
    model: str
    trim: str
    year: int
    mileage: int
    category: str
    color: str
    dealership_location: str
    listed_price: float
    comparable_market_median: float
    price_diff_pct: float
    days_in_inventory: int
    predicted_days_to_sell: float
    prediction_lower: float
    prediction_upper: float
    days_beyond_prediction: float
    risk_level: str
    investigation_status: str
    listing_completeness: float
    photo_count: int
    avg_brightness: float
    avg_blur_score: float
    historical_days_to_sell: Optional[int] = None


class VehicleDetail(VehicleSummary):
    missing_specs: List[str]
    description_word_count: int
    has_service_history: bool
    has_carfax_badge: bool
    blurry_photo_count: int
    low_brightness_count: int
    estimated_holding_cost: float
    images: List[VehicleImageOut]


class SignalReport(BaseModel):
    signal_key: str
    title: str
    severity: str  # Normal | Watch | Elevated | Critical
    detected: str
    supporting_evidence: List[str]
    impact_reasoning: str
    confidence_label: str  # High | Medium | Low
    evidence_coverage_pct: int
    metrics: dict


class InvestigationResponse(BaseModel):
    vehicle: VehicleDetail
    is_aging_anomaly: bool
    anomaly_summary: str
    risk_rule_applied: str
    signals: List[SignalReport]
    comparable_vehicles: List[VehicleSummary]
    suggested_actions: List[dict]
    model_mae: float
    synthetic_notice: str


class ExplanationSignalItem(BaseModel):
    signal_title: str
    severity: str
    observation: str
    evidence_type: str  # "Observed Telemetry" | "Comparable Benchmark" | "Statistical Estimate"


class ExplanationResponse(BaseModel):
    vehicle_id: str
    headline: str
    narrative_summary: str
    contributing_signals: List[ExplanationSignalItem]
    evidence_vs_assumptions: List[str]
    prioritized_next_steps: List[str]
    prediction_uncertainty_note: str
    generation_mode: str
    generated_at: datetime


class RecommendationOut(BaseModel):
    id: int
    vehicle_id: str
    vehicle_label: Optional[str] = None
    dealership_location: Optional[str] = None
    risk_level: Optional[str] = None
    action_type: str
    priority: str
    reason: str
    assigned_to: str
    status: str
    notes: str
    created_at: datetime
    updated_at: datetime


class RecommendationCreate(BaseModel):
    vehicle_id: str
    action_type: str = Field(..., min_length=3, max_length=128)
    priority: str = Field(default="Medium", pattern="^(Low|Medium|High|Critical)$")
    reason: str = Field(..., min_length=5)
    assigned_to: str = Field(default="Unassigned")
    notes: str = Field(default="")


class RecommendationUpdate(BaseModel):
    status: Optional[str] = Field(
        default=None,
        pattern="^(Pending|Approved|In Progress|Completed|Rejected)$",
    )
    priority: Optional[str] = Field(default=None, pattern="^(Low|Medium|High|Critical)$")
    assigned_to: Optional[str] = None
    notes: Optional[str] = None


class RiskDistributionItem(BaseModel):
    risk_level: str
    count: int
    percentage: float


class AgingTrendPoint(BaseModel):
    bucket: str
    vehicle_count: int
    avg_predicted: float
    avg_actual: float


class DashboardResponse(BaseModel):
    total_vehicles: int
    aging_vehicles_count: int
    aging_vehicles_pct: float
    avg_inventory_age: float
    avg_predicted_days_to_sell: float
    estimated_holding_cost_exposure: float
    excess_holding_cost_exposure: float
    risk_distribution: List[RiskDistributionItem]
    aging_trend: List[AgingTrendPoint]
    top_attention_vehicles: List[VehicleSummary]
    recent_actions: List[RecommendationOut]
    locations: List[str]
    categories: List[str]
    model_mae: float
    synthetic_notice: str


class AnalyticsResponse(BaseModel):
    aging_distribution: List[dict]
    avg_days_by_category: List[dict]
    high_risk_by_dealership: List[dict]
    price_position_analysis: List[dict]
    recommendation_completion: List[dict]
    inventory_movement_over_time: List[dict]
    model_info: dict
    synthetic_notice: str


class UploadResponse(BaseModel):
    rows_processed: int
    vehicles_added: int
    vehicles_updated: int
    errors: List[str]
