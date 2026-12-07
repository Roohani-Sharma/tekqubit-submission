import React from 'react';
import type { LucideIcon } from 'lucide-react';

interface MetricCardProps {
  title: string;
  value: string | number;
  subtitle?: string;
  icon: LucideIcon;
  accent?: 'teal' | 'blue' | 'amber' | 'rose' | 'slate';
}

const ACCENT_MAP = {
  teal: 'bg-teal-50 text-teal-600 border-teal-100',
  blue: 'bg-sky-50 text-sky-600 border-sky-100',
  amber: 'bg-amber-50 text-amber-600 border-amber-100',
  rose: 'bg-rose-50 text-rose-600 border-rose-100',
  slate: 'bg-slate-100 text-slate-600 border-slate-200',
};

export const MetricCard: React.FC<MetricCardProps> = ({
  title,
  value,
  subtitle,
  icon: Icon,
  accent = 'teal',
}) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200/80 shadow-sm p-5 flex items-start justify-between gap-4">
      <div className="min-w-0">
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">{title}</p>
        <p className="mt-2 text-2xl font-semibold text-slate-900 tabular-nums">{value}</p>
        {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
      </div>
      <div className={`p-2.5 rounded-lg border shrink-0 ${ACCENT_MAP[accent]}`}>
        <Icon className="w-5 h-5" />
      </div>
    </div>
  );
};
