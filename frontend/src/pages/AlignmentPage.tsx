import { Link } from "react-router-dom";
import { useQuery } from "@tanstack/react-query";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import {
  Card,
  EmptyState,
  LoadingState,
  StatusPill,
} from "../components/ui/Primitives";
import { EngineDetailView } from "../components/engines/EngineDetailView";

export function AlignmentPage() {
  const { activeProject } = useWorkspace();

  const reqsQuery = useQuery({
    queryKey: ["project-reqs", activeProject?.id],
    queryFn: () => api.listRequirements(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select a project to inspect Problem Statement Alignment."
      />
    );
  }

  const reqs = reqsQuery.data ?? [];
  const verified = reqs.filter((r) => r.verification_status === "verified").length;
  const pct = reqs.length > 0 ? ((verified / reqs.length) * 100).toFixed(1) : "0.0";

  return (
    <div className="space-y-6">
      <Card>
        <div className="flex flex-wrap items-center justify-between gap-2">
          <div>
            <h2 className="text-base font-semibold text-navy-950">
              Requirement Traceability Matrix ({verified}/{reqs.length} Verified — {pct}%)
            </h2>
            <p className="text-xs text-slate-600">
              Requirements are marked VERIFIED only when all linked engine checks actually executed and passed.
            </p>
          </div>
          <Link to="/workspace" className="text-xs font-semibold text-brand-600 hover:underline">
            Manage Requirements
          </Link>
        </div>
        {reqsQuery.isLoading ? (
          <LoadingState label="Loading requirements..." />
        ) : reqs.length === 0 ? (
          <p className="mt-3 text-sm text-slate-600">No requirements tracked yet.</p>
        ) : (
          <div className="mt-4 overflow-x-auto">
            <table className="w-full text-left text-sm">
              <thead className="border-b border-slate-200 text-xs uppercase text-slate-500">
                <tr>
                  <th className="py-2 pr-4">Requirement</th>
                  <th className="py-2 pr-4">Type</th>
                  <th className="py-2 pr-4">Priority</th>
                  <th className="py-2 pr-4">Linked Engines</th>
                  <th className="py-2 pr-4">Proof Status</th>
                  <th className="py-2">Evidence Links</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-200">
                {reqs.map((r) => (
                  <tr key={r.id}>
                    <td className="py-2.5 pr-4 font-medium text-navy-950">{r.title}</td>
                    <td className="py-2.5 pr-4 text-xs uppercase text-slate-600">{r.req_type.replace("_", " ")}</td>
                    <td className="py-2.5 pr-4 text-xs uppercase text-slate-600">{r.priority}</td>
                    <td className="py-2.5 pr-4 text-xs text-slate-600">{r.linked_engines.join(", ")}</td>
                    <td className="py-2.5 pr-4">
                      <StatusPill status={r.verification_status} />
                    </td>
                    <td className="py-2.5 font-mono text-xs text-slate-600">{r.evidence_ids.length}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <EngineDetailView
        category="alignment"
        title="Problem Statement Alignment Engine"
        subtitle="Traces functional and non-functional requirements directly to executed evidence records."
      />
    </div>
  );
}
