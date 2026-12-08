import React, { useEffect, useState } from 'react';
import { ArrowUpDown, ChevronRight, Search } from 'lucide-react';
import { api } from '../api/client';
import type { VehicleSummary } from '../types';
import { EmptyState } from '../components/EmptyState';
import { RiskBadge } from '../components/RiskBadge';
import { StatusBadge } from '../components/StatusBadge';

const INVESTIGATION_STATUSES = [
  'Not Started',
  'In Review',
  'Action Pending',
  'Action Taken',
  'Resolved',
];

interface InventoryPageProps {
  locations: string[];
  categories: string[];
  onInvestigate: (vehicleId: string) => void;
  refreshToken: number;
}

export const InventoryPage: React.FC<InventoryPageProps> = ({
  locations,
  categories,
  onInvestigate,
  refreshToken,
}) => {
  const [search, setSearch] = useState('');
  const [riskLevel, setRiskLevel] = useState('All');
  const [location, setLocation] = useState('All');
  const [category, setCategory] = useState('All');
  const [investigationStatus, setInvestigationStatus] = useState('All');
  const [sortBy, setSortBy] = useState('days_in_inventory');
  const [sortDir, setSortDir] = useState<'asc' | 'desc'>('desc');
  const [vehicles, setVehicles] = useState<VehicleSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const loadVehicles = async () => {
    setLoading(true);
    setError(null);
    try {
      const res = await api.getVehicles({
        search,
        risk_level: riskLevel,
        location,
        category,
        investigation_status: investigationStatus,
        sort_by: sortBy,
        sort_dir: sortDir,
      });
      setVehicles(res);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to load inventory');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    const timer = setTimeout(() => {
      loadVehicles();
    }, 150);
    return () => clearTimeout(timer);
  }, [search, riskLevel, location, category, investigationStatus, sortBy, sortDir, refreshToken]);

  const toggleSort = (col: string) => {
    if (sortBy === col) {
      setSortDir((prev) => (prev === 'desc' ? 'asc' : 'desc'));
    } else {
      setSortBy(col);
      setSortDir('desc');
    }
  };

  return (
    <div className="space-y-5">
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">Inventory Management</h1>
          <p className="text-sm text-slate-500 mt-0.5">
            Click any vehicle row to launch signal investigation and AI explanation
          </p>
        </div>
        <div className="text-xs font-medium text-slate-500 bg-white px-3 py-1.5 rounded-lg border border-slate-200 tabular-nums">
          Showing {vehicles.length} vehicles
        </div>
      </div>

      {/* Filter Bar */}
      <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-4 flex flex-col lg:flex-row gap-3">
        <div className="relative flex-1">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-1/2 -translate-y-1/2" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search by Vehicle ID (e.g. INV-1024), make, model, or VIN..."
            className="w-full pl-9 pr-3 py-2 text-sm border border-slate-200 rounded-lg focus:outline-none focus:ring-2 focus:ring-teal-500/30 focus:border-teal-500"
          />
        </div>

        <div className="flex flex-wrap gap-3">
          <select
            aria-label="Filter by risk level"
            value={riskLevel}
            onChange={(e) => setRiskLevel(e.target.value)}
            className="px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
          >
            <option value="All">All Risk Levels</option>
            <option value="Critical">Critical Risk</option>
            <option value="High">High Risk</option>
            <option value="Medium">Medium Risk</option>
            <option value="Low">Low Risk</option>
          </select>

          <select
            aria-label="Filter by dealership"
            value={location}
            onChange={(e) => setLocation(e.target.value)}
            className="px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
          >
            <option value="All">All Dealerships</option>
            {locations.map((loc) => (
              <option key={loc} value={loc}>
                {loc}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by category"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
          >
            <option value="All">All Categories</option>
            {categories.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <select
            aria-label="Filter by investigation status"
            value={investigationStatus}
            onChange={(e) => setInvestigationStatus(e.target.value)}
            className="px-3 py-2 text-sm border border-slate-200 rounded-lg bg-white text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-500/30"
          >
            <option value="All">All Statuses</option>
            {INVESTIGATION_STATUSES.map((st) => (
              <option key={st} value={st}>
                {st}
              </option>
            ))}
          </select>

          <button
            onClick={() => toggleSort('days_in_inventory')}
            className="inline-flex items-center gap-1.5 px-3 py-2 text-sm border border-slate-200 rounded-lg bg-slate-50 hover:bg-slate-100 text-slate-700 font-medium transition-colors"
          >
            <ArrowUpDown className="w-3.5 h-3.5 text-slate-500" />
            Age ({sortBy === 'days_in_inventory' ? (sortDir === 'desc' ? 'Oldest' : 'Newest') : 'Sort'})
          </button>
        </div>
      </div>

      {/* Table */}
      {error ? (
        <EmptyState
          isError
          title="Could not load inventory"
          description={error}
          actionLabel="Retry"
          onAction={loadVehicles}
        />
      ) : !loading && vehicles.length === 0 ? (
        <EmptyState
          title="No matching vehicles found"
          description="Adjust your search term, risk level, or dealership filter."
          actionLabel="Clear Filters"
          onAction={() => {
            setSearch('');
            setRiskLevel('All');
            setLocation('All');
            setCategory('All');
            setInvestigationStatus('All');
          }}
        />
      ) : (
        <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-slate-50/90 border-b border-slate-200 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                  <th className="py-3 px-4">Vehicle ID</th>
                  <th className="py-3 px-4">Make & Model</th>
                  <th className="py-3 px-4">Year</th>
                  <th className="py-3 px-4 text-right">Mileage</th>
                  <th className="py-3 px-4 text-right">Listed Price</th>
                  <th className="py-3 px-4 text-right">Market Median</th>
                  <th
                    className="py-3 px-4 text-right cursor-pointer hover:text-slate-800"
                    onClick={() => toggleSort('days_in_inventory')}
                  >
                    Days in Inv.
                  </th>
                  <th
                    className="py-3 px-4 text-right cursor-pointer hover:text-slate-800"
                    onClick={() => toggleSort('predicted_days_to_sell')}
                  >
                    Pred. Days
                  </th>
                  <th
                    className="py-3 px-4 text-right cursor-pointer hover:text-slate-800"
                    onClick={() => toggleSort('days_beyond_prediction')}
                  >
                    Beyond Pred.
                  </th>
                  <th className="py-3 px-4">Risk Level</th>
                  <th className="py-3 px-4">Status</th>
                  <th className="py-3 px-3"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 text-sm">
                {vehicles.map((v) => {
                  const beyondPositive = v.days_beyond_prediction > 0;
                  return (
                    <tr
                      key={v.id}
                      onClick={() => onInvestigate(v.id)}
                      className="hover:bg-teal-50/40 cursor-pointer transition-colors"
                    >
                      <td className="py-3 px-4 font-semibold text-teal-700 whitespace-nowrap">
                        {v.id}
                      </td>
                      <td className="py-3 px-4">
                        <div className="font-medium text-slate-900">
                          {v.make} {v.model}
                        </div>
                        <div className="text-xs text-slate-500">
                          {v.trim} • {v.dealership_location}
                        </div>
                      </td>
                      <td className="py-3 px-4 text-slate-700 tabular-nums">{v.year}</td>
                      <td className="py-3 px-4 text-right text-slate-700 tabular-nums">
                        {v.mileage.toLocaleString()} mi
                      </td>
                      <td className="py-3 px-4 text-right font-medium text-slate-900 tabular-nums">
                        ${v.listed_price.toLocaleString()}
                        <div
                          className={`text-[11px] ${
                            v.price_diff_pct > 4 ? 'text-rose-600' : 'text-slate-400'
                          }`}
                        >
                          {v.price_diff_pct >= 0 ? '+' : ''}
                          {v.price_diff_pct}%
                        </div>
                      </td>
                      <td className="py-3 px-4 text-right text-slate-600 tabular-nums">
                        ${v.comparable_market_median.toLocaleString()}
                      </td>
                      <td className="py-3 px-4 text-right font-semibold text-slate-900 tabular-nums">
                        {v.days_in_inventory}d
                      </td>
                      <td className="py-3 px-4 text-right text-slate-600 tabular-nums">
                        {v.predicted_days_to_sell.toFixed(0)}d
                      </td>
                      <td
                        className={`py-3 px-4 text-right font-semibold tabular-nums ${
                          v.days_beyond_prediction >= 15
                            ? 'text-rose-600'
                            : beyondPositive
                              ? 'text-amber-600'
                              : 'text-emerald-600'
                        }`}
                      >
                        {beyondPositive ? '+' : ''}
                        {v.days_beyond_prediction.toFixed(0)}d
                      </td>
                      <td className="py-3 px-4">
                        <RiskBadge level={v.risk_level} />
                      </td>
                      <td className="py-3 px-4">
                        <StatusBadge status={v.investigation_status} />
                      </td>
                      <td className="py-3 px-3 text-slate-400">
                        <ChevronRight className="w-4 h-4" />
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
};
