import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowLeft,
  Camera,
  CheckCircle2,
  ClipboardList,
  DollarSign,
  FileText,
  Info,
  Plus,
  Sparkles,
  TrendingUp,
} from 'lucide-react';
import { api } from '../api/client';
import type {
  ExplanationResponse,
  InvestigationResponse,
  Recommendation,
  RiskLevel,
  SignalReport,
  VehicleSummary,
} from '../types';
import { EmptyState } from '../components/EmptyState';
import { RiskBadge } from '../components/RiskBadge';
import { StatusBadge } from '../components/StatusBadge';

interface InvestigationPageProps {
  vehicleId: string;
  onSelectVehicle: (id: string) => void;
  onBackToInventory: () => void;
  onActionCreated: () => void;
  onOpenActionCentre: () => void;
}

const SIGNAL_ICONS: Record<string, React.ElementType> = {
  price_position: DollarSign,
  listing_quality: FileText,
  photo_quality: Camera,
  market_signals: TrendingUp,
};

const SEVERITY_STYLES: Record<string, string> = {
  Normal: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Watch: 'bg-sky-50 text-sky-700 border-sky-200',
  Elevated: 'bg-amber-50 text-amber-700 border-amber-200',
  Critical: 'bg-rose-50 text-rose-700 border-rose-200',
};

