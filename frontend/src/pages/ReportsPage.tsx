import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Download, FilePlus2, Trash2 } from "lucide-react";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import { Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "../components/ui/Primitives";
import type { ReportRecord } from "../types";

export function ReportsPage() {
  const { activeProject } = useWorkspace();
  const [format, setFormat] = useState<"json" | "markdown" | "html">("markdown");
  const [title, setTitle] = useState("");
  const [creating, setCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [previewReport, setPreviewReport] = useState<ReportRecord | null>(null);

  const reportsQuery = useQuery({
    queryKey: ["reports", activeProject?.id],
    queryFn: () => api.listReports(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select a project to generate and download verification reports."
      />
    );
  }

  const handleGenerate = async () => {
    setError(null);
    setCreating(true);
    try {
      const rep = await api.createReport(activeProject.id, {
        format,
        title: title.trim() || undefined,
      });
      setTitle("");
      setPreviewReport(rep);
      await reportsQuery.refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not generate report.");
    } finally {
      setCreating(false);
    }
  };

  const handleDownload = (rep: ReportRecord) => {
    const ext = rep.format === "markdown" ? "md" : rep.format;
    const mime =
      rep.format === "json"
        ? "application/json"
        : rep.format === "html"
        ? "text/html"
        : "text/markdown";
    const blob = new Blob([rep.content], { type: mime });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `${rep.id}.${ext}`;
    a.click();
    URL.revokeObjectURL(url);
  };

  const handleDelete = async (repId: string) => {
    await api.deleteReport(activeProject.id, repId);
    if (previewReport?.id === repId) setPreviewReport(null);
    await reportsQuery.refetch();
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Reports &amp; Exports"
        subtitle={`Generate downloadable evidence-backed proof reports for ${activeProject.name}.`}
      />

      {error && <ErrorBanner message={error} />}

      <Card>
        <h2 className="mb-3 text-base font-semibold text-navy-950">Generate New Report</h2>
        <div className="grid gap-3 sm:grid-cols-4">
          <input
            type="text"
            value={title}
            onChange={(e) => setTitle(e.target.value)}
            placeholder="Optional custom report title"
            aria-label="Report title"
            className="sm:col-span-2 rounded-lg border border-slate-300 px-3 py-2 text-sm"
          />
          <select
            value={format}
            onChange={(e) => setFormat(e.target.value as "json" | "markdown" | "html")}
            aria-label="Report export format"
            className="rounded-lg border border-slate-300 px-3 py-2 text-sm"
          >
            <option value="markdown">Markdown (.md)</option>
            <option value="json">JSON (.json)</option>
            <option value="html">HTML Report (.html)</option>
          </select>
          <button
            type="button"
            disabled={creating}
            onClick={handleGenerate}
            className="inline-flex items-center justify-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
          >
            <FilePlus2 className="h-4 w-4" aria-hidden="true" />
            {creating ? "Generating..." : "Generate Report"}
          </button>
        </div>
      </Card>

      {reportsQuery.isLoading ? (
        <LoadingState label="Loading saved reports..." />
      ) : (reportsQuery.data?.length ?? 0) === 0 ? (
        <EmptyState
          title="No reports generated yet"
          description="Run verification first, then generate a JSON, Markdown, or HTML report here."
        />
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          <Card>
            <h2 className="mb-3 text-base font-semibold text-navy-950">Saved Reports</h2>
            <ul className="divide-y divide-slate-200">
              {reportsQuery.data?.map((rep) => (
                <li key={rep.id} className="flex items-center justify-between gap-2 py-3">
                  <button
                    type="button"
                    onClick={() => setPreviewReport(rep)}
                    className="text-left min-w-0 flex-1 hover:underline"
                  >
                    <div className="truncate text-sm font-medium text-navy-950">{rep.title}</div>
                    <div className="text-xs text-slate-500">
                      {rep.format.toUpperCase()} · {new Date(rep.created_at).toLocaleString()}
                    </div>
                  </button>
                  <div className="flex items-center gap-1.5">
                    <button
                      type="button"
                      onClick={() => handleDownload(rep)}
                      className="inline-flex items-center gap-1 rounded border border-slate-300 px-2.5 py-1 text-xs font-medium text-navy-900 hover:bg-slate-100"
                    >
                      <Download className="h-3.5 w-3.5" aria-hidden="true" /> Download
                    </button>
                    <button
                      type="button"
                      onClick={() => handleDelete(rep.id)}
                      className="rounded p-1.5 text-slate-400 hover:text-rose-700"
                      aria-label={`Delete report ${rep.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          </Card>

          <Card>
            <h2 className="mb-3 text-base font-semibold text-navy-950">Report Preview</h2>
            {!previewReport ? (
              <p className="text-sm text-slate-600">Select a report on the left to inspect its contents.</p>
            ) : (
              <pre className="max-h-96 overflow-auto rounded-lg bg-slate-900 p-4 text-xs text-slate-100 font-mono whitespace-pre-wrap">
                {previewReport.content}
              </pre>
            )}
          </Card>
        </div>
      )}
    </div>
  );
}
