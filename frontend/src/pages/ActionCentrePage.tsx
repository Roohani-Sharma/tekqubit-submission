import React, { useEffect, useState } from 'react';
import { Check, Plus, ShieldAlert, X } from 'lucide-react';
import { api } from '../api/client';
import type {
  Recommendation,
  RecommendationStatus,
  RiskLevel,
  VehicleSummary,
} from '../types';
import { EmptyState } from '../components/EmptyState';
import { RiskBadge } from '../components/RiskBadge';
import { StatusBadge } from '../components/StatusBadge';

const ACTION_TYPES = [
  'Review vehicle pricing',
  'Improve listing description',
  'Upload additional vehicle photographs',
  'Verify vehicle specifications',
  'Review comparable inventory',
];

const ALL_STATUSES: RecommendationStatus[] = [
  'Pending',
  'Approved',
  'In Progress',
  'Completed',
  'Rejected',
];

interface ActionCentrePageProps {
  onInvestigate: (vehicleId: string) => void;
  onUpdated: () => void;
  refreshToken: number;
}

export const ActionCentrePage: React.FC<ActionCentrePageProps> = ({
  onInvestigate,
  onUpdated,
  refreshToken,
}) => {
  const [recs, setRecs] = useState<Recommendation[]>([]);
  const [teamMembers, setTeamMembers] = useState<string[]>([]);
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [statusFilter, setStatusFilter] = useState('All');
  const [priorityFilter, setPriorityFilter] = useState('All');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [editingNoteId, setEditingNoteId] = useState<number | null>(null);
  const [noteDraft, setNoteDraft] = useState('');

  // Create form state
  const [showCreate, setShowCreate] = useState(false);
  const [newVehicleId, setNewVehicleId] = useState('INV-1024');
  const [newActionType, setNewActionType] = useState(ACTION_TYPES[0]);
  const [newPriority, setNewPriority] = useState<RiskLevel>('High');
  const [newReason, setNewReason] = useState('');
  const [newAssignee, setNewAssignee] = useState('Unassigned');
  const [creating, setCreating] = useState(false);

  const loadData = async () => {
    setLoading(true);
    setError(null);
    try {
      const [recRes, teamRes, vehRes] = await Promise.all([
        api.getRecommendations({ status: statusFilter, priority: priorityFilter }),
        api.getTeamMembers(),
        api.getVehicles({ sort_by: 'days_beyond_prediction', sort_dir: 'desc' }),
      ]);
      setRecs(recRes);
      setTeamMembers(teamRes.team_members);
      setVehicles(vehRes);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load recommendations');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadData();
  }, [statusFilter, priorityFilter, refreshToken]);

  const handleUpdate = async (
    id: number,
    patch: {
      status?: RecommendationStatus;
      assigned_to?: string;
      notes?: string;
    }
  ) => {
    try {
      const updated = await api.updateRecommendation(id, patch);
      setRecs((prev) => prev.map((r) => (r.id === id ? updated : r)));
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to update recommendation');
    }
  };

  const handleCreate = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newReason.trim().length < 5) return;
    setCreating(true);
    try {
      await api.createRecommendation({
        vehicle_id: newVehicleId,
        action_type: newActionType,
        priority: newPriority,
        reason: newReason.trim(),
        assigned_to: newAssignee,
      });
      setNewReason('');
      setShowCreate(false);
      await loadData();
      onUpdated();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to create recommendation');
    } finally {
      setCreating(false);
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Action Centre</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Review, approve, assign, and track dealership inventory interventions
          </p>
        </div>

        <button
          onClick={() => setShowCreate((v) => !v)}
          className="inline-flex items-center gap-1.5 px-4 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-sm font-medium transition-colors"
        >
          <Plus className="w-4 h-4" />
          New Recommendation
        </button>
      </div>

      {/* Decision-Support Guardrail Banner */}
      <div className="bg-sky-50 border border-sky-200 rounded-xl p-3.5 flex items-center gap-3 text-xs text-sky-900">
        <ShieldAlert className="w-4 h-4 text-sky-600 shrink-0" />
        <span>
          <strong>Decision-Support Guardrail:</strong> LotLens requires explicit manager approval for every
          action. Approved items create team workflow tasks and never modify DMS prices or publish listings
          automatically.
        </span>
      </div>

      {/* Create Form */}
      {showCreate && (
        <form
          onSubmit={handleCreate}
          className="bg-white rounded-xl border border-slate-200 shadow-sm p-5 space-y-4"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-semibold text-slate-900">Create Manager Recommendation</h2>
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className="text-slate-400 hover:text-slate-600"
            >
              <X className="w-4 h-4" />
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Vehicle</label>
              <select
                value={newVehicleId}
                onChange={(e) => setNewVehicleId(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg"
              >
                {vehicles.map((v) => (
                  <option key={v.id} value={v.id}>
                    {v.id} — {v.year} {v.make} {v.model}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Action Type</label>
              <select
                value={newActionType}
                onChange={(e) => setNewActionType(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg"
              >
                {ACTION_TYPES.map((t) => (
                  <option key={t} value={t}>
                    {t}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Priority</label>
              <select
                value={newPriority}
                onChange={(e) => setNewPriority(e.target.value as RiskLevel)}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg"
              >
                <option value="Critical">Critical</option>
                <option value="High">High</option>
                <option value="Medium">Medium</option>
                <option value="Low">Low</option>
              </select>
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-600 mb-1">Assign To</label>
              <select
                value={newAssignee}
                onChange={(e) => setNewAssignee(e.target.value)}
                className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg"
              >
                <option value="Unassigned">Unassigned</option>
                {teamMembers.map((m) => (
                  <option key={m} value={m}>
                    {m}
                  </option>
                ))}
              </select>
            </div>
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-600 mb-1">Evidence & Reason</label>
            <input
              type="text"
              required
              minLength={5}
              value={newReason}
              onChange={(e) => setNewReason(e.target.value)}
              placeholder="Explain the detected signal or manager observation..."
              className="w-full px-3 py-2 text-sm border border-slate-200 rounded-lg"
            />
          </div>
          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setShowCreate(false)}
              className="px-3 py-1.5 text-sm border border-slate-200 rounded-lg text-slate-700"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={creating}
              className="px-4 py-1.5 text-sm rounded-lg bg-teal-600 hover:bg-teal-700 text-white font-medium"
            >
              {creating ? 'Saving...' : 'Create Task'}
            </button>
          </div>
        </form>
      )}

      {/* Filters */}
      <div className="flex flex-wrap items-center gap-3 bg-white p-3.5 rounded-xl border border-slate-200/80 shadow-sm">
        <select
          aria-label="Filter by recommendation status"
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="px-3 py-1.5 text-sm border border-slate-200 rounded-lg bg-white text-slate-700"
        >
          <option value="All">All Statuses</option>
          {ALL_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>

        <select
          aria-label="Filter by recommendation priority"
          value={priorityFilter}
          onChange={(e) => setPriorityFilter(e.target.value)}
          className="px-3 py-1.5 text-sm border border-slate-200 rounded-lg bg-white text-slate-700"
        >
          <option value="All">All Priorities</option>
          <option value="Critical">Critical</option>
          <option value="High">High</option>
          <option value="Medium">Medium</option>
          <option value="Low">Low</option>
        </select>

        <span className="ml-auto text-xs text-slate-500 tabular-nums">{recs.length} action item(s)</span>
      </div>

      {/* Recommendations List */}
      {error ? (
        <EmptyState isError title="Error loading actions" description={error} actionLabel="Retry" onAction={loadData} />
      ) : !loading && recs.length === 0 ? (
        <EmptyState
          title="No recommendations in this view"
          description="Try changing status or priority filters, or create a recommendation from a vehicle investigation."
          actionLabel="Reset Filters"
          onAction={() => {
            setStatusFilter('All');
            setPriorityFilter('All');
          }}
        />
      ) : (
        <div className="space-y-3">
          {recs.map((rec) => (
            <div
              key={rec.id}
              className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-4 space-y-3"
            >
              <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-3">
                <div className="space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <button
                      onClick={() => onInvestigate(rec.vehicle_id)}
                      className="text-xs font-semibold text-teal-700 bg-teal-50 px-2 py-0.5 rounded hover:bg-teal-100"
                    >
                      {rec.vehicle_id}
                    </button>
                    <span className="text-sm font-semibold text-slate-900">{rec.action_type}</span>
                    <RiskBadge level={rec.priority} />
                    <StatusBadge status={rec.status} />
                  </div>
                  <p className="text-xs text-slate-600">{rec.reason}</p>
                  <div className="text-[11px] text-slate-400">
                    {rec.vehicle_label} • {rec.dealership_location} • Created{' '}
                    {new Date(rec.created_at).toLocaleDateString()}
                  </div>
                </div>

                {/* Controls */}
                <div className="flex flex-wrap items-center gap-2 shrink-0">
                  <select
                    aria-label={`Assign recommendation ${rec.id}`}
                    value={rec.assigned_to}
                    onChange={(e) => handleUpdate(rec.id, { assigned_to: e.target.value })}
                    className="px-2.5 py-1.5 text-xs border border-slate-200 rounded-lg bg-slate-50 text-slate-700"
                  >
                    <option value="Unassigned">Unassigned</option>
                    {teamMembers.map((m) => (
                      <option key={m} value={m}>
                        {m}
                      </option>
                    ))}
                  </select>

                  <select
                    aria-label={`Update status for recommendation ${rec.id}`}
                    value={rec.status}
                    onChange={(e) =>
                      handleUpdate(rec.id, { status: e.target.value as RecommendationStatus })
                    }
                    className="px-2.5 py-1.5 text-xs border border-slate-200 rounded-lg bg-white text-slate-700 font-medium"
                  >
                    {ALL_STATUSES.map((st) => (
                      <option key={st} value={st}>
                        {st}
                      </option>
                    ))}
                  </select>

                  {rec.status === 'Pending' && (
                    <>
                      <button
                        onClick={() => handleUpdate(rec.id, { status: 'Approved' })}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg bg-emerald-600 hover:bg-emerald-700 text-white text-xs font-medium"
                      >
                        <Check className="w-3.5 h-3.5" />
                        Approve
                      </button>
                      <button
                        onClick={() => handleUpdate(rec.id, { status: 'Rejected' })}
                        className="inline-flex items-center gap-1 px-2.5 py-1.5 rounded-lg border border-rose-200 bg-rose-50 hover:bg-rose-100 text-rose-700 text-xs font-medium"
                      >
                        <X className="w-3.5 h-3.5" />
                        Reject
                      </button>
                    </>
                  )}
                </div>
              </div>

              {/* Notes row */}
              <div className="pt-2 border-t border-slate-100 flex flex-col sm:flex-row sm:items-center justify-between gap-2 text-xs">
                {editingNoteId === rec.id ? (
                  <div className="flex-1 flex items-center gap-2">
                    <input
                      type="text"
                      value={noteDraft}
                      onChange={(e) => setNoteDraft(e.target.value)}
                      placeholder="Add manager note..."
                      className="flex-1 px-2.5 py-1 border border-slate-300 rounded-md text-xs"
                    />
                    <button
                      onClick={async () => {
                        await handleUpdate(rec.id, { notes: noteDraft });
                        setEditingNoteId(null);
                      }}
                      className="px-3 py-1 rounded bg-teal-600 text-white font-medium"
                    >
                      Save
                    </button>
                    <button
                      onClick={() => setEditingNoteId(null)}
                      className="px-2 py-1 text-slate-500"
                    >
                      Cancel
                    </button>
                  </div>
                ) : (
                  <>
                    <div className="text-slate-500">
                      <span className="font-medium text-slate-700">Notes:</span>{' '}
                      {rec.notes ? rec.notes : <span className="italic text-slate-400">No manager notes yet</span>}
                    </div>
                    <button
                      onClick={() => {
                        setEditingNoteId(rec.id);
                        setNoteDraft(rec.notes || '');
                      }}
                      className="text-teal-600 hover:text-teal-700 font-medium shrink-0"
                    >
                      {rec.notes ? 'Edit Note' : 'Add Note'}
                    </button>
                  </>
                )}
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  );
};
