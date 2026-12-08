import React, { useEffect, useState } from 'react';
import { Cpu, Download } from 'lucide-react';
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../api/client';
import type { AnalyticsResponse } from '../types';
import { EmptyState } from '../components/EmptyState';

export const AnalyticsPage: React.FC<{ refreshToken: number }> = ({ refreshToken }) => {
  const [data, setData] = useState<AnalyticsResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadAnalytics = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getAnalytics();
      setData(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load analytics');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadAnalytics();
  }, [refreshToken]);

  const handleCsvExport = () => {
    window.location.href = '/api/analytics/export';
  };

  if (loading && !data) {
    return (
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 animate-pulse">
        {Array.from({ length: 4 }).map((_, i) => (
          <div key={i} className="h-72 bg-white rounded-xl border border-slate-200" />
        ))}
      </div>
    );
  }

  if (error || !data) {
    return (
      <EmptyState
        isError
        title="Unable to load analytics"
        description={error ?? 'Backend analytics endpoint unavailable.'}
        actionLabel="Retry"
        onAction={loadAnalytics}
      />
    );
  }

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Analytics & Reports</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Portfolio-wide aging patterns, pricing elasticity, and ML model diagnostics
          </p>
        </div>

        <button
          onClick={handleCsvExport}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-slate-900 hover:bg-slate-800 text-white text-sm font-medium transition-colors"
        >
          <Download className="w-4 h-4" />
          Export Inventory CSV
        </button>
      </div>

      {/* ML Model Transparency Card */}
      {data.model_info?.model_name && (
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 space-y-4">
          <div className="flex flex-col lg:flex-row lg:items-center justify-between gap-4">
            <div className="flex items-start gap-3">
              <div className="p-2.5 rounded-lg bg-teal-50 text-teal-600 border border-teal-100">
                <Cpu className="w-5 h-5" />
              </div>
              <div>
                <h2 className="text-sm font-semibold text-slate-900">
                  {data.model_info.model_name} — Evaluation Summary
                </h2>
                <p className="text-xs text-slate-500 mt-0.5">{data.synthetic_notice}</p>
              </div>
            </div>
            <div className="flex flex-wrap gap-4 text-xs">
              <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500">Holdout MAE:</span>{' '}
                <span className="font-semibold text-slate-900 tabular-nums">
                  ±{data.model_info.mae} days
                </span>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500">RMSE:</span>{' '}
                <span className="font-semibold text-slate-900 tabular-nums">
                  {data.model_info.rmse}d
                </span>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500">R²:</span>{' '}
                <span className="font-semibold text-slate-900 tabular-nums">
                  {data.model_info.r2_score}
                </span>
              </div>
              <div className="px-3 py-1.5 rounded-lg bg-slate-50 border border-slate-200">
                <span className="text-slate-500">Split:</span>{' '}
                <span className="font-semibold text-slate-900 tabular-nums">
                  {data.model_info.train_size} train / {data.model_info.test_size} test
                </span>
              </div>
            </div>
          </div>

          {data.model_info.feature_importances?.length > 0 && (
            <div className="pt-4 border-t border-slate-100">
              <div className="flex items-center justify-between mb-2">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Turn-Time Model Feature Importances (% contribution, leakage-free)
                </h3>
                <span className="text-[11px] text-slate-400">
                  days_in_inventory excluded from training
                </span>
              </div>
              <div className="h-56">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={data.model_info.feature_importances}
                    layout="vertical"
                    margin={{ left: 16, right: 24, top: 4, bottom: 4 }}
                  >
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" horizontal={false} />
                    <XAxis
                      type="number"
                      unit="%"
                      tick={{ fontSize: 11, fill: '#64748b' }}
                    />
                    <YAxis
                      dataKey="feature"
                      type="category"
                      width={150}
                      tick={{ fontSize: 11, fill: '#334155', fontWeight: 500 }}
                    />
                    <Tooltip
                      formatter={(value: number) => [`${value}%`, 'Importance']}
                      contentStyle={{ borderRadius: '8px', fontSize: '12px' }}
                    />
                    <Bar
                      dataKey="importance"
                      name="Importance (%)"
                      fill="#0d9488"
                      radius={[0, 4, 4, 0]}
                      barSize={16}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}
        </div>
      )}

      {/* Charts Grid */}
      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        {/* 1. Inventory Aging Distribution */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900">Inventory Aging Distribution</h3>
          <p className="text-xs text-slate-500 mb-4">Total units vs units exceeding predicted turn</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.aging_distribution}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="range" tick={{ fontSize: 12, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: '8px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="total" name="Total Vehicles" fill="#0284c7" radius={[4, 4, 0, 0]} />
                <Bar dataKey="aging_flagged" name="Aging Flagged" fill="#e11d48" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 2. Average Days by Vehicle Category */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900">
            Average Days in Inventory vs Predicted Turn by Category
          </h3>
          <p className="text-xs text-slate-500 mb-4">Category-level turn performance</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.avg_days_by_category}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="category" tick={{ fontSize: 12, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: '8px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="avg_days_in_inventory" name="Avg Lot Age (d)" fill="#0f172a" radius={[4, 4, 0, 0]} />
                <Bar dataKey="avg_predicted_days" name="Avg Predicted (d)" fill="#0d9488" radius={[4, 4, 0, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 3. High-Risk Inventory by Dealership */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900">High-Risk Inventory by Dealership</h3>
          <p className="text-xs text-slate-500 mb-4">Stacked risk breakdown per rooftop</p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.high_risk_by_dealership}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="dealership" tick={{ fontSize: 11, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: '8px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar dataKey="critical" stackId="a" name="Critical" fill="#e11d48" />
                <Bar dataKey="high" stackId="a" name="High" fill="#f97316" />
                <Bar dataKey="medium" stackId="a" name="Medium" fill="#f59e0b" />
                <Bar dataKey="low" stackId="a" name="Low" fill="#10b981" />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 4. Price-Position Analysis */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900">Price-Position Analysis</h3>
          <p className="text-xs text-slate-500 mb-4">
            Average days beyond prediction across price-vs-median bands
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={data.price_position_analysis}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="band" tick={{ fontSize: 10, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: '8px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Bar
                  dataKey="avg_days_in_inventory"
                  name="Avg Days on Lot"
                  fill="#0284c7"
                  radius={[4, 4, 0, 0]}
                />
                <Bar
                  dataKey="avg_days_beyond"
                  name="Avg Days Beyond Est."
                  fill="#f97316"
                  radius={[4, 4, 0, 0]}
                />
              </BarChart>
            </ResponsiveContainer>
          </div>
        </div>

        {/* 5. Recommendation Completion Rates */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900">Recommendation Completion Rates</h3>
          <p className="text-xs text-slate-500 mb-4">Workflow status across all logged actions</p>
          <div className="space-y-3 mt-2">
            {data.recommendation_completion.map((item) => (
              <div key={item.status} className="space-y-1">
                <div className="flex items-center justify-between text-xs">
                  <span className="font-medium text-slate-700">{item.status}</span>
                  <span className="text-slate-500 tabular-nums">
                    {item.count} ({item.percentage}%)
                  </span>
                </div>
                <div className="w-full h-2.5 bg-slate-100 rounded-full overflow-hidden">
                  <div
                    className="h-full bg-teal-600 rounded-full"
                    style={{ width: `${Math.min(100, item.percentage)}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* 6. Inventory Movement Over Time */}
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5">
          <h3 className="text-sm font-semibold text-slate-900">Inventory Cohort Movement Over Time</h3>
          <p className="text-xs text-slate-500 mb-4">
            Weekly arrival cohorts retained on lot (healthy pace vs aging at risk)
          </p>
          <div className="h-64">
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={data.inventory_movement_over_time}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                <XAxis dataKey="period" tick={{ fontSize: 12, fill: '#64748b' }} />
                <YAxis tick={{ fontSize: 12, fill: '#64748b' }} />
                <Tooltip contentStyle={{ borderRadius: '8px', fontSize: '12px' }} />
                <Legend wrapperStyle={{ fontSize: '12px' }} />
                <Area
                  type="monotone"
                  dataKey="healthy_pace"
                  stackId="1"
                  name="Healthy Pace"
                  stroke="#0d9488"
                  fill="#99f6e4"
                />
                <Area
                  type="monotone"
                  dataKey="aging_at_risk"
                  stackId="1"
                  name="Aging at Risk"
                  stroke="#e11d48"
                  fill="#fecdd3"
                />
              </AreaChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
};
