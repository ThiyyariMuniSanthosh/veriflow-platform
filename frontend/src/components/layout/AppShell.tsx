import { useState } from "react";
import { NavLink, Outlet, useNavigate } from "react-router-dom";
import {
  Activity,
  Bot,
  CheckSquare,
  Code2,
  FileText,
  FolderGit2,
  History,
  LayoutDashboard,
  LogOut,
  Menu,
  PlusCircle,
  Settings,
  ShieldAlert,
  ShieldCheck,
  Sparkles,
  Target,
  Zap,
  X,
} from "lucide-react";
import { useAuth } from "../../context/AuthContext";
import { useWorkspace } from "../../context/WorkspaceContext";

const NAV_GROUPS = [
  {
    label: "Workspace",
    items: [
      { to: "/dashboard", label: "Dashboard", icon: LayoutDashboard },
      { to: "/projects/new", label: "New Project", icon: PlusCircle },
      { to: "/workspace", label: "Project Workspace", icon: FolderGit2 },
      { to: "/verify", label: "Verification Center", icon: ShieldCheck },
    ],
  },
  {
    label: "Verification Engines",
    items: [
      { to: "/engines/code-quality", label: "Code Quality", icon: Code2 },
      { to: "/engines/security", label: "Security", icon: ShieldAlert },
      { to: "/engines/efficiency", label: "Efficiency", icon: Zap },
      { to: "/engines/testing", label: "Testing", icon: CheckSquare },
      { to: "/engines/accessibility", label: "Accessibility", icon: Sparkles },
      { to: "/engines/alignment", label: "Requirement Alignment", icon: Target },
    ],
  },
  {
    label: "Proof & Intelligence",
    items: [
      { to: "/proof-engine", label: "Proof Engine", icon: Activity },
      { to: "/history", label: "Verification History", icon: History },
      { to: "/reports", label: "Reports & Exports", icon: FileText },
      { to: "/assistant", label: "Intelligent Assistant", icon: Bot },
      { to: "/settings", label: "Settings", icon: Settings },
    ],
  },
];

