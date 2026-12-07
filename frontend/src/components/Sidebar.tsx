import React from 'react';
import {
  BarChart3,
  Car,
  CheckSquare,
  LayoutDashboard,
  Microscope,
  ShieldCheck,
  Upload,
} from 'lucide-react';

export type NavPage =
  | 'dashboard'
  | 'inventory'
  | 'investigation'
  | 'actions'
  | 'analytics';

interface SidebarProps {
  activePage: NavPage;
  onNavigate: (page: NavPage) => void;
  onOpenUpload: () => void;
  pendingActionsCount: number;
  modelMae: number;
}

const NAV_ITEMS: { id: NavPage; label: string; icon: React.ElementType; desc: string }[] = [
  { id: 'dashboard', label: 'Overview', icon: LayoutDashboard, desc: 'Lot health & KPIs' },
  { id: 'inventory', label: 'Inventory', icon: Car, desc: 'Search & aging triage' },
  { id: 'investigation', label: 'Investigation', icon: Microscope, desc: 'Signals & AI explain' },
  { id: 'actions', label: 'Action Centre', icon: CheckSquare, desc: 'Manager approvals' },
  { id: 'analytics', label: 'Analytics & Reports', icon: BarChart3, desc: 'Trends & CSV export' },
];

export const Sidebar: React.FC<SidebarProps> = ({
  activePage,
  onNavigate,
  onOpenUpload,
  pendingActionsCount,
  modelMae,
}) => {
  return (
    <aside className="w-64 shrink-0 bg-slate-900 text-slate-100 flex flex-col min-h-screen border-r border-slate-800">
      {/* Brand */}
      <div className="px-5 py-5 border-b border-slate-800/80 flex items-center gap-3">
        <div className="w-9 h-9 rounded-lg bg-teal-600 flex items-center justify-center text-white font-bold tracking-tight shadow-sm">
          LL
        </div>
        <div>
          <div className="text-base font-semibold tracking-tight text-white">LotLens</div>
          <div className="text-[11px] text-slate-400">Inventory Intelligence</div>
        </div>
      </div>

      {/* Navigation */}
      <nav className="flex-1 px-3 py-4 space-y-1">
        {NAV_ITEMS.map((item) => {
          const Icon = item.icon;
          const active = activePage === item.id;
          return (
            <button
              key={item.id}
              onClick={() => onNavigate(item.id)}
              className={`w-full flex items-center justify-between px-3 py-2.5 rounded-lg text-left transition-colors ${
                active
                  ? 'bg-slate-800 text-white border-l-2 border-teal-500'
                  : 'text-slate-300 hover:bg-slate-800/60 hover:text-white'
              }`}
            >
              <div className="flex items-center gap-3 min-w-0">
                <Icon className={`w-4 h-4 shrink-0 ${active ? 'text-teal-400' : 'text-slate-400'}`} />
                <div className="truncate">
                  <div className="text-sm font-medium leading-tight">{item.label}</div>
                  <div className="text-[11px] text-slate-400 truncate">{item.desc}</div>
                </div>
              </div>
              {item.id === 'actions' && pendingActionsCount > 0 && (
                <span className="ml-2 px-2 py-0.5 text-[11px] font-semibold rounded-full bg-teal-600/20 text-teal-300 border border-teal-500/30 tabular-nums">
                  {pendingActionsCount}
                </span>
              )}
            </button>
          );
        })}

        <div className="pt-4 mt-4 border-t border-slate-800">
          <button
            onClick={onOpenUpload}
            className="w-full flex items-center gap-3 px-3 py-2.5 rounded-lg text-slate-300 hover:bg-slate-800/60 hover:text-white text-sm font-medium transition-colors"
          >
            <Upload className="w-4 h-4 text-sky-400" />
            Import Inventory CSV
          </button>
        </div>
      </nav>

      {/* Principle & ML Status */}
      <div className="p-4 m-3 rounded-xl bg-slate-800/70 border border-slate-700/60 space-y-2.5">
        <div className="flex items-center gap-2 text-xs font-semibold text-teal-300">
          <ShieldCheck className="w-4 h-4 shrink-0" />
          Human-in-the-Loop
        </div>
        <p className="text-[11px] leading-relaxed text-slate-300">
          The model finds the signal. Logic validates it. AI explains it. A human decides.
        </p>
        <div className="pt-2 border-t border-slate-700/80 flex items-center justify-between text-[11px] text-slate-400">
          <span>Holdout MAE</span>
          <span className="font-semibold text-slate-200 tabular-nums">±{modelMae.toFixed(2)} days</span>
        </div>
      </div>
    </aside>
  );
};