export const InvestigationPage: React.FC<InvestigationPageProps> = ({
  vehicleId,
  onSelectVehicle,
  onBackToInventory,
  onActionCreated,
  onOpenActionCentre,
}) => {
  const [investigation, setInvestigation] = useState<InvestigationResponse | null>(null);
  const [explanation, setExplanation] = useState<ExplanationResponse | null>(null);
  const [vehicleRecs, setVehicleRecs] = useState<Recommendation[]>([]);
  const [allVehicles, setAllVehicles] = useState<VehicleSummary[]>([]);
  const [teamMembers, setTeamMembers] = useState<string[]>([]);
  const [selectedAssignee, setSelectedAssignee] = useState<string>('Unassigned');
  const [selectedPhotoIdx, setSelectedPhotoIdx] = useState<number>(0);
  const [creatingAction, setCreatingAction] = useState<string | null>(null);
  const [actionToast, setActionToast] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAll = async (vid: string) => {
    setLoading(true);
    setError(null);
    setSelectedPhotoIdx(0);
    try {
      const [invRes, expRes, recsRes, teamRes, listRes] = await Promise.all([
        api.getInvestigation(vid),
        api.getExplanation(vid),
        api.getRecommendations({ vehicle_id: vid }),
        api.getTeamMembers(),
        api.getVehicles({ sort_by: 'days_beyond_prediction', sort_dir: 'desc' }),
      ]);
      setInvestigation(invRes);
      setExplanation(expRes);
      setVehicleRecs(recsRes);
      setTeamMembers(teamRes.team_members);
      setAllVehicles(listRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load investigation');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAll(vehicleId);
  }, [vehicleId]);

  const handleQueueAction = async (
    actionType: string,
    priority: RiskLevel,
    reason: string
  ) => {
    setCreatingAction(actionType);
    setActionToast(null);
    try {
      const created = await api.createRecommendation({
        vehicle_id: vehicleId,
        action_type: actionType,
        priority,
        reason,
        assigned_to: selectedAssignee,
      });
      setVehicleRecs((prev) => [created, ...prev]);
      setActionToast(`Added "${actionType}" to Action Centre for manager review.`);
      onActionCreated();
    } catch (err) {
      setActionToast(err instanceof Error ? err.message : 'Could not create recommendation');
    } finally {
      setCreatingAction(null);
    }
  };

  if (loading && !investigation) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="h-36 bg-white rounded-xl border border-slate-200" />
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <div className="h-64 bg-white rounded-xl border border-slate-200" />
          <div className="h-64 bg-white rounded-xl border border-slate-200" />
        </div>
      </div>
    );
  }

  if (error || !investigation || !explanation) {
    return (
      <EmptyState
        isError
        title="Vehicle investigation unavailable"
        description={error ?? 'Could not retrieve investigation telemetry.'}
        actionLabel="Back to Inventory"
        onAction={onBackToInventory}
      />
    );
  }

  const { vehicle, signals, comparable_vehicles, suggested_actions } = investigation;
  const activePhoto = vehicle.images[selectedPhotoIdx] ?? vehicle.images[0];

  return (
    <div className="space-y-6">
      {/* Top Bar & Quick Switcher */}
      <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
        <div className="flex items-center gap-3">
          <button
            onClick={onBackToInventory}
            className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg border border-slate-200 bg-white hover:bg-slate-50 text-xs font-medium text-slate-700"
          >
            <ArrowLeft className="w-3.5 h-3.5" />
            Inventory
          </button>
          <div>
            <div className="flex items-center gap-2.5">
              <h1 className="text-xl font-semibold text-slate-900">
                {vehicle.id} — {vehicle.year} {vehicle.make} {vehicle.model}
              </h1>
              <RiskBadge level={vehicle.risk_level} />
              <StatusBadge status={vehicle.investigation_status} />
            </div>
            <p className="text-xs text-slate-500 mt-0.5">
              VIN: {vehicle.vin} • {vehicle.trim} • {vehicle.category} • {vehicle.dealership_location}
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span className="text-xs text-slate-500">Inspect Vehicle:</span>
          <select
            aria-label="Switch investigated vehicle"
            value={vehicleId}
            onChange={(e) => onSelectVehicle(e.target.value)}
            className="px-3 py-1.5 text-xs font-medium border border-slate-200 rounded-lg bg-white text-slate-800 max-w-xs"
          >
            {allVehicles.map((v) => (
              <option key={v.id} value={v.id}>
                {v.id} — {v.year} {v.make} {v.model} ({v.risk_level}, {v.days_beyond_prediction >= 0 ? '+' : ''}
                {v.days_beyond_prediction.toFixed(0)}d)
              </option>
            ))}
          </select>
        </div>
      </div>

      {/* Anomaly Detection & Transparent Rule Banner */}
      <div
        className={`rounded-xl border p-4 flex flex-col md:flex-row md:items-center justify-between gap-3 ${
          investigation.is_aging_anomaly
            ? 'bg-amber-50/70 border-amber-200 text-amber-950'
            : 'bg-emerald-50/70 border-emerald-200 text-emerald-950'
        }`}
      >
        <div className="flex items-start gap-3">
          {investigation.is_aging_anomaly ? (
            <AlertTriangle className="w-5 h-5 text-amber-600 shrink-0 mt-0.5" />
          ) : (
            <CheckCircle2 className="w-5 h-5 text-emerald-600 shrink-0 mt-0.5" />
          )}
          <div>
            <div className="text-sm font-semibold">{investigation.anomaly_summary}</div>
            <div className="text-xs opacity-85 mt-0.5">{investigation.risk_rule_applied}</div>
          </div>
        </div>
        <div className="text-xs font-medium shrink-0 bg-white/80 px-3 py-1.5 rounded-lg border border-black/5">
          Est. Holding Cost: ${vehicle.estimated_holding_cost.toLocaleString()}
        </div>
      </div>

      {/* Section 1: Vehicle Overview + Photo Gallery (with OpenCV Telemetry) */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Photos & OpenCV */}
        <div className="lg:col-span-5 bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 space-y-3">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Vehicle Photos & OpenCV Inspection</h2>
            <span className="text-xs text-slate-500 tabular-nums">
              {vehicle.photo_count} photo(s)
            </span>
          </div>

          {activePhoto ? (
            <div className="space-y-2.5">
              <div className="relative rounded-lg overflow-hidden border border-slate-200 bg-slate-100 aspect-[16/10]">
                <img
                  src={activePhoto.url_path}
                  alt={`${vehicle.id} ${activePhoto.angle_label}`}
                  className="w-full h-full object-cover"
                />
                <div className="absolute bottom-2 left-2 right-2 flex flex-wrap items-center justify-between gap-2 bg-slate-900/80 text-white text-[11px] px-2.5 py-1.5 rounded-md">
                  <span>{activePhoto.angle_label}</span>
                  <div className="flex items-center gap-2 tabular-nums">
                    <span
                      className={
                        activePhoto.is_low_brightness ? 'text-amber-300 font-semibold' : 'text-emerald-300'
                      }
                    >
                      Brightness: {activePhoto.brightness.toFixed(0)}/255
                    </span>
                    <span>•</span>
                    <span
                      className={activePhoto.is_blurry ? 'text-rose-300 font-semibold' : 'text-emerald-300'}
                    >
                      Sharpness: {activePhoto.blur_score.toFixed(0)}
                    </span>
                  </div>
                </div>
              </div>

              {/* Thumbnail strip */}
              <div className="flex gap-2 overflow-x-auto pb-1">
                {vehicle.images.map((img, idx) => (
                  <button
                    key={img.id}
                    onClick={() => setSelectedPhotoIdx(idx)}
                    className={`relative shrink-0 w-20 h-14 rounded-md overflow-hidden border-2 transition-all ${
                      idx === selectedPhotoIdx ? 'border-teal-600' : 'border-slate-200 opacity-75 hover:opacity-100'
                    }`}
                  >
                    <img src={img.url_path} alt={img.angle_label} className="w-full h-full object-cover" />
                    {(img.is_blurry || img.is_low_brightness) && (
                      <span className="absolute top-1 right-1 w-2 h-2 rounded-full bg-rose-500 ring-2 ring-white" />
                    )}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <div className="h-52 rounded-lg border border-dashed border-slate-200 flex items-center justify-center text-xs text-slate-500">
              No photographs uploaded for this vehicle.
            </div>
          )}
        </div>

        {/* Vehicle Telemetry Overview */}
        <div className="lg:col-span-7 bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 flex flex-col justify-between">
          <div>
            <h2 className="text-sm font-semibold text-slate-900 mb-4">
              Vehicle Overview & Turn Prediction
            </h2>

            <div className="grid grid-cols-2 sm:grid-cols-4 gap-3">
              <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Listed Price</div>
                <div className="text-lg font-semibold text-slate-900 tabular-nums mt-0.5">
                  ${vehicle.listed_price.toLocaleString()}
                </div>
                <div className="text-[11px] text-slate-500 tabular-nums">
                  Median: ${vehicle.comparable_market_median.toLocaleString()}
                </div>
              </div>

              <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                <div className="text-[11px] uppercase tracking-wide text-slate-500">Days in Inventory</div>
                <div className="text-lg font-semibold text-slate-900 tabular-nums mt-0.5">
                  {vehicle.days_in_inventory} days
                </div>
                <div className="text-[11px] text-slate-500">Current lot dwell</div>
              </div>

              <div className="p-3 rounded-lg bg-teal-50/70 border border-teal-100">
                <div className="text-[11px] uppercase tracking-wide text-teal-700">Predicted Turn</div>
                <div className="text-lg font-semibold text-teal-900 tabular-nums mt-0.5">
                  {vehicle.predicted_days_to_sell.toFixed(0)} days
                </div>
                <div className="text-[11px] text-teal-700 tabular-nums">
                  Range: {vehicle.prediction_lower.toFixed(0)}–{vehicle.prediction_upper.toFixed(0)}d
                </div>
              </div>

              <div
                className={`p-3 rounded-lg border ${
                  vehicle.days_beyond_prediction > 0
                    ? 'bg-rose-50/70 border-rose-100'
                    : 'bg-emerald-50/70 border-emerald-100'
                }`}
              >
                <div className="text-[11px] uppercase tracking-wide text-slate-600">Days Beyond Est.</div>
                <div
                  className={`text-lg font-semibold tabular-nums mt-0.5 ${
                    vehicle.days_beyond_prediction > 0 ? 'text-rose-700' : 'text-emerald-700'
                  }`}
                >
                  {vehicle.days_beyond_prediction > 0 ? '+' : ''}
                  {vehicle.days_beyond_prediction.toFixed(1)}d
                </div>
                <div className="text-[11px] text-slate-500">MAE ±{investigation.model_mae}d</div>
              </div>
            </div>

            <div className="mt-4 grid grid-cols-2 sm:grid-cols-3 gap-y-2.5 gap-x-4 text-xs border-t border-slate-100 pt-4">
              <div>
                <span className="text-slate-500">Mileage:</span>{' '}
                <span className="font-medium text-slate-800 tabular-nums">
                  {vehicle.mileage.toLocaleString()} mi
                </span>
              </div>
              <div>
                <span className="text-slate-500">Exterior Color:</span>{' '}
                <span className="font-medium text-slate-800">{vehicle.color}</span>
              </div>
              <div>
                <span className="text-slate-500">Listing Completeness:</span>{' '}
                <span className="font-medium text-slate-800 tabular-nums">
                  {vehicle.listing_completeness.toFixed(0)}%
                </span>
              </div>
              <div>
                <span className="text-slate-500">Service History:</span>{' '}
                <span className="font-medium text-slate-800">
                  {vehicle.has_service_history ? 'Verified' : 'Missing'}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Vehicle History Badge:</span>{' '}
                <span className="font-medium text-slate-800">
                  {vehicle.has_carfax_badge ? 'Attached' : 'Missing'}
                </span>
              </div>
              <div>
                <span className="text-slate-500">Prior Turn Benchmark:</span>{' '}
                <span className="font-medium text-slate-800 tabular-nums">
                  {vehicle.historical_days_to_sell ? `${vehicle.historical_days_to_sell} days` : 'Not available'}
                </span>
              </div>
            </div>
          </div>

          <div className="mt-4 pt-3 border-t border-slate-100 flex items-center gap-2 text-[11px] text-slate-500">
            <Info className="w-3.5 h-3.5 text-sky-600 shrink-0" />
            <span>{investigation.synthetic_notice}</span>
          </div>
        </div>
      </div>

      {/* Section 2: Explainable AI Panel (Core Differentiator) */}
      <div className="bg-slate-900 text-slate-100 rounded-xl border border-slate-800 shadow-sm p-6 space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-slate-800 pb-4">
          <div className="flex items-center gap-2.5">
            <div className="p-2 rounded-lg bg-teal-500/20 text-teal-300 border border-teal-500/30">
              <Sparkles className="w-4 h-4" />
            </div>
            <div>
              <h2 className="text-base font-semibold text-white">Explainable AI Diagnostic Summary</h2>
              <p className="text-xs text-slate-400">{explanation.generation_mode}</p>
            </div>
          </div>
          <span className="text-[11px] px-2.5 py-1 rounded-md bg-slate-800 text-slate-300 border border-slate-700">
            Evidence-Grounded • Non-Causal Framing
          </span>
        </div>

        <div className="space-y-2">
          <p className="text-base font-medium text-white leading-snug">{explanation.headline}</p>
          <p className="text-sm text-slate-300 leading-relaxed">{explanation.narrative_summary}</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* Potential Contributing Signals */}
          <div className="bg-slate-800/60 rounded-lg border border-slate-700/70 p-4 space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-teal-300">
              Potential Contributing Signals
            </h3>
            <div className="space-y-2.5">
              {explanation.contributing_signals.map((item, i) => (
                <div key={i} className="text-xs bg-slate-900/60 rounded-md p-2.5 border border-slate-700/50">
                  <div className="flex items-center justify-between gap-2">
                    <span className="font-semibold text-white">
                      {i + 1}. {item.signal_title}
                    </span>
                    <span className="text-[10px] px-1.5 py-0.5 rounded bg-slate-800 text-slate-300 border border-slate-700">
                      {item.evidence_type}
                    </span>
                  </div>
                  <p className="mt-1 text-slate-300 leading-relaxed">{item.observation}</p>
                </div>
              ))}
            </div>
          </div>

          {/* Evidence vs Assumptions */}
          <div className="bg-slate-800/60 rounded-lg border border-slate-700/70 p-4 space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-sky-300">
              Evidence vs. Statistical Estimates
            </h3>
            <ul className="space-y-2 text-xs text-slate-300 leading-relaxed">
              {explanation.evidence_vs_assumptions.map((line, i) => (
                <li key={i} className="flex items-start gap-2">
                  <span className="w-1.5 h-1.5 rounded-full bg-sky-400 mt-1.5 shrink-0" />
                  <span>{line}</span>
                </li>
              ))}
            </ul>
          </div>

          {/* Suggested Priority Next Steps */}
          <div className="bg-slate-800/60 rounded-lg border border-slate-700/70 p-4 space-y-3">
            <h3 className="text-xs font-semibold uppercase tracking-wider text-emerald-300">
              Suggested Priority Next Steps
            </h3>
            <ul className="space-y-2 text-xs text-slate-200 leading-relaxed">
              {explanation.prioritized_next_steps.map((step, i) => (
                <li key={i} className="bg-slate-900/50 p-2 rounded border border-slate-700/50">
                  {step}
                </li>
              ))}
            </ul>
          </div>
        </div>

        <div className="text-[11px] text-slate-400 pt-2 border-t border-slate-800">
          {explanation.prediction_uncertainty_note}
        </div>
      </div>

      {/* Section 3: Four Investigation Signals */}
      <div>
        <div className="mb-3">
          <h2 className="text-base font-semibold text-slate-900">
            Detailed Investigation Signals (4 Pillars)
          </h2>
          <p className="text-xs text-slate-500">
            Each signal separates measured evidence from correlation-based selling-time reasoning
          </p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-5">
          {signals.map((sig: SignalReport) => {
            const Icon = SIGNAL_ICONS[sig.signal_key] ?? Info;
            return (
              <div
                key={sig.signal_key}
                className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 space-y-3.5"
              >
                <div className="flex items-start justify-between gap-3">
                  <div className="flex items-center gap-2.5">
                    <div className="p-2 rounded-lg bg-slate-100 text-slate-700">
                      <Icon className="w-4 h-4" />
                    </div>
                    <div>
                      <h3 className="text-sm font-semibold text-slate-900">{sig.title}</h3>
                      <div className="text-[11px] text-slate-500">
                        Confidence: {sig.confidence_label} ({sig.evidence_coverage_pct}% coverage)
                      </div>
                    </div>
                  </div>
                  <span
                    className={`px-2.5 py-0.5 rounded-full text-xs font-medium border ${
                      SEVERITY_STYLES[sig.severity] ?? SEVERITY_STYLES.Normal
                    }`}
                  >
                    {sig.severity}
                  </span>
                </div>

                <div className="p-3 rounded-lg bg-slate-50 border border-slate-100">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    What Was Detected
                  </div>
                  <p className="text-sm font-medium text-slate-900 mt-1">{sig.detected}</p>
                </div>

                <div>
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Supporting Evidence
                  </div>
                  <ul className="space-y-1 text-xs text-slate-700">
                    {sig.supporting_evidence.map((ev, idx) => (
                      <li key={idx} className="flex items-start gap-2">
                        <span className="w-1.5 h-1.5 rounded-full bg-teal-500 mt-1.5 shrink-0" />
                        <span>{ev}</span>
                      </li>
                    ))}
                  </ul>
                </div>

                <div className="pt-2 border-t border-slate-100">
                  <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    Why It Might Affect Selling Time
                  </div>
                  <p className="text-xs text-slate-600 mt-1 leading-relaxed">{sig.impact_reasoning}</p>
                </div>
              </div>
            );
          })}
        </div>
      </div>

      {/* Section 4: Recommended Actions & Human Approval Queue */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 space-y-4">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
            <div>
              <h2 className="text-sm font-semibold text-slate-900">
                Recommended Manager Actions
              </h2>
              <p className="text-xs text-slate-500">
                Queue an action for human approval — LotLens never edits listings automatically
              </p>
            </div>
            <select
              aria-label="Assign team member"
              value={selectedAssignee}
              onChange={(e) => setSelectedAssignee(e.target.value)}
              className="px-2.5 py-1.5 text-xs border border-slate-200 rounded-lg bg-slate-50 text-slate-700"
            >
              <option value="Unassigned">Assign: Unassigned</option>
              {teamMembers.map((m) => (
                <option key={m} value={m}>
                  {m}
                </option>
              ))}
            </select>
          </div>

          {actionToast && (
            <div className="p-2.5 rounded-lg bg-teal-50 border border-teal-200 text-xs text-teal-800 flex items-center justify-between">
              <span>{actionToast}</span>
              <button
                onClick={onOpenActionCentre}
                className="font-semibold underline hover:text-teal-900 ml-2"
              >
                Open Action Centre
              </button>
            </div>
          )}

          <div className="space-y-3">
            {suggested_actions.map((act, idx) => (
              <div
                key={idx}
                className="p-3.5 rounded-lg border border-slate-200 flex flex-col sm:flex-row sm:items-center justify-between gap-3"
              >
                <div className="space-y-1">
                  <div className="flex items-center gap-2">
                    <span className="text-sm font-semibold text-slate-900">{act.action_type}</span>
                    <RiskBadge level={act.priority} />
                  </div>
                  <p className="text-xs text-slate-600">{act.reason}</p>
                </div>
                <button
                  disabled={creatingAction === act.action_type}
                  onClick={() => handleQueueAction(act.action_type, act.priority, act.reason)}
                  className="shrink-0 inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-xs font-medium transition-colors"
                >
                  <Plus className="w-3.5 h-3.5" />
                  {creatingAction === act.action_type ? 'Adding...' : 'Send to Action Centre'}
                </button>
              </div>
            ))}
          </div>
        </div>

        {/* Existing Recommendations for this Vehicle */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 space-y-4">
          <div className="flex items-center justify-between">
            <div className="flex items-center gap-2">
              <ClipboardList className="w-4 h-4 text-teal-600" />
              <h2 className="text-sm font-semibold text-slate-900">
                Tracked Actions for {vehicle.id} ({vehicleRecs.length})
              </h2>
            </div>
            <button
              onClick={onOpenActionCentre}
              className="text-xs font-medium text-teal-600 hover:text-teal-700"
            >
              Manage in Action Centre
            </button>
          </div>

          {vehicleRecs.length === 0 ? (
            <div className="text-xs text-slate-500 py-8 text-center border border-dashed border-slate-200 rounded-lg">
              No actions queued for this vehicle yet. Use the recommendations on the left to create one.
            </div>
          ) : (
            <div className="space-y-2.5 max-h-80 overflow-y-auto pr-1">
              {vehicleRecs.map((rec) => (
                <div key={rec.id} className="p-3 rounded-lg bg-slate-50 border border-slate-200/70 space-y-1">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-xs font-semibold text-slate-900">{rec.action_type}</span>
                    <StatusBadge status={rec.status} />
                  </div>
                  <p className="text-xs text-slate-600">{rec.reason}</p>
                  <div className="text-[11px] text-slate-400 flex items-center justify-between pt-1">
                    <span>Assigned: {rec.assigned_to}</span>
                    <span>{new Date(rec.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>
      </div>

      {/* Section 5: Comparable Peer Vehicles */}
      <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
        <h2 className="text-sm font-semibold text-slate-900 mb-1">
          Comparable Lot Vehicles Used in Benchmark
        </h2>
        <p className="text-xs text-slate-500 mb-3">
          Peer units in active inventory matching make/model or category
        </p>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-slate-500 uppercase">
                <th className="py-2 px-3">ID</th>
                <th className="py-2 px-3">Vehicle</th>
                <th className="py-2 px-3">Location</th>
                <th className="py-2 px-3 text-right">Mileage</th>
                <th className="py-2 px-3 text-right">Listed Price</th>
                <th className="py-2 px-3 text-right">Days on Lot</th>
                <th className="py-2 px-3">Risk</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {comparable_vehicles.map((c) => (
                <tr
                  key={c.id}
                  onClick={() => onSelectVehicle(c.id)}
                  className="hover:bg-slate-50 cursor-pointer"
                >
                  <td className="py-2.5 px-3 font-semibold text-teal-700">{c.id}</td>
                  <td className="py-2.5 px-3 text-slate-900">
                    {c.year} {c.make} {c.model} ({c.trim})
                  </td>
                  <td className="py-2.5 px-3 text-slate-600">{c.dealership_location}</td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{c.mileage.toLocaleString()} mi</td>
                  <td className="py-2.5 px-3 text-right font-medium tabular-nums">
                    ${c.listed_price.toLocaleString()}
                  </td>
                  <td className="py-2.5 px-3 text-right tabular-nums">{c.days_in_inventory}d</td>
                  <td className="py-2.5 px-3">
                    <RiskBadge level={c.risk_level} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
};
