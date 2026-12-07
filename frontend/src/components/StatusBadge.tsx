import React from 'react';

const STATUS_STYLES: Record<string, string> = {
  Pending: 'bg-slate-100 text-slate-700 border-slate-200',
  Approved: 'bg-sky-50 text-sky-700 border-sky-200',
  'In Progress': 'bg-teal-50 text-teal-700 border-teal-200',
  Completed: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Rejected: 'bg-rose-50 text-rose-700 border-rose-200',
  'Not Started': 'bg-slate-100 text-slate-600 border-slate-200',
  'In Review': 'bg-sky-50 text-sky-700 border-sky-200',
  'Action Pending': 'bg-amber-50 text-amber-700 border-amber-200',
  'Action Taken': 'bg-teal-50 text-teal-700 border-teal-200',
  Resolved: 'bg-emerald-50 text-emerald-700 border-emerald-200',
};

export const StatusBadge: React.FC<{ status: string }> = ({ status }) => {
  const cls = STATUS_STYLES[status] ?? 'bg-slate-100 text-slate-700 border-slate-200';
  return (
    <span className={`inline-flex items-center px-2.5 py-0.5 rounded-md text-xs font-medium border ${cls}`}>
      {status}
    </span>
  );
};
