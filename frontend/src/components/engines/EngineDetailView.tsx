import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../../services/api";
import { useWorkspace } from "../../context/WorkspaceContext";
import {
  Card,
  EmptyState,
  ErrorBanner,
  LoadingState,
  PageHeader,
  SeverityBadge,
  StatusPill,
} from "../ui/Primitives";
import type { EngineCategory } from "../../types";

export function EngineDetailView({
  category,
  title,
  subtitle,
  safetyNote,
}: {
  category: EngineCategory;
  title: string;
  subtitle: string;
  safetyNote?: string;
}) {
  const { activeProject } = useWorkspace();

  const runsQuery = useQuery({
    queryKey: ["runs", activeProject?.id],
    queryFn: () => api.listRuns(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  const latestRun = runsQuery.data?.find((r) => r.state === "completed");

  const resultsQuery = useQuery({
    queryKey: ["run-results", activeProject?.id, latestRun?.id],
    queryFn: () => api.getRunResults(activeProject!.id, latestRun!.id),
    enabled: Boolean(activeProject?.id && latestRun?.id),
  });

  const evidenceQuery = useQuery({
    queryKey: ["run-evidence", activeProject?.id, latestRun?.id, category],
    queryFn: () => api.getRunEvidence(activeProject!.id, latestRun!.id, category),
    enabled: Boolean(activeProject?.id && latestRun?.id),
  });

  const recsQuery = useQuery({
    queryKey: ["project-recs", activeProject?.id, latestRun?.id],
    queryFn: () => api.listProjectRecommendations(activeProject!.id, latestRun!.id),
    enabled: Boolean(activeProject?.id && latestRun?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select or create a project to view verification engine outputs."
      />
    );
  }

  if (runsQuery.isLoading || resultsQuery.isLoading || evidenceQuery.isLoading) {
    return <LoadingState label={`Loading ${title} evidence...`} />;
  }

  if (!latestRun) {
    return (
      <div>
        <PageHeader title={title} subtitle={subtitle} />
        <EmptyState
          title="No completed verification run yet"
          description="Launch a verification run from Verification Center to inspect real engine findings."
          action={
            <Link
              to="/verify"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Go to Verification Center
            </Link>
          }
        />
      </div>
    );
  }

  const engineResult = resultsQuery.data?.find((r) => r.category === category);
  const evidence = evidenceQuery.data ?? [];
  const engineRecs = (recsQuery.data ?? []).filter((r) => r.category === category);

  return (
    <div className="space-y-6">
      <PageHeader
        title={title}
        subtitle={`${subtitle} · Run: ${latestRun.run_label}`}
        actions={
          <Link
            to="/verify"
            className="rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
          >
            Rerun Verification
          </Link>
        }
      />

      {evidenceQuery.error && <ErrorBanner message={(evidenceQuery.error as Error).message} />}

      {safetyNote && (
        <div className="rounded-lg border border-brand-100 bg-brand-50 px-4 py-3 text-xs text-navy-900">
          {safetyNote}
        </div>
      )}

      {engineResult ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Card>
            <div className="text-xs font-medium uppercase text-slate-500">Engine Status</div>
            <div className="mt-2">
              <StatusPill status={engineResult.status} />
            </div>
            <div className="mt-1.5 text-xs text-slate-600">{engineResult.duration_ms.toFixed(1)} ms</div>
          </Card>
          <Card>
            <div className="text-xs font-medium uppercase text-slate-500">Passed</div>
            <div className="mt-2 text-2xl font-bold text-emerald-700">{engineResult.passed_count}</div>
          </Card>
          <Card>
            <div className="text-xs font-medium uppercase text-slate-500">Failed / Error</div>
            <div className="mt-2 text-2xl font-bold text-rose-700">
              {engineResult.failed_count + engineResult.error_count}
            </div>
          </Card>
          <Card>
            <div className="text-xs font-medium uppercase text-slate-500">Skipped</div>
            <div className="mt-2 text-2xl font-bold text-slate-600">{engineResult.skipped_count}</div>
          </Card>
        </div>
      ) : (
        <EmptyState
          title="Engine not included in this run"
          description="Select this engine in Verification Center and run verification."
        />
      )}

      {engineResult && (
        <Card>
          <h2 className="text-base font-semibold text-navy-950">Engine Summary &amp; Measured Metrics</h2>
          <p className="mt-1 text-sm text-slate-700">{engineResult.summary}</p>
          {Object.keys(engineResult.metrics || {}).length > 0 && (
            <div className="mt-3 grid gap-2 sm:grid-cols-3">
              {Object.entries(engineResult.metrics)
                .filter(([, val]) => typeof val !== "object" || Array.isArray(val))
                .map(([key, val]) => (
                  <div key={key} className="rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs">
                    <div className="font-medium text-slate-500">{key}</div>
                    <div className="mt-0.5 font-mono font-semibold text-navy-950">
                      {Array.isArray(val) ? (val.length ? val.join(", ") : "none") : val === null ? "not reported" : String(val)}
                    </div>
                  </div>
                ))}
            </div>
          )}
        </Card>
      )}

      <Card>
        <h2 className="mb-3 text-base font-semibold text-navy-950">
          Executed Check Evidence ({evidence.length})
        </h2>
        <div className="space-y-3">
          {evidence.map((ev) => (
            <div key={ev.id} className="rounded-lg border border-slate-200 p-4">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="flex items-center gap-2">
                  <StatusPill status={ev.status} />
                  <SeverityBadge severity={ev.severity} />
                  <span className="text-sm font-semibold text-navy-950">{ev.check_name}</span>
                </div>
                <span className="font-mono text-xs text-slate-500">
                  {ev.verification_id} · {ev.duration_ms.toFixed(1)} ms
                </span>
              </div>
              <div className="mt-2 grid gap-2 text-xs text-slate-700 sm:grid-cols-2">
                <div>
                  <span className="font-semibold text-navy-900">Expected:</span> {ev.expected_result}
                </div>
                <div>
                  <span className="font-semibold text-navy-900">Actual:</span> {ev.actual_result}
                </div>
              </div>
              <div className="mt-2 flex flex-wrap gap-4 text-xs text-slate-600">
                <span>
                  <strong>Evidence Ref:</strong> <code className="font-mono">{ev.evidence_reference}</code>
                </span>
                {ev.previous_status && (
                  <span>
                    <strong>Previous Run:</strong> {ev.previous_status} → {ev.status}
                  </span>
                )}
              </div>
              {ev.status !== "PASS" && (
                <div className="mt-2 rounded bg-slate-50 p-2.5 text-xs text-slate-700 border border-slate-200">
                  <div>
                    <strong>Remediation:</strong> {ev.recommended_remediation}
                  </div>
                  <div className="mt-1">
                    <strong>How to reproduce:</strong> {ev.reproduction_guidance}
                  </div>
                </div>
              )}
            </div>
          ))}
        </div>
      </Card>

      {engineRecs.length > 0 && (
        <Card>
          <h2 className="mb-3 text-base font-semibold text-navy-950">
            Explainable Recommendations ({engineRecs.length})
          </h2>
          <div className="space-y-3">
            {engineRecs.map((rec) => (
              <div key={rec.id} className="rounded-lg border border-slate-200 p-4 text-sm">
                <div className="flex items-center justify-between">
                  <span className="font-semibold text-navy-950">
                    Priority #{rec.priority_rank}: {rec.title}
                  </span>
                  <SeverityBadge severity={rec.severity} />
                </div>
                <p className="mt-1 text-xs text-slate-600">{rec.priority_rationale}</p>
                <p className="mt-2 text-xs text-slate-700">
                  <strong>Why it matters:</strong> {rec.why_it_matters}
                </p>
                <p className="mt-1 text-xs text-slate-700">
                  <strong>How to verify fix:</strong> {rec.how_to_verify}
                </p>
              </div>
            ))}
          </div>
        </Card>
      )}
    </div>
  );
}
