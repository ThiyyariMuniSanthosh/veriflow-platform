import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { GitCompare, ShieldCheck } from "lucide-react";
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
import type { EvidenceRecord } from "../types";

export function ProofEnginePage() {
  const { activeProject } = useWorkspace();
  const [selectedRunId, setSelectedRunId] = useState<string>("");
  const [baselineRunId, setBaselineRunId] = useState<string>("");
  const [catFilter, setCatFilter] = useState<string>("");
  const [statusFilter, setStatusFilter] = useState<string>("");
  const [selectedEvidence, setSelectedEvidence] = useState<EvidenceRecord | null>(null);

  const runsQuery = useQuery({
    queryKey: ["runs", activeProject?.id],
    queryFn: () => api.listRuns(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  const completedRuns = (runsQuery.data ?? []).filter((r) => r.state === "completed");

  useEffect(() => {
    if (completedRuns.length > 0 && !completedRuns.some((r) => r.id === selectedRunId)) {
      setSelectedRunId(completedRuns[0].id);
    }
    if (completedRuns.length > 1 && !completedRuns.some((r) => r.id === baselineRunId)) {
      setBaselineRunId(completedRuns[1].id);
    }
  }, [completedRuns, selectedRunId, baselineRunId]);

  const evidenceQuery = useQuery({
    queryKey: ["run-evidence", activeProject?.id, selectedRunId, catFilter, statusFilter],
    queryFn: () =>
      api.getRunEvidence(activeProject!.id, selectedRunId, catFilter || undefined, statusFilter || undefined),
    enabled: Boolean(activeProject?.id && selectedRunId),
  });

  const compareQuery = useQuery({
    queryKey: ["compare-runs", activeProject?.id, baselineRunId, selectedRunId],
    queryFn: () => api.compareRuns(activeProject!.id, baselineRunId, selectedRunId),
    enabled: Boolean(
      activeProject?.id && baselineRunId && selectedRunId && baselineRunId !== selectedRunId
    ),
  });

  const recsQuery = useQuery({
    queryKey: ["project-recs", activeProject?.id, selectedRunId],
    queryFn: () => api.listProjectRecommendations(activeProject!.id, selectedRunId),
    enabled: Boolean(activeProject?.id && selectedRunId),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select or create a project to inspect the Proof Engine."
      />
    );
  }

  if (runsQuery.isLoading) return <LoadingState label="Loading Proof Engine timeline..." />;

  if (completedRuns.length === 0) {
    return (
      <div>
        <PageHeader
          title="Proof Engine"
          subtitle="Traceable evidence records, run comparison, and requirement proof."
        />
        <EmptyState
          title="No verification proof recorded yet"
          description="Run verification to generate traceable Verification IDs, expected vs. actual records, and run comparisons."
          action={
            <Link
              to="/verify"
              className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              Launch Verification Run
            </Link>
          }
        />
      </div>
    );
  }

  const evidence = evidenceQuery.data ?? [];
  const recs = recsQuery.data ?? [];
  const comp = compareQuery.data;

  const handleRecStatusChange = async (recId: string, newStatus: "open" | "in_progress" | "resolved") => {
    await api.updateRecommendationStatus(recId, newStatus);
    await recsQuery.refetch();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Proof Engine"
        subtitle={`Signature evidence ledger for ${activeProject.name} — every result links to an executed check.`}
        actions={
          <Link
            to="/reports"
            className="inline-flex items-center gap-1.5 rounded-lg bg-navy-900 px-3.5 py-2 text-sm font-semibold text-white hover:bg-navy-800"
          >
            <ShieldCheck className="h-4 w-4" aria-hidden="true" /> Export Report
          </Link>
        }
      />

      {evidenceQuery.error && <ErrorBanner message={(evidenceQuery.error as Error).message} />}

      {/* Run selector & Comparison selector */}
      <Card>
        <div className="grid gap-4 sm:grid-cols-4">
          <div>
            <label htmlFor="proof-run" className="block text-xs font-medium text-slate-600">
              Inspected Run
            </label>
            <select
              id="proof-run"
              value={selectedRunId}
              onChange={(e) => setSelectedRunId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            >
              {completedRuns.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.run_label}
                </option>
              ))}
            </select>
          </div>
          <div>
            <label htmlFor="proof-base" className="block text-xs font-medium text-slate-600">
              Compare Baseline Run
            </label>
            <select
              id="proof-base"
              value={baselineRunId}
              onChange={(e) => setBaselineRunId(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            >
              <option value="">None</option>
              {completedRuns
                .filter((r) => r.id !== selectedRunId)
                .map((r) => (
                  <option key={r.id} value={r.id}>
                    {r.run_label}
                  </option>
                ))}
            </select>
          </div>
          <div>
            <label htmlFor="proof-cat" className="block text-xs font-medium text-slate-600">
              Filter by Engine
            </label>
            <select
              id="proof-cat"
              value={catFilter}
              onChange={(e) => setCatFilter(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            >
              <option value="">All engines</option>
              <option value="code_quality">Code Quality</option>
              <option value="security">Security</option>
              <option value="efficiency">Efficiency</option>
              <option value="testing">Testing</option>
              <option value="accessibility">Accessibility</option>
              <option value="alignment">Alignment</option>
            </select>
          </div>
          <div>
            <label htmlFor="proof-status" className="block text-xs font-medium text-slate-600">
              Filter by Status
            </label>
            <select
              id="proof-status"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
            >
              <option value="">All statuses</option>
              <option value="PASS">PASS</option>
              <option value="FAIL">FAIL</option>
              <option value="SKIPPED">SKIPPED</option>
              <option value="ERROR">ERROR</option>
            </select>
          </div>
        </div>
      </Card>

      {/* Run Comparison Card */}
      {comp && (
        <Card>
          <div className="flex items-center gap-2 text-base font-semibold text-navy-950">
            <GitCompare className="h-4 w-4 text-brand-600" aria-hidden="true" />
            Before-and-After Comparison ({comp.baseline_run.run_label} → {comp.current_run.run_label})
          </div>
          <div className="mt-3 grid gap-3 sm:grid-cols-5">
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-200 text-xs">
              <div className="text-slate-500">Passed Delta</div>
              <div className="mt-1 text-lg font-bold text-emerald-700">
                {comp.deltas.passed_delta >= 0 ? `+${comp.deltas.passed_delta}` : comp.deltas.passed_delta}
              </div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-200 text-xs">
              <div className="text-slate-500">Failed Delta</div>
              <div className="mt-1 text-lg font-bold text-navy-950">
                {comp.deltas.failed_delta >= 0 ? `+${comp.deltas.failed_delta}` : comp.deltas.failed_delta}
              </div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-200 text-xs">
              <div className="text-slate-500">Fixed Checks</div>
              <div className="mt-1 text-lg font-bold text-emerald-700">{comp.deltas.fixed_checks}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-200 text-xs">
              <div className="text-slate-500">Regressions</div>
              <div className="mt-1 text-lg font-bold text-rose-700">{comp.deltas.regressed_checks}</div>
            </div>
            <div className="rounded-lg bg-slate-50 p-3 border border-slate-200 text-xs">
              <div className="text-slate-500">Coverage Delta</div>
              <div className="mt-1 text-lg font-bold text-brand-700">
                {comp.deltas.coverage_delta_pct >= 0
                  ? `+${comp.deltas.coverage_delta_pct}%`
                  : `${comp.deltas.coverage_delta_pct}%`}
              </div>
            </div>
          </div>
          <div className="mt-4 max-h-56 overflow-y-auto border-t border-slate-200 pt-3">
            <table className="w-full text-left text-xs">
              <thead className="text-slate-500 uppercase">
                <tr>
                  <th className="py-1.5 pr-3">Engine</th>
                  <th className="py-1.5 pr-3">Check</th>
                  <th className="py-1.5 pr-3">Baseline</th>
                  <th className="py-1.5 pr-3">Current</th>
                  <th className="py-1.5">Outcome</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {comp.check_diffs.map((d, i) => (
                  <tr key={i}>
                    <td className="py-1.5 pr-3 font-mono">{d.category}</td>
                    <td className="py-1.5 pr-3 font-medium text-navy-900">{d.check_name}</td>
                    <td className="py-1.5 pr-3">{d.baseline_status}</td>
                    <td className="py-1.5 pr-3">{d.current_status}</td>
                    <td className="py-1.5 font-semibold uppercase text-brand-700">{d.outcome}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </Card>
      )}

      {/* Evidence Ledger + Inspector */}
      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2">
          <h2 className="mb-3 text-base font-semibold text-navy-950">
            Evidence Records ({evidence.length})
          </h2>
          {evidenceQuery.isLoading ? (
            <LoadingState label="Loading evidence records..." />
          ) : (
            <div className="divide-y divide-slate-200 max-h-[540px] overflow-y-auto">
              {evidence.map((ev) => (
                <button
                  key={ev.id}
                  type="button"
                  onClick={() => setSelectedEvidence(ev)}
                  className={`w-full text-left py-3 px-2 rounded-lg transition-colors hover:bg-slate-50 ${
                    selectedEvidence?.id === ev.id ? "bg-brand-50/60" : ""
                  }`}
                >
                  <div className="flex flex-wrap items-center justify-between gap-2">
                    <div className="flex items-center gap-2">
                      <StatusPill status={ev.status} />
                      <span className="text-sm font-semibold text-navy-950">{ev.check_name}</span>
                    </div>
                    <span className="font-mono text-xs text-slate-500">{ev.verification_id}</span>
                  </div>
                  <p className="mt-1 text-xs text-slate-600">{ev.actual_result}</p>
                </button>
              ))}
            </div>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-semibold text-navy-950">Evidence Inspector</h2>
          {!selectedEvidence ? (
            <p className="text-sm text-slate-600">
              Click any evidence record on the left to inspect its verification ID, expected vs. actual result, reproduction steps, and remediation.
            </p>
          ) : (
            <div className="space-y-3 text-xs">
              <div className="flex items-center justify-between">
                <StatusPill status={selectedEvidence.status} />
                <SeverityBadge severity={selectedEvidence.severity} />
              </div>
              <div>
                <div className="text-slate-500">Verification ID</div>
                <div className="font-mono font-semibold text-navy-950">{selectedEvidence.verification_id}</div>
              </div>
              <div>
                <div className="text-slate-500">Timestamp &amp; Duration</div>
                <div className="text-navy-900">
                  {new Date(selectedEvidence.timestamp).toLocaleString()} ({selectedEvidence.duration_ms.toFixed(2)} ms)
                </div>
              </div>
              <div>
                <div className="text-slate-500">Expected Result</div>
                <div className="text-navy-900">{selectedEvidence.expected_result}</div>
              </div>
              <div>
                <div className="text-slate-500">Actual Result</div>
                <div className="text-navy-900">{selectedEvidence.actual_result}</div>
              </div>
              <div>
                <div className="text-slate-500">Evidence Reference</div>
                <div className="font-mono text-navy-900">{selectedEvidence.evidence_reference}</div>
              </div>
              <div>
                <div className="text-slate-500">Reproduction Guidance</div>
                <div className="text-navy-900">{selectedEvidence.reproduction_guidance}</div>
              </div>
              <div>
                <div className="text-slate-500">Recommended Remediation</div>
                <div className="rounded bg-slate-50 p-2 border border-slate-200 text-navy-900">
                  {selectedEvidence.recommended_remediation}
                </div>
              </div>
            </div>
          )}
        </Card>
      </div>

      {/* Recommendations Table */}
      <Card>
        <h2 className="mb-3 text-base font-semibold text-navy-950">
          Explainable Recommendation Queue ({recs.length})
        </h2>
        {recs.length === 0 ? (
          <p className="text-sm text-slate-600">No open failure recommendations for this run.</p>
        ) : (
          <div className="space-y-3">
            {recs.map((rec) => (
              <div key={rec.id} className="rounded-lg border border-slate-200 p-4 text-xs">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <div className="flex items-center gap-2">
                    <span className="font-semibold text-sm text-navy-950">
                      #{rec.priority_rank} {rec.title}
                    </span>
                    <SeverityBadge severity={rec.severity} />
                  </div>
                  <select
                    aria-label={`Status for ${rec.title}`}
                    value={rec.status}
                    onChange={(e) =>
                      handleRecStatusChange(
                        rec.id,
                        e.target.value as "open" | "in_progress" | "resolved"
                      )
                    }
                    className="rounded border border-slate-300 px-2 py-1 text-xs"
                  >
                    <option value="open">Open</option>
                    <option value="in_progress">In Progress</option>
                    <option value="resolved">Resolved</option>
                  </select>
                </div>
                <p className="mt-1.5 text-slate-600">{rec.priority_rationale}</p>
                <div className="mt-2 grid gap-2 sm:grid-cols-2 text-slate-700">
                  <div>
                    <strong>Related Requirement:</strong> {rec.related_requirement}
                  </div>
                  <div>
                    <strong>Suggested Correction:</strong> {rec.suggested_correction}
                  </div>
                </div>
              </div>
            ))}
          </div>
        )}
      </Card>
    </div>
  );
}
