import { AlertTriangle, Info, Loader2 } from 'lucide-react';

export function LoadingSpinner({ label = 'Loading...' }) {
  return (
    <div className="flex flex-col items-center justify-center py-12 text-slate-500 gap-3">
      <Loader2 className="h-7 w-7 animate-spin text-[#6366F1]" />
      <p className="text-sm font-medium">{label}</p>
    </div>
  );
}

export function ErrorAlert({ message, onRetry }) {
  if (!message) return null;
  return (
    <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-900 flex items-start justify-between gap-3">
      <div className="flex items-start gap-2.5">
        <AlertTriangle className="h-4 w-4 mt-0.5 shrink-0 text-rose-600" />
        <span>{message}</span>
      </div>
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className="text-xs font-semibold text-rose-700 underline hover:text-rose-900 shrink-0"
        >
          Retry
        </button>
      )}
    </div>
  );
}

export function EmptyState({ icon: Icon, title, description, action }) {
  return (
    <div className="saas-card p-10 text-center flex flex-col items-center justify-center gap-3">
      {Icon && (
        <div className="h-11 w-11 rounded-xl bg-slate-100 text-[#172554] flex items-center justify-center">
          <Icon className="h-5 w-5" />
        </div>
      )}
      <h3 className="text-base font-semibold text-slate-900">{title}</h3>
      <p className="text-sm text-slate-500 max-w-md">{description}</p>
      {action && <div className="mt-2">{action}</div>}
    </div>
  );
}

export function StatCard({ label, value, hint, icon: Icon, accent = 'indigo' }) {
  const accentStyles =
    accent === 'teal'
      ? 'bg-teal-50 text-[#14B8A6]'
      : accent === 'navy'
        ? 'bg-slate-100 text-[#172554]'
        : 'bg-indigo-50 text-[#6366F1]';

  return (
    <div className="saas-card p-5 flex items-start justify-between gap-4">
      <div>
        <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
          {label}
        </p>
        <p className="mt-2 text-2xl font-bold text-[#172554] tabular-nums">{value}</p>
        {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
      </div>
      {Icon && (
        <div className={`h-10 w-10 rounded-lg flex items-center justify-center shrink-0 ${accentStyles}`}>
          <Icon className="h-5 w-5" />
        </div>
      )}
    </div>
  );
}

export function ScoreBadge({ score }) {
  const numeric = Number(score || 0);
  const color =
    numeric >= 75
      ? 'bg-teal-50 text-teal-800 border-teal-200'
      : numeric >= 50
        ? 'bg-indigo-50 text-indigo-800 border-indigo-200'
        : 'bg-amber-50 text-amber-800 border-amber-200';

  return (
    <span className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold tabular-nums ${color}`}>
      {numeric.toFixed(1)}% match
    </span>
  );
}

export function DisclaimerBanner({ text }) {
  return (
    <div className="rounded-xl border border-indigo-200/80 bg-indigo-50/70 px-4 py-3 text-xs text-indigo-950 flex items-center gap-2.5">
      <Info className="h-4 w-4 text-[#6366F1] shrink-0" />
      <span>{text}</span>
    </div>
  );
}
