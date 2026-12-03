import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import { Card, EmptyState, LoadingState, PageHeader, StatusPill } from "../components/ui/Primitives";
import { VerificationTrendChart } from "../components/charts/VerificationCharts";

export function HistoryPage() {
  const { activeProject } = useWorkspace();

  const runsQuery = useQuery({
    queryKey: ["runs", activeProject?.id],
    queryFn: () => api.listRuns(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select a project to view its verification timeline."
      />
    );
  }

  if (runsQuery.isLoading) return <LoadingState label="Loading verification history..." />;
  const runs = runsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification History"
        subtitle={`Complete execution timeline for ${activeProject.name}.`}
        actions={
          <Link
            to="/proof-engine"
            className="rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
          >
            Compare in Proof Engine
          </Link>
        }
      />

      {runs.length === 0 ? (
        <EmptyState
          title="No historical runs yet"
          description="Execute your first verification run to start building a traceable timeline."
          action={
            <Link
              to="/verify"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Go to Verification Center
            </Link>
          }
        />
      ) : (
        <>
          <Card>
            <h2 className="mb-3 text-base font-semibold text-navy-950">Run Outcomes Over Time</h2>
            <VerificationTrendChart runs={runs} />
          </Card>

          <Card>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-sm">
                <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <tr>
                    <th className="py-2 pr-4">Run Label</th>
                    <th className="py-2 pr-4">Started</th>
                    <th className="py-2 pr-4">State</th>
                    <th className="py-2 pr-4">Source</th>
                    <th className="py-2 pr-4">Pass / Fail / Skip</th>
                    <th className="py-2 pr-4">Coverage</th>
                    <th className="py-2">Duration</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-200">
                  {runs.map((r) => (
                    <tr key={r.id}>
                      <td className="py-2.5 pr-4 font-medium text-navy-950">{r.run_label}</td>
                      <td className="py-2.5 pr-4 text-xs text-slate-600">
                        {new Date(r.started_at).toLocaleString()}
                      </td>
                      <td className="py-2.5 pr-4">
                        <StatusPill status={r.state} />
                      </td>
                      <td className="py-2.5 pr-4 font-mono text-xs text-slate-600">{r.source_label}</td>
                      <td className="py-2.5 pr-4 text-xs">
                        <span className="text-emerald-700 font-semibold">{r.passed_checks}</span> /{" "}
                        <span className="text-rose-700 font-semibold">{r.failed_checks + r.error_checks}</span> /{" "}
                        <span className="text-slate-500">{r.skipped_checks}</span>
                      </td>
                      <td className="py-2.5 pr-4 font-medium">{r.requirement_coverage_pct}%</td>
                      <td className="py-2.5 text-xs text-slate-600">{r.total_duration_ms.toFixed(1)} ms</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </>
      )}
    </div>
  );
}
