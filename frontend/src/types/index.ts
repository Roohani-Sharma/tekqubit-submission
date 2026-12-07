export type RiskLevel = 'Low' | 'Medium' | 'High' | 'Critical';

export type RecommendationStatus =
  | 'Pending'
  | 'Approved'
  | 'In Progress'
  | 'Completed'
  | 'Rejected';

export interface VehicleImage {
  id: number;
  filename: string;
  url_path: string;
  angle_label: string;
  brightness: number;
  blur_score: number;
  width: number;
  height: number;
  is_blurry: boolean;
  is_low_brightness: boolean;
}

export interface VehicleSummary {
  id: string;
  vin: string;
  make: string;
  model: string;
  trim: string;
  year: number;
  mileage: number;
  category: string;
  color: string;
  dealership_location: string;
  listed_price: number;
  comparable_market_median: number;
  price_diff_pct: number;
  days_in_inventory: number;
  predicted_days_to_sell: number;
  prediction_lower: number;
  prediction_upper: number;
  days_beyond_prediction: number;
  risk_level: RiskLevel;
  investigation_status: string;
  listing_completeness: number;
  photo_count: number;
  avg_brightness: number;
  avg_blur_score: number;
  historical_days_to_sell: number | null;
}

export interface VehicleDetail extends VehicleSummary {
  missing_specs: string[];
  description_word_count: number;
  has_service_history: boolean;
  has_carfax_badge: boolean;
  blurry_photo_count: number;
  low_brightness_count: number;
  estimated_holding_cost: number;
  images: VehicleImage[];
}

export interface SignalReport {
  signal_key: string;
  title: string;
  severity: 'Normal' | 'Watch' | 'Elevated' | 'Critical';
  detected: string;
  supporting_evidence: string[];
  impact_reasoning: string;
  confidence_label: string;
  evidence_coverage_pct: number;
  metrics: Record<string, unknown>;
}

export interface SuggestedAction {
  action_type: string;
  priority: RiskLevel;
  reason: string;
}

export interface InvestigationResponse {
  vehicle: VehicleDetail;
  is_aging_anomaly: boolean;
  anomaly_summary: string;
  risk_rule_applied: string;
  signals: SignalReport[];
  comparable_vehicles: VehicleSummary[];
  suggested_actions: SuggestedAction[];
  model_mae: number;
  synthetic_notice: string;
}

export interface ContributingSignalItem {
  signal_title: string;
  severity: string;
  observation: string;
  evidence_type: string;
}

export interface ExplanationResponse {
  vehicle_id: string;
  headline: string;
  narrative_summary: string;
  contributing_signals: ContributingSignalItem[];
  evidence_vs_assumptions: string[];
  prioritized_next_steps: string[];
  prediction_uncertainty_note: string;
  generation_mode: string;
  generated_at: string;
}

export interface Recommendation {
  id: number;
  vehicle_id: string;
  vehicle_label?: string;
  dealership_location?: string;
  risk_level?: RiskLevel;
  action_type: string;
  priority: RiskLevel;
  reason: string;
  assigned_to: string;
  status: RecommendationStatus;
  notes: string;
  created_at: string;
  updated_at: string;
}

export interface DashboardResponse {
  total_vehicles: number;
  aging_vehicles_count: number;
  aging_vehicles_pct: number;
  avg_inventory_age: number;
  avg_predicted_days_to_sell: number;
  estimated_holding_cost_exposure: number;
  excess_holding_cost_exposure: number;
  risk_distribution: { risk_level: RiskLevel; count: number; percentage: number }[];
  aging_trend: {
    bucket: string;
    vehicle_count: number;
    avg_predicted: number;
    avg_actual: number;
  }[];
  top_attention_vehicles: VehicleSummary[];
  recent_actions: Recommendation[];
  locations: string[];
  categories: string[];
  model_mae: number;
  synthetic_notice: string;
}

export interface AnalyticsResponse {
  aging_distribution: { range: string; total: number; aging_flagged: number }[];
  avg_days_by_category: {
    category: string;
    count: number;
    avg_days_in_inventory: number;
    avg_predicted_days: number;
  }[];
  high_risk_by_dealership: {
    dealership: string;
    total: number;
    low: number;
    medium: number;
    high: number;
    critical: number;
    high_plus_critical: number;
  }[];
  price_position_analysis: {
    band: string;
    vehicle_count: number;
    avg_days_in_inventory: number;
    avg_days_beyond: number;
  }[];
  recommendation_completion: { status: string; count: number; percentage: number }[];
  inventory_movement_over_time: {
    period: string;
    arrivals_retained: number;
    healthy_pace: number;
    aging_at_risk: number;
  }[];
  model_info: {
    model_name: string;
    mae: number;
    rmse: number;
    r2_score: number;
    train_size: number;
    test_size: number;
    feature_importances: { feature: string; importance: number }[];
    is_synthetic: boolean;
  };
  synthetic_notice: string;
}

export interface UploadResponse {
  rows_processed: number;
  vehicles_added: number;
  vehicles_updated: number;
  errors: string[];
}
