import React from 'react';
import type { RiskLevel } from '../types';

const RISK_STYLES: Record<RiskLevel, string> = {
  Low: 'bg-emerald-50 text-emerald-700 border-emerald-200',
  Medium: 'bg-amber-50 text-amber-700 border-amber-200',
  High: 'bg-orange-50 text-orange-700 border-orange-200',
  Critical: 'bg-rose-50 text-rose-700 border-rose-200',
};

const DOT_STYLES: Record<RiskLevel, string> = {
  Low: 'bg-emerald-500',
  Medium: 'bg-amber-500',
  High: 'bg-orange-500',
  Critical: 'bg-rose-500',
};

export const RiskBadge: React.FC<{ level: RiskLevel }> = ({ level }) => {
  return (
    <span
      className={`inline-flex items-center gap-1.5 px-2.5 py-0.5 rounded-full text-xs font-medium border ${RISK_STYLES[level] ?? RISK_STYLES.Low}`}
    >
      <span className={`w-1.5 h-1.5 rounded-full ${DOT_STYLES[level] ?? DOT_STYLES.Low}`} />
      {level}
    </span>
  );
};
