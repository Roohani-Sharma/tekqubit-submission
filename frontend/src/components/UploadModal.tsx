import React, { useState } from 'react';
import { FileSpreadsheet, Upload, X } from 'lucide-react';
import { api } from '../api/client';
import type { UploadResponse } from '../types';

export const UploadModal: React.FC<{
  open: boolean;
  onClose: () => void;
  onUploaded: () => void;
}> = ({ open, onClose, onUploaded }) => {
  const [file, setFile] = useState<File | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<UploadResponse | null>(null);

  if (!open) return null;

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!file) return;
    setLoading(true);
    setError(null);
    setResult(null);
    try {
      const res = await api.uploadInventoryCsv(file);
      setResult(res);
      onUploaded();
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Upload failed');
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="fixed inset-0 z-50 bg-slate-900/50 flex items-center justify-center p-4">
      <div className="bg-white rounded-xl border border-slate-200 shadow-xl max-w-lg w-full p-6">
        <div className="flex items-center justify-between pb-3 border-b border-slate-100">
          <div className="flex items-center gap-2.5">
            <FileSpreadsheet className="w-5 h-5 text-teal-600" />
            <h2 className="text-base font-semibold text-slate-900">Import Vehicle Inventory CSV</h2>
          </div>
          <button onClick={onClose} className="p-1 text-slate-400 hover:text-slate-600 rounded-md">
            <X className="w-5 h-5" />
          </button>
        </div>

        <form onSubmit={handleSubmit} className="mt-4 space-y-4">
          <p className="text-xs text-slate-600 leading-relaxed">
            Upload a CSV containing <code className="bg-slate-100 px-1 rounded">id</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">make</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">model</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">year</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">mileage</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">category</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">dealership_location</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">listed_price</code>,{' '}
            <code className="bg-slate-100 px-1 rounded">comparable_market_median</code>, and{' '}
            <code className="bg-slate-100 px-1 rounded">days_in_inventory</code>. LotLens scores new rows
            with the trained ML model and updates risk levels automatically.
          </p>

          <label className="block border-2 border-dashed border-slate-200 rounded-lg p-6 text-center cursor-pointer hover:border-teal-400 transition-colors">
            <Upload className="w-6 h-6 text-slate-400 mx-auto mb-2" />
            <span className="text-sm font-medium text-slate-700">
              {file ? file.name : 'Choose a .csv file to upload'}
            </span>
            <input
              type="file"
              accept=".csv"
              className="hidden"
              onChange={(e) => setFile(e.target.files?.[0] ?? null)}
            />
          </label>

          {error && (
            <div className="p-3 rounded-lg bg-rose-50 border border-rose-200 text-xs text-rose-700">
              {error}
            </div>
          )}

          {result && (
            <div className="p-3 rounded-lg bg-emerald-50 border border-emerald-200 text-xs text-emerald-800 space-y-1">
              <div className="font-semibold">Import complete</div>
              <div>
                Processed {result.rows_processed} rows: {result.vehicles_added} added,{' '}
                {result.vehicles_updated} updated.
              </div>
            </div>
          )}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={onClose}
              className="px-4 py-2 rounded-lg border border-slate-200 text-sm font-medium text-slate-700 hover:bg-slate-50"
            >
              Close
            </button>
            <button
              type="submit"
              disabled={!file || loading}
              className="px-4 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 disabled:opacity-50 text-white text-sm font-medium transition-colors"
            >
              {loading ? 'Scoring & Importing...' : 'Upload & Score'}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
};
