import React from "react";
import { AlertCircle, CheckCircle2, Clock, Loader2, MinusCircle, XCircle } from "lucide-react";
import type { SeverityLevel, VerificationStatus } from "../../types";

export function PageHeader({
  title,
  subtitle,
  actions,
}: {
  title: string;
  subtitle?: string;
  actions?: React.ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 border-b border-slate-200 pb-4 sm:flex-row sm:items-center sm:justify-between">
      <div>
        <h1 className="text-2xl font-semibold tracking-tight text-navy-950">{title}</h1>
        {subtitle && <p className="mt-1 text-sm text-slate-600">{subtitle}</p>}
      </div>
      {actions && <div className="flex flex-wrap items-center gap-2">{actions}</div>}
    </div>
  );
}

export function Card({
  children,
  className = "",
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return <div className={`veriflow-card p-5 ${className}`}>{children}</div>;
}

export function StatusPill({ status }: { status: VerificationStatus | string }) {
  const normalized = status.toUpperCase();
  if (normalized === "PASS" || normalized === "VERIFIED" || normalized === "COMPLETED") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-emerald-50 px-2.5 py-0.5 text-xs font-medium text-emerald-700 ring-1 ring-inset ring-emerald-200">
        <CheckCircle2 className="h-3.5 w-3.5" aria-hidden="true" />
        {normalized}
      </span>
    );
  }
  if (normalized === "FAIL" || normalized === "FAILING" || normalized === "FAILED") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-rose-50 px-2.5 py-0.5 text-xs font-medium text-rose-700 ring-1 ring-inset ring-rose-200">
        <XCircle className="h-3.5 w-3.5" aria-hidden="true" />
        {normalized}
      </span>
    );
  }
  if (normalized === "ERROR") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-amber-50 px-2.5 py-0.5 text-xs font-medium text-amber-800 ring-1 ring-inset ring-amber-200">
        <AlertCircle className="h-3.5 w-3.5" aria-hidden="true" />
        ERROR
      </span>
    );
  }
  if (normalized === "RUNNING" || normalized === "QUEUED") {
    return (
      <span className="inline-flex items-center gap-1 rounded-full bg-brand-50 px-2.5 py-0.5 text-xs font-medium text-brand-700 ring-1 ring-inset ring-brand-100">
        <Clock className="h-3.5 w-3.5" aria-hidden="true" />
        {normalized}
      </span>
    );
  }
  return (
    <span className="inline-flex items-center gap-1 rounded-full bg-slate-100 px-2.5 py-0.5 text-xs font-medium text-slate-700 ring-1 ring-inset ring-slate-200">
      <MinusCircle className="h-3.5 w-3.5" aria-hidden="true" />
      {normalized}
    </span>
  );
}

export function SeverityBadge({ severity }: { severity: SeverityLevel | string }) {
  const s = severity.toLowerCase();
  const styles: Record<string, string> = {
    critical: "bg-rose-100 text-rose-800 ring-rose-300",
    high: "bg-orange-50 text-orange-800 ring-orange-200",
    medium: "bg-amber-50 text-amber-800 ring-amber-200",
    low: "bg-sky-50 text-sky-800 ring-sky-200",
    info: "bg-slate-100 text-slate-700 ring-slate-200",
  };
  return (
    <span
      className={`inline-flex items-center rounded-md px-2 py-0.5 text-xs font-semibold uppercase tracking-wide ring-1 ring-inset ${
        styles[s] || styles.info
      }`}
    >
      {s}
    </span>
  );
}

export function LoadingState({ label = "Loading verified data..." }: { label?: string }) {
  return (
    <div className="flex items-center justify-center gap-2 rounded-xl border border-slate-200 bg-white p-10 text-sm text-slate-600">
      <Loader2 className="h-4 w-4 animate-spin text-brand-600" aria-hidden="true" />
      <span>{label}</span>
    </div>
  );
}

export function ErrorBanner({ message }: { message: string }) {
  return (
    <div
      role="alert"
      className="flex items-start gap-2.5 rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800"
    >
      <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" aria-hidden="true" />
      <span>{message}</span>
    </div>
  );
}

export function EmptyState({
  title,
  description,
  action,
}: {
  title: string;
  description: string;
  action?: React.ReactNode;
}) {
  return (
    <div className="rounded-xl border border-dashed border-slate-300 bg-white p-10 text-center">
      <h3 className="text-base font-semibold text-navy-900">{title}</h3>
      <p className="mx-auto mt-1.5 max-w-md text-sm text-slate-600">{description}</p>
      {action && <div className="mt-4 flex justify-center">{action}</div>}
    </div>
  );
}