export function AppShell() {
  const { user, health, logout } = useAuth();
  const { projects, activeProjectId, setActiveProjectId } = useWorkspace();
  const navigate = useNavigate();
  const [mobileNavOpen, setMobileNavOpen] = useState(false);

  const handleLogout = async () => {
    await logout();
    navigate("/");
  };

  const sidebarContent = (
    <div className="flex h-full flex-col bg-white border-r border-slate-200">
      <div className="flex items-center justify-between border-b border-slate-200 px-5 py-4">
        <NavLink to="/dashboard" className="flex items-center gap-2.5">
          <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-navy-900 text-white">
            <ShieldCheck className="h-4 w-4" aria-hidden="true" />
          </div>
          <div>
            <div className="text-sm font-bold tracking-tight text-navy-950">VERIFLOW</div>
            <div className="text-[11px] text-slate-500">Prove It Works</div>
          </div>
        </NavLink>
        <button
          type="button"
          className="rounded-md p-1 text-slate-500 hover:bg-slate-100 lg:hidden"
          onClick={() => setMobileNavOpen(false)}
          aria-label="Close navigation menu"
        >
          <X className="h-5 w-5" />
        </button>
      </div>

      <div className="border-b border-slate-200 px-4 py-3">
        <label htmlFor="active-project-select" className="block text-[11px] font-semibold uppercase tracking-wider text-slate-500">
          Active Project
        </label>
        <select
          id="active-project-select"
          value={activeProjectId || ""}
          onChange={(e) => setActiveProjectId(e.target.value || null)}
          className="mt-1.5 w-full rounded-lg border border-slate-300 bg-slate-50 px-2.5 py-1.5 text-sm font-medium text-navy-900 focus:border-brand-600 focus:bg-white"
        >
          {projects.length === 0 ? (
            <option value="">No projects yet</option>
          ) : (
            projects.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}
              </option>
            ))
          )}
        </select>
      </div>

      <nav aria-label="Primary navigation" className="flex-1 overflow-y-auto px-3 py-4 space-y-5">
        {NAV_GROUPS.map((group) => (
          <div key={group.label}>
            <div className="px-2.5 pb-1.5 text-[11px] font-semibold uppercase tracking-wider text-slate-400">
              {group.label}
            </div>
            <ul className="space-y-0.5">
              {group.items.map((item) => {
                const Icon = item.icon;
                return (
                  <li key={item.to}>
                    <NavLink
                      to={item.to}
                      onClick={() => setMobileNavOpen(false)}
                      className={({ isActive }) =>
                        `flex items-center gap-2.5 rounded-lg px-2.5 py-2 text-sm font-medium transition-colors ${
                          isActive
                            ? "bg-brand-50 text-brand-700"
                            : "text-slate-700 hover:bg-slate-100 hover:text-navy-900"
                        }`
                      }
                    >
                      <Icon className="h-4 w-4 shrink-0" aria-hidden="true" />
                      <span>{item.label}</span>
                    </NavLink>
                  </li>
                );
              })}
            </ul>
          </div>
        ))}
      </nav>

      <div className="border-t border-slate-200 p-4 space-y-2.5">
        {health && (
          <div className="rounded-lg bg-slate-50 px-3 py-2 text-[11px] text-slate-600 border border-slate-200">
            <div className="font-semibold text-navy-900">
              {health.firebase_configured ? "Firebase Firestore" : "Local Verified Mode"}
            </div>
            <div className="truncate">
              Assistant: {health.assistant_mode === "gemini_ai_assisted" ? "Gemini AI" : "Local Context Rules"}
            </div>
          </div>
        )}
        <div className="flex items-center justify-between">
          <div className="min-w-0">
            <div className="truncate text-sm font-medium text-navy-900">{user?.display_name}</div>
            <div className="truncate text-xs text-slate-500">{user?.email}</div>
          </div>
          <button
            type="button"
            onClick={handleLogout}
            className="rounded-lg p-2 text-slate-500 hover:bg-slate-100 hover:text-rose-700"
            title="Sign out"
            aria-label="Sign out"
          >
            <LogOut className="h-4 w-4" />
          </button>
        </div>
      </div>
    </div>
  );

  return (
    <div className="min-h-screen bg-slate-50 text-navy-950 lg:flex">
      {/* Desktop sidebar */}
      <aside className="hidden w-64 shrink-0 lg:block">{sidebarContent}</aside>

      {/* Mobile drawer */}
      {mobileNavOpen && (
        <div className="fixed inset-0 z-50 flex lg:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={() => setMobileNavOpen(false)}
            aria-hidden="true"
          />
          <div className="relative z-10 w-72 max-w-full">{sidebarContent}</div>
        </div>
      )}

      {/* Main content */}
      <div className="flex-1 flex flex-col min-w-0">
        <header className="sticky top-0 z-30 flex items-center justify-between border-b border-slate-200 bg-white px-4 py-3 lg:px-8">
          <div className="flex items-center gap-3">
            <button
              type="button"
              className="rounded-lg border border-slate-200 p-2 text-slate-700 hover:bg-slate-100 lg:hidden"
              onClick={() => setMobileNavOpen(true)}
              aria-label="Open navigation menu"
            >
              <Menu className="h-5 w-5" />
            </button>
            <div className="text-xs font-medium text-slate-500">
              Challenge Vertical:{" "}
              <span className="font-mono font-semibold text-navy-900">
                {health?.challenge_vertical || "PENDING_OFFICIAL_CONFIRMATION"}
              </span>
            </div>
          </div>
          <div className="flex items-center gap-3 text-xs text-slate-600">
            <span className="hidden sm:inline">Evidence-backed verification platform</span>
          </div>
        </header>

        <main className="flex-1 p-4 sm:p-6 lg:p-8 max-w-7xl w-full mx-auto">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
