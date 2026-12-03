import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import { Card, ErrorBanner, PageHeader } from "../components/ui/Primitives";

export function CreateProjectPage() {
  const navigate = useNavigate();
  const { refetchProjects, setActiveProjectId } = useWorkspace();

  const [name, setName] = useState("");
  const [description, setDescription] = useState("");
  const [intendedUsers, setIntendedUsers] = useState("");
  const [techStackInput, setTechStackInput] = useState("Python, FastAPI, HTML, Pytest");
  const [targetUrl, setTargetUrl] = useState("");
  const [authorizedUrl, setAuthorizedUrl] = useState(false);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const fillExamPreset = () => {
    setName("University Student Exam Portal");
    setDescription(
      "Online student examination and automated grading portal where university students submit answers, view scores, and administrators audit results."
    );
    setIntendedUsers("University students, instructors, and academic exam proctors");
    setTechStackInput("Python, SQLite, HTML, CSS, Pytest");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    if (name.trim().length < 2 || description.trim().length < 10) {
      setError("Please enter a valid project name and a detailed description (10+ characters).");
      return;
    }
    setSubmitting(true);
    try {
      const stack = techStackInput
        .split(",")
        .map((s) => s.trim())
        .filter(Boolean);
      const created = await api.createProject({
        name: name.trim(),
        description: description.trim(),
        intended_users: intendedUsers.trim(),
        tech_stack: stack,
        target_url: targetUrl.trim() || null,
        authorized_target_confirmed: authorizedUrl,
      });
      await refetchProjects();
      setActiveProjectId(created.id);
      navigate("/workspace");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to create project.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="max-w-3xl">
      <PageHeader
        title="Create Verification Project"
        subtitle="Describe your application and target users so VERIFLOW's assistant selects context-appropriate checks."
        actions={
          <button
            type="button"
            onClick={fillExamPreset}
            className="rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-navy-900 hover:bg-slate-100"
          >
            Fill Student Exam Demo Details
          </button>
        }
      />

      <Card>
        {error && (
          <div className="mb-4">
            <ErrorBanner message={error} />
          </div>
        )}

        <form onSubmit={handleSubmit} className="space-y-4">
          <div>
            <label htmlFor="proj-name" className="block text-sm font-medium text-navy-900">
              Project Name
            </label>
            <input
              id="proj-name"
              type="text"
              required
              value={name}
              onChange={(e) => setName(e.target.value)}
              placeholder="e.g., Campus Student Examination Portal"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="proj-desc" className="block text-sm font-medium text-navy-900">
              Purpose &amp; Expected Behavior
            </label>
            <textarea
              id="proj-desc"
              rows={4}
              required
              value={description}
              onChange={(e) => setDescription(e.target.value)}
              placeholder="Describe what the application does, critical workflows, and sensitive data handled..."
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="proj-users" className="block text-sm font-medium text-navy-900">
              Intended Users
            </label>
            <input
              id="proj-users"
              type="text"
              required
              value={intendedUsers}
              onChange={(e) => setIntendedUsers(e.target.value)}
              placeholder="e.g., Students, faculty graders, and accessibility-dependent learners"
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div>
            <label htmlFor="proj-stack" className="block text-sm font-medium text-navy-900">
              Technology Stack (comma-separated)
            </label>
            <input
              id="proj-stack"
              type="text"
              value={techStackInput}
              onChange={(e) => setTechStackInput(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
          </div>

          <div className="rounded-lg border border-slate-200 bg-slate-50 p-4 space-y-2.5">
            <label htmlFor="proj-url" className="block text-sm font-medium text-navy-900">
              Optional Authorized Target URL (for live browser axe-core checks)
            </label>
            <input
              id="proj-url"
              type="url"
              value={targetUrl}
              onChange={(e) => setTargetUrl(e.target.value)}
              placeholder="https://staging.example.com"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            />
            <label className="flex items-start gap-2 text-xs text-slate-700">
              <input
                type="checkbox"
                checked={authorizedUrl}
                onChange={(e) => setAuthorizedUrl(e.target.checked)}
                className="mt-0.5"
              />
              <span>
                I confirm I own or have explicit written authorization to run automated accessibility checks against this URL.
              </span>
            </label>
          </div>

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="submit"
              disabled={submitting}
              className="rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              {submitting ? "Creating..." : "Create Project"}
            </button>
          </div>
        </form>
      </Card>
    </div>
  );
}
