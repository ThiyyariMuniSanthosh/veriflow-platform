import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { ArrowRight, PlusCircle, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import {
  Card,
  EmptyState,
  ErrorBanner,
  LoadingState,
  PageHeader,
  SeverityBadge,
  StatusPill,
} from "../components/ui/Primitives";
import { EngineBreakdownChart, VerificationTrendChart } from "../components/charts/VerificationCharts";

export function DashboardPage() {
  const { projects, activeProject, isLoadingProjects, setActiveProjectId } = useWorkspace();

  const runsQuery = useQuery({
    queryKey: ["runs", activeProject?.id],
    queryFn: () => api.listRuns(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  const latestRun = runsQuery.data?.find((r) => r.state === "completed") ?? runsQuery.data?.[0];

  const resultsQuery = useQuery({
    queryKey: ["run-results", activeProject?.id, latestRun?.id],
    queryFn: () => api.getRunResults(activeProject!.id, latestRun!.id),
    enabled: Boolean(activeProject?.id && latestRun?.id),
  });

  const recsQuery = useQuery({
    queryKey: ["project-recs", activeProject?.id, latestRun?.id],
    queryFn: () => api.listProjectRecommendations(activeProject!.id, latestRun?.id),
    enabled: Boolean(activeProject?.id && latestRun?.id),
  });

  if (isLoadingProjects) return <LoadingState label="Loading your verification projects..." />;

  if (projects.length === 0) {
    return (
      <div>
        <PageHeader
          title="Verification Dashboard"
          subtitle="Create a project to start running evidence-backed software verification."
        />
        <EmptyState
          title="No projects in your workspace yet"
          description="Create your first project, define functional & non-functional requirements, and upload source code or load the Student Exam demo."
          action={
            <Link
              to="/projects/new"
              className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              <PlusCircle className="h-4 w-4" aria-hidden="true" /> Create First Project
            </Link>
          }
        />
      </div>
    );
  }

  const runs = runsQuery.data ?? [];
  const results = resultsQuery.data ?? [];
  const recs = recsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification Dashboard"
        subtitle={
          activeProject
            ? `Active project: ${activeProject.name} (${activeProject.detected_category.replace("_", " ")})`
            : "Select a project"
        }
        actions={
          <>
            <Link
              to="/verify"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              <ShieldCheck className="h-4 w-4" aria-hidden="true" /> Verification Center
            </Link>
            <Link
              to="/projects/new"
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-sm font-medium text-navy-900 hover:bg-slate-100"
            >
              <PlusCircle className="h-4 w-4" aria-hidden="true" /> New Project
            </Link>
          </>
        }
      />

      {runsQuery.error && <ErrorBanner message={(runsQuery.error as Error).message} />}

      {/* Honest real-data summary metrics (only actual executed run numbers) */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">Total Projects</div>
          <div className="mt-2 text-2xl font-bold text-navy-950">{projects.length}</div>
          <div className="mt-1 text-xs text-slate-600">
            Staged files: {activeProject?.source_files_count ?? 0}
          </div>
        </Card>
        <Card>
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">Latest Run Passed</div>
          <div className="mt-2 text-2xl font-bold text-emerald-700">
            {latestRun ? latestRun.passed_checks : "—"}
          </div>
          <div className="mt-1 text-xs text-slate-600">
            {latestRun ? `${latestRun.skipped_checks} skipped` : "No executed run yet"}
          </div>
        </Card>
        <Card>
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">Failed / Error Checks</div>
          <div className="mt-2 text-2xl font-bold text-rose-700">
            {latestRun ? latestRun.failed_checks + latestRun.error_checks : "—"}
          </div>
          <div className="mt-1 text-xs text-slate-600">
            {latestRun ? `${recs.length} prioritized recommendation(s)` : "Run verification to inspect"}
          </div>
        </Card>
        <Card>
          <div className="text-xs font-medium uppercase tracking-wider text-slate-500">Requirement Coverage</div>
          <div className="mt-2 text-2xl font-bold text-brand-700">
            {latestRun ? `${latestRun.requirement_coverage_pct}%` : "0%"}
          </div>
          <div className="mt-1 text-xs text-slate-600">Backed by executed evidence only</div>
        </Card>
      </div>

      {!latestRun ? (
        <EmptyState
          title="No verification runs executed for this project yet"
          description="Open Project Workspace to upload source files (or load the Student Exam demo), then run verification."
          action={
            <Link
              to="/workspace"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Open Project Workspace <ArrowRight className="h-4 w-4" aria-hidden="true" />
            </Link>
          }
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-base font-semibold text-navy-950">Engine Check Breakdown</h2>
              <StatusPill status={latestRun.state} />
            </div>
            <EngineBreakdownChart results={results} />
          </Card>

          <Card>
            <div className="mb-3 flex items-center justify-between">
              <h2 className="text-base font-semibold text-navy-950">Run-to-Run Verification Trend</h2>
              <Link to="/history" className="text-xs font-medium text-brand-600 hover:underline">
                View all ({runs.length})
              </Link>
            </div>
            <VerificationTrendChart runs={runs} />
          </Card>
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-navy-950">Prioritized Recommendations</h2>
            <Link to="/proof-engine" className="text-xs font-medium text-brand-600 hover:underline">
              Inspect Proof Engine
            </Link>
          </div>
          {recs.length === 0 ? (
            <p className="text-sm text-slate-600">
              {latestRun ? "Zero open failure recommendations in the latest run." : "Run verification to generate explainable recommendations."}
            </p>
          ) : (
            <ul className="divide-y divide-slate-200">
              {recs.slice(0, 5).map((r) => (
                <li key={r.id} className="py-3">
                  <div className="flex items-center justify-between gap-2">
                    <span className="text-sm font-medium text-navy-950">
                      #{r.priority_rank} {r.title}
                    </span>
                    <SeverityBadge severity={r.severity} />
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{r.what_is_wrong}</p>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-semibold text-navy-950">Your Projects</h2>
          <ul className="divide-y divide-slate-200">
            {projects.map((p) => (
              <li key={p.id} className="flex items-center justify-between py-2.5">
                <div>
                  <button
                    type="button"
                    onClick={() => setActiveProjectId(p.id)}
                    className={`text-sm font-medium hover:underline ${
                      p.id === activeProject?.id ? "text-brand-700" : "text-navy-900"
                    }`}
                  >
                    {p.name}
                  </button>
                  <div className="text-xs text-slate-500">
                    {p.source_files_count} file(s) · {p.tech_stack.join(", ") || "No stack tags"}
                  </div>
                </div>
                <Link
                  to="/workspace"
                  onClick={() => setActiveProjectId(p.id)}
                  className="text-xs font-medium text-slate-600 hover:text-brand-700"
                >
                  Manage
                </Link>
              </li>
            ))}
          </ul>
        </Card>
      </div>
    </div>
  );
}
