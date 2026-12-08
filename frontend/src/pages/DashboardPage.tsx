import React, { useEffect, useState } from 'react';
import {
  AlertTriangle,
  ArrowRight,
  Car,
  Clock,
  DollarSign,
  Filter,
  IndianRupee,
  TrendingUp,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Legend,
  Line,
  ComposedChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import type { DashboardResponse, RiskLevel } from '../types';
import { EmptyState } from '../components/EmptyState';
import { MetricCard } from '../components/MetricCard';
import { RiskBadge } from '../components/RiskBadge';
import { StatusBadge } from '../components/StatusBadge';

const RISK_COLORS: Record<RiskLevel, string> = {
  Low: '#10b981',
  Medium: '#f59e0b',
  High: '#f97316',
  Critical: '#e11d48',
};

interface DashboardPageProps {
  onInvestigate: (vehicleId: string) => void;
  onNavigateInventory: () => void;
  onNavigateActions: () => void;
  refreshToken: number;
}

export const DashboardPage: React.FC<DashboardPageProps> = ({
  onInvestigate,
  onNavigateInventory,
  onNavigateActions,
  refreshToken,
}) => {
  const [location, setLocation] = useState('All');
  const [category, setCategory] = useState('All');
  const [data, setData] = useState<DashboardResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [currency, setCurrency] = useState<'USD' | 'INR'>('USD');
  const USD_TO_INR=92;
  const formatCurrency = (amountInUsd: number) => {
    if (currency === 'INR') {
      const inrAmount = Math.round(amountInUsd * USD_TO_INR);
      return `₹${inrAmount.toLocaleString('en-IN')}`;
    }
    return `$${Math.round(amountInUsd).toLocaleString('en-US')}`;
  };


  const fetchData = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getDashboard(location, category);
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load dashboard');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
  }, [location, category, refreshToken]);

  if (loading && !data) {
    return (
      <div className="space-y-6 animate-pulse">
        <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-5 gap-4">
          {Array.from({ length: 5 }).map((_, i) => (
            <div key={i} className="h-28 bg-white rounded-xl border border-slate-200" />
          ))}
        </div>
        <div className="h-80 bg-white rounded-xl border border-slate-200" />
      </div>
    );
  }

  if (error || !data) {
    return (
      <EmptyState
        isError
        title="Unable to load dashboard telemetry"
        description={error ?? 'Backend API did not respond.'}
        actionLabel="Retry"
        onAction={fetchData}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header & Filters */}
      <div className="flex flex-col md:flex-row md:items-center justify-between gap-4">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Lot Intelligence Overview</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Live prediction-vs-age monitoring across used vehicle inventory
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-3">
          <div className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-1.5 shadow-sm">
            <Filter className="w-4 h-4 text-slate-400" />
            <select
              aria-label="Filter by dealership location"
              value={location}
              onChange={(e) => setLocation(e.target.value)}
              className="text-sm text-slate-700 bg-transparent focus:outline-none"
            >
              <option value="All">All Dealerships</option>
              {data.locations.map((loc) => (
                <option key={loc} value={loc}>
                  {loc}
                </option>
              ))}
            </select>
          </div>

          <div className="flex items-center gap-2 bg-white border border-slate-200 rounded-lg px-3 py-1.5 shadow-sm">
            <select
              aria-label="Filter by vehicle category"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
              className="text-sm text-slate-700 bg-transparent focus:outline-none"
            >
              <option value="All">All Categories</option>
              {data.categories.map((cat) => (
                <option key={cat} value={cat}>
                  {cat}
                </option>
              ))}
            </select>
          </div>

          <div className="inline-flex items-center bg-white border border-slate-200 rounded-lg p-0.5 shadow-sm text-xs font-medium">
            <button
              type="button"
              onClick={() => setCurrency('USD')}
              className={`px-2.5 py-1 rounded-md transition-colors ${
                currency === 'USD'
                  ? 'bg-slate-900 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              $ USD
            </button>
            <button
              type="button"
              onClick={() => setCurrency('INR')}
              className={`px-2.5 py-1 rounded-md transition-colors ${
                currency === 'INR'
                  ? 'bg-teal-600 text-white shadow-sm'
                  : 'text-slate-600 hover:text-slate-900'
              }`}
            >
              ₹ INR
            </button>
          </div>
        </div>
      </div>

      {/* KPI Row */}
      <div className="grid grid-cols-1 sm:grid-cols-2 xl:grid-cols-5 gap-4">
        <MetricCard
          title="Total Inventory"
          value={data.total_vehicles}
          subtitle="Active used vehicles"
          icon={Car}
          accent="blue"
        />
        <MetricCard
          title="Flagged as Aging"
          value={data.aging_vehicles_count}
          subtitle={`${data.aging_vehicles_pct}% beyond predicted turn`}
          icon={AlertTriangle}
          accent="rose"
        />
        <MetricCard
          title="Avg Inventory Age"
          value={`${data.avg_inventory_age}d`}
          subtitle="Current lot dwell time"
          icon={Clock}
          accent="amber"
        />
        <MetricCard
          title="Avg Predicted Turn"
          value={`${data.avg_predicted_days_to_sell}d`}
          subtitle={`ML estimate (MAE ±${data.model_mae}d)`}
          icon={TrendingUp}
          accent="teal"
        />
        <MetricCard
          title="Holding Cost Exposure"
          value={formatCurrency(data.estimated_holding_cost_exposure)}
          subtitle={`${formatCurrency(data.excess_holding_cost_exposure)} excess days (${formatCurrency(42)}/day)`}
          icon={currency === 'INR' ? IndianRupee : DollarSign}
          accent="slate"
        />
      </div>

      {data.total_vehicles === 0 ? (
        <EmptyState
          title="No vehicles match these filters"
          description="Try resetting dealership location or vehicle category filters."
          actionLabel="Reset Filters"
          onAction={() => {
            setLocation('All');
            setCategory('All');
          }}
        />
      ) : (
        <>
          {/* Charts Row */}
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
            <div className="lg:col-span-2 bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">
                    Inventory Aging vs Predicted Selling Window
                  </h2>
                  <p className="text-xs text-slate-500">
                    Vehicle volume by lot age bucket with average actual vs predicted days
                  </p>
                </div>
              </div>
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <ComposedChart data={data.aging_trend}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="bucket" tick={{ fontSize: 12, fill: '#64748b' }} />
                    <YAxis yAxisId="left" tick={{ fontSize: 12, fill: '#64748b' }} />
                    <YAxis
                      yAxisId="right"
                      orientation="right"
                      tick={{ fontSize: 12, fill: '#64748b' }}
                    />
                    <Tooltip
                      contentStyle={{
                        borderRadius: '8px',
                        borderColor: '#e2e8f0',
                        fontSize: '12px',
                      }}
                    />
                    <Legend wrapperStyle={{ fontSize: '12px' }} />
                    <Bar
                      yAxisId="left"
                      dataKey="vehicle_count"
                      name="Vehicle Count"
                      fill="#0d9488"
                      radius={[4, 4, 0, 0]}
                      barSize={32}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="avg_actual"
                      name="Avg Actual Days"
                      stroke="#0f172a"
                      strokeWidth={2}
                      dot={{ r: 3 }}
                    />
                    <Line
                      yAxisId="right"
                      type="monotone"
                      dataKey="avg_predicted"
                      name="Avg Predicted Days"
                      stroke="#0284c7"
                      strokeWidth={2}
                      strokeDasharray="4 4"
                      dot={{ r: 3 }}
                    />
                  </ComposedChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 flex flex-col">
              <div className="mb-4">
                <h2 className="text-sm font-semibold text-slate-900">Inventory Risk Distribution</h2>
                <p className="text-xs text-slate-500">
                  Rule-based classification from predicted turn gap
                </p>
              </div>
              <div className="h-52">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={data.risk_distribution} layout="vertical" margin={{ left: 8, right: 16 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                    <XAxis type="number" tick={{ fontSize: 12, fill: '#64748b' }} />
                    <YAxis
                      dataKey="risk_level"
                      type="category"
                      tick={{ fontSize: 12, fill: '#334155', fontWeight: 500 }}
                      width={65}
                    />
                    <Tooltip
                      contentStyle={{
                        borderRadius: '8px',
                        borderColor: '#e2e8f0',
                        fontSize: '12px',
                      }}
                    />
                    <Bar dataKey="count" name="Vehicles" radius={[0, 4, 4, 0]} barSize={22}>
                      {data.risk_distribution.map((entry) => (
                        <Cell key={entry.risk_level} fill={RISK_COLORS[entry.risk_level]} />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="mt-auto pt-3 border-t border-slate-100 grid grid-cols-2 gap-2">
                {data.risk_distribution.map((item) => (
                  <div
                    key={item.risk_level}
                    className="flex items-center justify-between text-xs px-2.5 py-1.5 rounded-lg bg-slate-50"
                  >
                    <RiskBadge level={item.risk_level} />
                    <span className="font-semibold text-slate-800 tabular-nums">
                      {item.count} ({item.percentage}%)
                    </span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Bottom Panels: Top 5 Attention & Recent Manager Actions */}
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">
                    Top 5 Vehicles Requiring Immediate Attention
                  </h2>
                  <p className="text-xs text-slate-500">Ranked by days beyond predicted selling period</p>
                </div>
                <button
                  onClick={onNavigateInventory}
                  className="text-xs font-medium text-teal-600 hover:text-teal-700 inline-flex items-center gap-1"
                >
                  View all <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>

              <div className="divide-y divide-slate-100">
                {data.top_attention_vehicles.map((v) => (
                  <div
                    key={v.id}
                    onClick={() => onInvestigate(v.id)}
                    className="py-3 flex items-center justify-between gap-3 hover:bg-slate-50/80 -mx-2 px-2 rounded-lg cursor-pointer transition-colors"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="text-xs font-semibold text-teal-700 bg-teal-50 px-2 py-0.5 rounded">
                          {v.id}
                        </span>
                        <span className="text-sm font-medium text-slate-900 truncate">
                          {v.year} {v.make} {v.model}
                        </span>
                      </div>
                      <div className="mt-1 text-xs text-slate-500 flex items-center gap-3">
                        <span>{v.dealership_location}</span>
                        <span>•</span>
                        <span className="tabular-nums">
                          {v.days_in_inventory}d on lot (est. {v.predicted_days_to_sell.toFixed(0)}d)
                        </span>
                        <span>•</span>
                        <span className="tabular-nums font-medium text-slate-700">
                          {v.price_diff_pct >= 0 ? '+' : ''}
                          {v.price_diff_pct}% vs median
                        </span>
                      </div>
                    </div>
                    <div className="flex items-center gap-2.5 shrink-0">
                      <div className="text-right">
                        <div className="text-xs font-semibold text-rose-600 tabular-nums">
                          +{v.days_beyond_prediction.toFixed(0)}d
                        </div>
                        <div className="text-[11px] text-slate-400">beyond</div>
                      </div>
                      <RiskBadge level={v.risk_level} />
                    </div>
                  </div>
                ))}
              </div>
            </div>

            <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-sm font-semibold text-slate-900">Recent Manager Actions</h2>
                  <p className="text-xs text-slate-500">
                    Audit trail of dealership recommendations & approvals
                  </p>
                </div>
                <button
                  onClick={onNavigateActions}
                  className="text-xs font-medium text-teal-600 hover:text-teal-700 inline-flex items-center gap-1"
                >
                  Action Centre <ArrowRight className="w-3.5 h-3.5" />
                </button>
              </div>

              {data.recent_actions.length === 0 ? (
                <div className="text-sm text-slate-500 py-8 text-center">
                  No manager actions logged for this filter yet.
                </div>
              ) : (
                <div className="divide-y divide-slate-100">
                  {data.recent_actions.map((act) => (
                    <div key={act.id} className="py-3 flex items-start justify-between gap-3">
                      <div className="min-w-0">
                        <div className="flex items-center gap-2">
                          <button
                            onClick={() => onInvestigate(act.vehicle_id)}
                            className="text-xs font-semibold text-sky-700 hover:underline"
                          >
                            {act.vehicle_id}
                          </button>
                          <span className="text-sm font-medium text-slate-900 truncate">
                            {act.action_type}
                          </span>
                        </div>
                        <p className="mt-0.5 text-xs text-slate-500 truncate">{act.reason}</p>
                        <div className="mt-1 text-[11px] text-slate-400">
                          Assigned: <span className="text-slate-600">{act.assigned_to}</span>
                        </div>
                      </div>
                      <div className="shrink-0 flex flex-col items-end gap-1">
                        <StatusBadge status={act.status} />
                        <span className="text-[11px] text-slate-400">
                          {new Date(act.updated_at).toLocaleDateString()}
                        </span>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        </>
      )}
    </div>
  );
};
