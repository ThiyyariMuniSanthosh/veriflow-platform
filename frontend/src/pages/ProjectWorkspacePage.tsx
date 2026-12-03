import React, { useState } from "react";
import { Link, useNavigate } from "react-router-dom";
import { useQuery, useQueryClient } from "@tanstack/react-query";
import { FileCode2, FolderUp, Plus, ShieldCheck, Trash2 } from "lucide-react";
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

const ENGINE_OPTIONS: EngineCategory[] = [
  "code_quality",
  "security",
  "efficiency",
  "testing",
  "accessibility",
  "alignment",
];

export function ProjectWorkspacePage() {
  const { activeProject, refetchProjects, setActiveProjectId } = useWorkspace();
  const queryClient = useQueryClient();
  const navigate = useNavigate();

  const [notice, setNotice] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [uploading, setUploading] = useState(false);

  // Requirement form state
  const [reqTitle, setReqTitle] = useState("");
  const [reqDesc, setReqDesc] = useState("");
  const [reqType, setReqType] = useState<"functional" | "non_functional">("functional");
  const [reqPriority, setReqPriority] = useState<"critical" | "high" | "medium" | "low">("high");
  const [reqExpected, setReqExpected] = useState("");
  const [reqEngines, setReqEngines] = useState<EngineCategory[]>(["testing", "security"]);

  // Edit project state
  const [editDesc, setEditDesc] = useState<string | null>(null);

  const filesQuery = useQuery({
    queryKey: ["project-files", activeProject?.id],
    queryFn: () => api.listFiles(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  const reqsQuery = useQuery({
    queryKey: ["project-reqs", activeProject?.id],
    queryFn: () => api.listRequirements(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No project selected"
        description="Create or select a project to upload source files and manage requirements."
        action={
          <Link
            to="/projects/new"
            className="rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
          >
            Create Project
          </Link>
        }
      />
    );
  }

  const handleUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const fileList = e.target.files;
    if (!fileList || fileList.length === 0) return;
    setError(null);
    setNotice(null);
    setUploading(true);
    try {
      const res = await api.uploadFiles(activeProject.id, Array.from(fileList));
      setNotice(`Uploaded and validated ${res.count} file(s) safely.`);
      await refetchProjects();
      await filesQuery.refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
      e.target.value = "";
    }
  };

  const handleLoadSample = async (variant: "flawed" | "fixed") => {
    setError(null);
    setNotice(null);
    setUploading(true);
    try {
      const res = await api.loadSample(activeProject.id, variant);
      setNotice(
        `Loaded clearly labelled sample project (${variant.toUpperCase()}): ${res.count} file(s) staged for real verification.`
      );
      await refetchProjects();
      await filesQuery.refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to load sample.");
    } finally {
      setUploading(false);
    }
  };

  const handleSeedExamRequirements = async () => {
    setError(null);
    try {
      const presets = [
        {
          title: "Accurate Exam Grade Boundary Calculation",
          description: "Scores >= 90 must award grade A and invalid scores must be rejected.",
          req_type: "functional" as const,
          priority: "critical" as const,
          expected_behavior: "Automated unit tests pass for grade boundary 90 and input validation.",
          linked_engines: ["testing"] as EngineCategory[],
        },
        {
          title: "Protect Student Records & Secrets",
          description: "Zero hardcoded secrets, zero SQL string interpolation, and no eval() usage.",
          req_type: "non_functional" as const,
          priority: "critical" as const,
          expected_behavior: "Security SAST and secret scans pass with zero high/critical findings.",
          linked_engines: ["security"] as EngineCategory[],
        },
        {
          title: "Accessible Student Exam Submission Form",
          description: "Students using keyboards and screen readers must have labeled form controls and WCAG AA contrast.",
          req_type: "non_functional" as const,
          priority: "high" as const,
          expected_behavior: "Accessibility checks pass for form labels, semantic button, alt text, and contrast.",
          linked_engines: ["accessibility"] as EngineCategory[],
        },
      ];
      for (const item of presets) {
        await api.createRequirement(activeProject.id, item);
      }
      setNotice("Added 3 baseline student exam requirements.");
      await reqsQuery.refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to add requirements.");
    }
  };

  const handleAddRequirement = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    try {
      await api.createRequirement(activeProject.id, {
        title: reqTitle.trim(),
        description: reqDesc.trim(),
        req_type: reqType,
        priority: reqPriority,
        expected_behavior: reqExpected.trim(),
        linked_engines: reqEngines,
      });
      setReqTitle("");
      setReqDesc("");
      setReqExpected("");
      await reqsQuery.refetch();
      setNotice("Requirement saved to project.");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Could not add requirement.");
    }
  };

  const handleDeleteRequirement = async (reqId: string) => {
    await api.deleteRequirement(activeProject.id, reqId);
    await reqsQuery.refetch();
  };

  const handleSaveDescription = async () => {
    if (!editDesc || editDesc.trim().length < 10) return;
    await api.updateProject(activeProject.id, { description: editDesc.trim() });
    setEditDesc(null);
    await refetchProjects();
    await queryClient.invalidateQueries({ queryKey: ["assistant-context", activeProject.id] });
    setNotice("Project description updated — assistant context will adapt automatically.");
  };

  const handleDeleteProject = async () => {
    if (!window.confirm(`Delete project "${activeProject.name}" and all its verification history?`)) {
      return;
    }
    await api.deleteProject(activeProject.id);
    setActiveProjectId(null);
    await refetchProjects();
    navigate("/dashboard");
  };

  const toggleReqEngine = (eng: EngineCategory) => {
    setReqEngines((prev) => (prev.includes(eng) ? prev.filter((x) => x !== eng) : [...prev, eng]));
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title={activeProject.name}
        subtitle={`Context classification: ${activeProject.detected_category.replace("_", " ")} · Intended users: ${activeProject.intended_users}`}
        actions={
          <>
            <Link
              to="/verify"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-3.5 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              <ShieldCheck className="h-4 w-4" aria-hidden="true" /> Run Verification
            </Link>
            <button
              type="button"
              onClick={handleDeleteProject}
              className="inline-flex items-center gap-1.5 rounded-lg border border-rose-200 bg-white px-3 py-2 text-sm font-medium text-rose-700 hover:bg-rose-50"
            >
              <Trash2 className="h-4 w-4" aria-hidden="true" /> Delete Project
            </button>
          </>
        }
      />

      {error && <ErrorBanner message={error} />}
      {notice && (
        <div className="rounded-lg border border-emerald-200 bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
          {notice}
        </div>
      )}

      {/* Project Overview */}
      <Card>
        <div className="flex items-center justify-between">
          <h2 className="text-base font-semibold text-navy-950">Project Context &amp; Stack</h2>
          <button
            type="button"
            onClick={() => setEditDesc(editDesc === null ? activeProject.description : null)}
            className="text-xs font-medium text-brand-600 hover:underline"
          >
            {editDesc === null ? "Edit Description" : "Cancel"}
          </button>
        </div>
        {editDesc === null ? (
          <p className="mt-2 text-sm text-slate-700">{activeProject.description}</p>
        ) : (
          <div className="mt-3 space-y-2">
            <textarea
              rows={3}
              value={editDesc}
              onChange={(e) => setEditDesc(e.target.value)}
              className="w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="button"
              onClick={handleSaveDescription}
              className="rounded-lg bg-brand-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-brand-700"
            >
              Save Changes
            </button>
          </div>
        )}
        <div className="mt-3 flex flex-wrap gap-1.5">
          {activeProject.tech_stack.map((t) => (
            <span key={t} className="rounded-md bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-700">
              {t}
            </span>
          ))}
        </div>
      </Card>

      {/* Source Upload & Sample Loader */}
      <Card>
        <div className="flex flex-col gap-3 sm:flex-row sm:items-center sm:justify-between">
          <div>
            <h2 className="text-base font-semibold text-navy-950">Source Files &amp; Demo Snapshots</h2>
            <p className="text-xs text-slate-600">
              Upload `.py`, `.ts`, `.tsx`, `.js`, `.html`, `.css`, `requirements.txt`, `package.json`, or a `.zip` archive (max 5 MB).
            </p>
          </div>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              disabled={uploading}
              onClick={() => handleLoadSample("flawed")}
              className="rounded-lg border border-amber-300 bg-amber-50 px-3 py-1.5 text-xs font-semibold text-amber-900 hover:bg-amber-100"
            >
              Load Sample: Flawed Exam App
            </button>
            <button
              type="button"
              disabled={uploading}
              onClick={() => handleLoadSample("fixed")}
              className="rounded-lg border border-emerald-300 bg-emerald-50 px-3 py-1.5 text-xs font-semibold text-emerald-900 hover:bg-emerald-100"
            >
              Load Sample: Fixed Exam App
            </button>
            <label className="inline-flex cursor-pointer items-center gap-1.5 rounded-lg bg-navy-900 px-3 py-1.5 text-xs font-semibold text-white hover:bg-navy-800">
              <FolderUp className="h-3.5 w-3.5" aria-hidden="true" />
              {uploading ? "Staging..." : "Upload Files / ZIP"}
              <input type="file" multiple onChange={handleUpload} className="sr-only" />
            </label>
          </div>
        </div>

        <div className="mt-4">
          {filesQuery.isLoading ? (
            <LoadingState label="Checking staged workspace files..." />
          ) : (filesQuery.data?.files.length ?? 0) === 0 ? (
            <p className="text-sm text-slate-600">
              No source files staged yet. Upload your files or load one of the labelled demo projects above.
            </p>
          ) : (
            <div className="rounded-lg border border-slate-200 divide-y divide-slate-200">
              {filesQuery.data?.files.map((f) => (
                <div key={f.path} className="flex items-center justify-between px-3.5 py-2 text-sm">
                  <span className="flex items-center gap-2 font-mono text-xs text-navy-900">
                    <FileCode2 className="h-4 w-4 text-slate-400" aria-hidden="true" />
                    {f.path}
                  </span>
                  <span className="text-xs text-slate-500">{(f.size_bytes / 1024).toFixed(2)} KB</span>
                </div>
              ))}
            </div>
          )}
        </div>
      </Card>

      {/* Requirements Management */}
      <div className="grid gap-6 lg:grid-cols-2">
        <Card>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-base font-semibold text-navy-950">Tracked Requirements</h2>
            <button
              type="button"
              onClick={handleSeedExamRequirements}
              className="text-xs font-medium text-brand-600 hover:underline"
            >
              + Add Exam Demo Requirements
            </button>
          </div>
          {reqsQuery.isLoading ? (
            <LoadingState label="Loading requirements..." />
          ) : (reqsQuery.data?.length ?? 0) === 0 ? (
            <p className="text-sm text-slate-600">
              No requirements defined yet. Add functional and non-functional requirements so Requirement Alignment can verify proof.
            </p>
          ) : (
            <ul className="divide-y divide-slate-200">
              {reqsQuery.data?.map((req) => (
                <li key={req.id} className="py-3">
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <div className="flex items-center gap-2">
                        <span className="text-sm font-semibold text-navy-950">{req.title}</span>
                        <StatusPill status={req.verification_status} />
                      </div>
                      <p className="mt-1 text-xs text-slate-600">{req.expected_behavior}</p>
                      <div className="mt-1.5 flex flex-wrap gap-1.5 text-[11px] text-slate-500">
                        <span className="uppercase">{req.req_type.replace("_", " ")}</span> ·
                        <span className="uppercase">{req.priority}</span> ·
                        <span>Evidence: {req.evidence_ids.length}</span>
                      </div>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDeleteRequirement(req.id)}
                      className="rounded p-1 text-slate-400 hover:text-rose-700"
                      aria-label={`Delete requirement ${req.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </Card>

        <Card>
          <h2 className="mb-3 text-base font-semibold text-navy-950">Add Requirement</h2>
          <form onSubmit={handleAddRequirement} className="space-y-3">
            <div>
              <label htmlFor="req-title" className="block text-xs font-medium text-navy-900">
                Title
              </label>
              <input
                id="req-title"
                type="text"
                required
                value={reqTitle}
                onChange={(e) => setReqTitle(e.target.value)}
                placeholder="e.g., Role-based access control on grade updates"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="req-type" className="block text-xs font-medium text-navy-900">
                  Type
                </label>
                <select
                  id="req-type"
                  value={reqType}
                  onChange={(e) => setReqType(e.target.value as "functional" | "non_functional")}
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                >
                  <option value="functional">Functional</option>
                  <option value="non_functional">Non-Functional</option>
                </select>
              </div>
              <div>
                <label htmlFor="req-prio" className="block text-xs font-medium text-navy-900">
                  Priority
                </label>
                <select
                  id="req-prio"
                  value={reqPriority}
                  onChange={(e) =>
                    setReqPriority(e.target.value as "critical" | "high" | "medium" | "low")
                  }
                  className="mt-1 w-full rounded-lg border border-slate-300 px-2.5 py-1.5 text-sm"
                >
                  <option value="critical">Critical</option>
                  <option value="high">High</option>
                  <option value="medium">Medium</option>
                  <option value="low">Low</option>
                </select>
              </div>
            </div>

            <div>
              <label htmlFor="req-desc" className="block text-xs font-medium text-navy-900">
                Description
              </label>
              <textarea
                id="req-desc"
                rows={2}
                required
                value={reqDesc}
                onChange={(e) => setReqDesc(e.target.value)}
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <label htmlFor="req-exp" className="block text-xs font-medium text-navy-900">
                Expected Verifiable Behavior
              </label>
              <input
                id="req-exp"
                type="text"
                required
                value={reqExpected}
                onChange={(e) => setReqExpected(e.target.value)}
                placeholder="What must be true in tests/checks to prove this requirement?"
                className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-1.5 text-sm"
              />
            </div>

            <div>
              <div className="text-xs font-medium text-navy-900 mb-1.5">Linked Verification Engines</div>
              <div className="flex flex-wrap gap-2">
                {ENGINE_OPTIONS.filter((e) => e !== "alignment").map((eng) => (
                  <label key={eng} className="inline-flex items-center gap-1.5 rounded border border-slate-200 px-2 py-1 text-xs">
                    <input
                      type="checkbox"
                      checked={reqEngines.includes(eng)}
                      onChange={() => toggleReqEngine(eng)}
                    />
                    {eng.replace("_", " ")}
                  </label>
                ))}
              </div>
            </div>

            <button
              type="submit"
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700"
            >
              <Plus className="h-4 w-4" aria-hidden="true" /> Add Requirement
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
}
