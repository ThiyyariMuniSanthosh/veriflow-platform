import { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { Bot, Play, ShieldCheck } from "lucide-react";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import {
  Card,
  EmptyState,
  ErrorBanner,
  LoadingState,
  PageHeader,
  StatusPill,
} from "../components/ui/Primitives";
import type { EngineCategory } from "../types";

const ENGINE_META: Array<{ id: EngineCategory; label: string; route: string }> = [
  { id: "code_quality", label: "Code Quality", route: "/engines/code-quality" },
  { id: "security", label: "Security", route: "/engines/security" },
  { id: "efficiency", label: "Efficiency", route: "/engines/efficiency" },
  { id: "testing", label: "Testing", route: "/engines/testing" },
  { id: "accessibility", label: "Accessibility", route: "/engines/accessibility" },
  { id: "alignment", label: "Problem Statement Alignment", route: "/engines/alignment" },
];

export function VerificationCenterPage() {
  const { activeProject, refetchProjects } = useWorkspace();
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  const [selected, setSelected] = useState<EngineCategory[]>([
    "code_quality",
    "security",
    "efficiency",
    "testing",
    "accessibility",
    "alignment",
  ]);
  const [runLabel, setRunLabel] = useState("");
  const [running, setRunning] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const contextQuery = useQuery({
    queryKey: ["assistant-context", activeProject?.id],
    queryFn: () => api.getAssistantContext(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  const runsQuery = useQuery({
    queryKey: ["runs", activeProject?.id],
    queryFn: () => api.listRuns(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select or create a project before launching a verification run."
      />
    );
  }

  const toggleEngine = (id: EngineCategory) => {
    setSelected((prev) => (prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id]));
  };

  const handleStartRun = async () => {
    if (selected.length === 0) {
      setError("Select at least one verification engine.");
      return;
    }
    setError(null);
    setRunning(true);
    try {
      const run = await api.startVerification(
        activeProject.id,
        {
          engines: selected,
          run_label: runLabel.trim() || undefined,
          authorized_target_confirmed: activeProject.authorized_target_confirmed,
        },
        true
      );
      setRunLabel("");
      await Promise.all([
        refetchProjects(),
        runsQuery.refetch(),
        queryClient.invalidateQueries({ queryKey: ["run-results", activeProject.id] }),
        queryClient.invalidateQueries({ queryKey: ["run-evidence", activeProject.id] }),
        queryClient.invalidateQueries({ queryKey: ["project-recs", activeProject.id] }),
        queryClient.invalidateQueries({ queryKey: ["assistant-context", activeProject.id] }),
      ]);
      if (run.state === "completed") {
        navigate("/proof-engine");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Verification run failed.");
    } finally {
      setRunning(false);
    }
  };

  const ctx = contextQuery.data;
  const runs = runsQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Verification Center"
        subtitle={`Configure verification goals and execute real engines for ${activeProject.name}.`}
        actions={
          <button
            type="button"
            disabled={running}
            onClick={handleStartRun}
            className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
          >
            <Play className="h-4 w-4" aria-hidden="true" />
            {running ? "Running Verification Engines..." : "Run Selected Verification"}
          </button>
        }
      />

      {error && <ErrorBanner message={error} />}

      {activeProject.source_files_count === 0 && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900">
          No source files are staged yet.{" "}
          <Link to="/workspace" className="font-semibold underline">
            Go to Project Workspace
          </Link>{" "}
          to upload code or load a sample project—otherwise checks will honestly report SKIPPED.
        </div>
      )}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="lg:col-span-2 space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-navy-950">Select Verification Engines</h2>
            <span className="text-xs text-slate-500">{selected.length}/6 selected</span>
          </div>

          <div>
            <label htmlFor="run-label" className="block text-xs font-medium text-navy-900">
              Optional Run Label (e.g., &ldquo;Baseline Flawed&rdquo; or &ldquo;Post-Fix Verification&rdquo;)
            </label>
            <input
              id="run-label"
              type="text"
              value={runLabel}
              onChange={(e) => setRunLabel(e.target.value)}
              placeholder="Auto-numbered if left blank"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            {ENGINE_META.map((eng) => {
              const planItem = ctx?.recommended_plan.find((p) => p.engine === eng.id);
              const checked = selected.includes(eng.id);
              return (
                <div
                  key={eng.id}
                  className={`rounded-lg border p-3.5 transition-colors ${
                    checked ? "border-brand-500 bg-brand-50/40" : "border-slate-200 bg-white"
                  }`}
                >
                  <label className="flex items-start gap-2.5 cursor-pointer">
                    <input
                      type="checkbox"
                      checked={checked}
                      onChange={() => toggleEngine(eng.id)}
                      className="mt-1"
                    />
                    <div className="flex-1">
                      <div className="flex items-center justify-between">
                        <span className="text-sm font-semibold text-navy-950">{eng.label}</span>
                        <Link to={eng.route} className="text-xs font-medium text-brand-600 hover:underline">
                          Details
                        </Link>
                      </div>
                      <p className="mt-1 text-xs text-slate-600">
                        {planItem?.why_relevant || "Runs real static or isolated verification checks."}
                      </p>
                    </div>
                  </label>
                </div>
              );
            })}
          </div>
        </Card>

        <Card className="space-y-3">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy-950">
            <Bot className="h-4 w-4 text-brand-600" aria-hidden="true" />
            Assistant Context Analysis
          </div>
          {contextQuery.isLoading ? (
            <LoadingState label="Analyzing project risks..." />
          ) : ctx ? (
            <>
              <div className="rounded-lg bg-slate-50 p-3 text-xs border border-slate-200">
                <div className="font-semibold text-navy-900">{ctx.domain_label}</div>
                <div className="mt-0.5 text-slate-600">Target users: {ctx.intended_users}</div>
              </div>
              <div>
                <div className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                  Identified Risks
                </div>
                <ul className="mt-1.5 list-disc pl-4 space-y-1 text-xs text-slate-700">
                  {ctx.identified_risks.slice(0, 4).map((risk, i) => (
                    <li key={i}>{risk}</li>
                  ))}
                </ul>
              </div>
              {ctx.missing_requirements_and_gaps.length > 0 && (
                <div>
                  <div className="text-xs font-semibold uppercase tracking-wider text-amber-700">
                    Coverage Gaps
                  </div>
                  <ul className="mt-1 list-disc pl-4 space-y-1 text-xs text-amber-800">
                    {ctx.missing_requirements_and_gaps.slice(0, 3).map((gap, i) => (
                      <li key={i}>{gap}</li>
                    ))}
                  </ul>
                </div>
              )}
            </>
          ) : null}
        </Card>
      </div>

      <Card>
        <div className="mb-3 flex items-center justify-between">
          <h2 className="text-base font-semibold text-navy-950 flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-brand-600" aria-hidden="true" />
            Recent Runs for {activeProject.name}
          </h2>
          <Link to="/history" className="text-xs font-medium text-brand-600 hover:underline">
            Full History
          </Link>
        </div>
        {runs.length === 0 ? (
          <p className="text-sm text-slate-600">No verification runs recorded yet.</p>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Run</th>
                  <th className="py-2 pr-4">State</th>
                  <th className="py-2 pr-4">Passed</th>
                  <th className="py-2 pr-4">Failed</th>
                  <th className="py-2 pr-4">Skipped</th>
                  <th className="py-2 pr-4">Req Coverage</th>
                  <th className="py-2">Duration</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {runs.slice(0, 5).map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-4 font-medium text-navy-900">{r.run_label}</td>
                    <td className="py-2.5 pr-4">
                      <StatusPill status={r.state} />
                    </td>
                    <td className="py-2.5 pr-4 text-emerald-700 font-semibold">{r.passed_checks}</td>
                    <td className="py-2.5 pr-4 text-rose-700 font-semibold">{r.failed_checks + r.error_checks}</td>
                    <td className="py-2.5 pr-4 text-slate-600">{r.skipped_checks}</td>
                    <td className="py-2.5 pr-4 font-medium">{r.requirement_coverage_pct}%</td>
                    <td className="py-2.5 text-slate-600">{r.total_duration_ms.toFixed(1)} ms</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}
