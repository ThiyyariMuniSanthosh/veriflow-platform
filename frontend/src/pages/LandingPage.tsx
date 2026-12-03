import { Link } from "react-router-dom";
import {
  Activity,
  ArrowRight,
  Bot,
  CheckCircle2,
  Code2,
  FileCheck2,
  Lock,
  ShieldCheck,
  Sparkles,
  Target,
  Zap,
} from "lucide-react";
import { useAuth } from "../context/AuthContext";

const ENGINES = [
  { name: "Code Quality", desc: "Language & framework detection, AST complexity, maintainability, and duplicate code detection.", icon: Code2 },
  { name: "Security", desc: "Secret detection with automatic redaction, dependency advisories, and SAST checks.", icon: Lock },
  { name: "Efficiency", desc: "Algorithmic bottleneck detection, async blocking checks, footprint, and before/after deltas.", icon: Zap },
  { name: "Testing", desc: "Automated test discovery, isolated subprocess execution, PASS/FAIL/SKIPPED/ERROR, and real coverage.", icon: CheckCircle2 },
  { name: "Accessibility", desc: "Semantic HTML, accessible labels, WCAG color contrast math, keyboard checks, and axe-core.", icon: Sparkles },
  { name: "Requirement Alignment", desc: "Maps functional & non-functional requirements directly to executed proof records.", icon: Target },
];

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-white text-navy-950">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-navy-900 text-white">
              <ShieldCheck className="h-5 w-5" aria-hidden="true" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight">VERIFLOW</span>
              <span className="ml-2 hidden rounded bg-slate-100 px-2 py-0.5 text-xs font-medium text-slate-600 sm:inline">
                Software Verification & Proof
              </span>
            </div>
          </div>
          <div className="flex items-center gap-3">
            {user ? (
              <Link
                to="/dashboard"
                className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
              >
                Open Workspace <ArrowRight className="h-4 w-4" aria-hidden="true" />
              </Link>
            ) : (
              <>
                <Link to="/auth" className="text-sm font-medium text-slate-700 hover:text-navy-900">
                  Sign in
                </Link>
                <Link
                  to="/auth?mode=register"
                  className="inline-flex items-center gap-1.5 rounded-lg bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
                >
                  Get Started <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main>
        <section className="border-b border-slate-200 bg-slate-50 py-16 sm:py-24">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <div className="max-w-3xl">
              <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3 py-1 text-xs font-medium text-navy-800">
                <Activity className="h-3.5 w-3.5 text-brand-600" aria-hidden="true" />
                Evidence-Backed Engineering Verification
              </div>
              <h1 className="mt-5 text-4xl font-bold tracking-tight text-navy-950 sm:text-5xl">
                Don&apos;t Just Build Software. Prove It Works.
              </h1>
              <p className="mt-4 text-lg leading-relaxed text-slate-600">
                VERIFLOW connects project requirements, context-aware risk analysis, six real verification engines,
                and an auditable Proof Engine—distinguishing executed proof from unverified assumptions.
              </p>
              <div className="mt-8 flex flex-wrap gap-3">
                <Link
                  to={user ? "/projects/new" : "/auth?mode=register"}
                  className="inline-flex items-center gap-2 rounded-lg bg-brand-600 px-5 py-2.5 text-sm font-semibold text-white hover:bg-brand-700"
                >
                  Start Verifying a Project <ArrowRight className="h-4 w-4" aria-hidden="true" />
                </Link>
                <Link
                  to={user ? "/dashboard" : "/auth"}
                  className="inline-flex items-center gap-2 rounded-lg border border-slate-300 bg-white px-5 py-2.5 text-sm font-semibold text-navy-900 hover:bg-slate-100"
                >
                  Inspect Proof Engine
                </Link>
              </div>
            </div>
          </div>
        </section>

        <section className="py-16">
          <div className="mx-auto max-w-6xl px-4 sm:px-6">
            <h2 className="text-2xl font-semibold text-navy-950">Six Real Verification Engines</h2>
            <p className="mt-1 text-sm text-slate-600">
              Every engine records structured evidence with expected vs. actual results, execution timings, and reproduction guidance.
            </p>
            <div className="mt-8 grid gap-5 sm:grid-cols-2 lg:grid-cols-3">
              {ENGINES.map((engine) => {
                const Icon = engine.icon;
                return (
                  <div key={engine.name} className="veriflow-card p-5">
                    <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-brand-50 text-brand-600">
                      <Icon className="h-5 w-5" aria-hidden="true" />
                    </div>
                    <h3 className="mt-3 text-base font-semibold text-navy-950">{engine.name}</h3>
                    <p className="mt-1.5 text-sm text-slate-600">{engine.desc}</p>
                  </div>
                );
              })}
            </div>
          </div>
        </section>

        <section className="border-t border-slate-200 bg-slate-50 py-16">
          <div className="mx-auto max-w-6xl px-4 sm:px-6 grid gap-8 md:grid-cols-2">
            <div className="veriflow-card p-6">
              <div className="flex items-center gap-2 text-brand-700 font-semibold text-sm">
                <FileCheck2 className="h-4 w-4" aria-hidden="true" /> Signature Proof Engine
              </div>
              <h3 className="mt-2 text-xl font-semibold text-navy-950">Traceable Evidence, Not Guesswork</h3>
              <p className="mt-2 text-sm text-slate-600">
                Every check writes an immutable-style evidence record linking Verification ID, timestamp, expected vs. actual outcome,
                remediation steps, and before/after run diffs—exportable as JSON, Markdown, or HTML reports.
              </p>
            </div>
            <div className="veriflow-card p-6">
              <div className="flex items-center gap-2 text-brand-700 font-semibold text-sm">
                <Bot className="h-4 w-4" aria-hidden="true" /> Context-Aware Assistant
              </div>
              <h3 className="mt-2 text-xl font-semibold text-navy-950">Understands Your Domain &amp; Users</h3>
              <p className="mt-2 text-sm text-slate-600">
                Classifies whether you are building an exam portal, e-commerce checkout, or clinical tool, explains why specific checks
                matter, surfaces missing requirements, and prioritizes fixes transparently.
              </p>
            </div>
          </div>
        </section>
      </main>
    </div>
  );
}
