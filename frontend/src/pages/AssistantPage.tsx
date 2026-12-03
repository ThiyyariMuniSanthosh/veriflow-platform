import React, { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Bot, Send } from "lucide-react";
import { api } from "../services/api";
import { useWorkspace } from "../context/WorkspaceContext";
import { Card, EmptyState, ErrorBanner, LoadingState, PageHeader } from "../components/ui/Primitives";

const QUICK_PROMPTS = [
  "Which verification checks should I run for this project and why?",
  "What missing requirements or untested areas remain?",
  "Compare our previous and current verification results.",
  "What are the highest-priority fixes right now?",
];

export function AssistantPage() {
  const { activeProject } = useWorkspace();
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const contextQuery = useQuery({
    queryKey: ["assistant-context", activeProject?.id],
    queryFn: () => api.getAssistantContext(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  const messagesQuery = useQuery({
    queryKey: ["assistant-messages", activeProject?.id],
    queryFn: () => api.listAssistantMessages(activeProject!.id),
    enabled: Boolean(activeProject?.id),
  });

  if (!activeProject) {
    return (
      <EmptyState
        title="No active project"
        description="Select a project so VERIFLOW's Assistant can inspect its context and verification evidence."
      />
    );
  }

  const sendMessage = async (text: string) => {
    const trimmed = text.trim();
    if (!trimmed) return;
    setError(null);
    setSending(true);
    try {
      await api.sendAssistantMessage(activeProject.id, trimmed);
      setInput("");
      await messagesQuery.refetch();
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to contact assistant.");
    } finally {
      setSending(false);
    }
  };

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    sendMessage(input);
  };

  const ctx = contextQuery.data;
  const messages = messagesQuery.data ?? [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Intelligent VERIFLOW Assistant"
        subtitle={`Context-aware risk planner & evidence advisor for ${activeProject.name}.`}
      />

      {error && <ErrorBanner message={error} />}

      <div className="grid gap-6 lg:grid-cols-3">
        <Card className="space-y-4">
          <div className="flex items-center gap-2 text-sm font-semibold text-navy-950">
            <Bot className="h-4 w-4 text-brand-600" aria-hidden="true" />
            Live Project Context
          </div>
          {contextQuery.isLoading ? (
            <LoadingState label="Evaluating project context..." />
          ) : ctx ? (
            <div className="space-y-3 text-xs">
              <div className="rounded-lg bg-slate-50 p-3 border border-slate-200">
                <div className="font-semibold text-navy-950">{ctx.domain_label}</div>
                <div className="mt-1 text-slate-600">Users: {ctx.intended_users}</div>
              </div>
              <div>
                <div className="font-semibold uppercase tracking-wider text-slate-500">Domain Risks</div>
                <ul className="mt-1 list-disc pl-4 space-y-1 text-slate-700">
                  {ctx.identified_risks.map((r, i) => (
                    <li key={i}>{r}</li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="font-semibold uppercase tracking-wider text-slate-500">Verification Truth Rule</div>
                <p className="mt-1 text-slate-600">{ctx.verification_truth_note}</p>
              </div>
            </div>
          ) : null}
        </Card>

        <Card className="lg:col-span-2 flex flex-col">
          <div className="mb-3 flex flex-wrap gap-2">
            {QUICK_PROMPTS.map((q) => (
              <button
                key={q}
                type="button"
                disabled={sending}
                onClick={() => sendMessage(q)}
                className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-navy-900 hover:bg-brand-50 hover:border-brand-200"
              >
                {q}
              </button>
            ))}
          </div>

          <div className="flex-1 space-y-3 overflow-y-auto rounded-lg border border-slate-200 bg-slate-50 p-4 min-h-[320px] max-h-[480px]">
            {messagesQuery.isLoading ? (
              <LoadingState label="Loading conversation..." />
            ) : messages.length === 0 ? (
              <p className="text-sm text-slate-600">
                Ask a question below or click a prompt above. VERIFLOW inspects your project description, requirements, and executed evidence records before answering.
              </p>
            ) : (
              messages.map((m) => (
                <div
                  key={m.id}
                  className={`rounded-lg p-3.5 text-sm ${
                    m.role === "user"
                      ? "ml-8 bg-navy-900 text-white"
                      : "mr-8 bg-white border border-slate-200 text-navy-950"
                  }`}
                >
                  <div className="mb-1 flex items-center justify-between text-[11px] opacity-75">
                    <span className="font-semibold uppercase">{m.role}</span>
                    <span>{m.mode}</span>
                  </div>
                  <div className="whitespace-pre-wrap leading-relaxed">{m.content}</div>
                </div>
              ))
            )}
          </div>

          <form onSubmit={handleSubmit} className="mt-3 flex gap-2">
            <input
              type="text"
              value={input}
              onChange={(e) => setInput(e.target.value)}
              placeholder="Ask about risks, failed checks, missing requirements, or run diffs..."
              aria-label="Message to VERIFLOW Assistant"
              className="flex-1 rounded-lg border border-slate-300 px-3 py-2 text-sm"
            />
            <button
              type="submit"
              disabled={sending}
              className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-semibold text-white hover:bg-brand-700 disabled:opacity-60"
            >
              <Send className="h-4 w-4" aria-hidden="true" />
              {sending ? "Thinking..." : "Send"}
            </button>
          </form>
        </Card>
      </div>
    </div>
  );
}
