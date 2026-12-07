import React from 'react';
import { AlertCircle, Inbox } from 'lucide-react';

export const EmptyState: React.FC<{
  title: string;
  description: string;
  actionLabel?: string;
  onAction?: () => void;
  isError?: boolean;
}> = ({ title, description, actionLabel, onAction, isError = false }) => {
  return (
    <div className="bg-white rounded-xl border border-slate-200 p-10 text-center flex flex-col items-center justify-center">
      <div
        className={`w-11 h-11 rounded-full flex items-center justify-center mb-3 ${
          isError ? 'bg-rose-50 text-rose-600' : 'bg-slate-100 text-slate-500'
        }`}
      >
        {isError ? <AlertCircle className="w-5 h-5" /> : <Inbox className="w-5 h-5" />}
      </div>
      <h3 className="text-sm font-semibold text-slate-900">{title}</h3>
      <p className="mt-1 text-sm text-slate-500 max-w-md">{description}</p>
      {actionLabel && onAction && (
        <button
          onClick={onAction}
          className="mt-4 px-4 py-2 rounded-lg bg-teal-600 hover:bg-teal-700 text-white text-sm font-medium transition-colors"
        >
          {actionLabel}
        </button>
      )}
    </div>
  );
};
