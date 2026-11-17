
import { NavLink, useNavigate } from "react-router-dom";

import {
  LayoutDashboard,
  Bot,
  Building2,
  Users,
  Workflow,
  FileText,
  Settings,
  HelpCircle,
  Sparkles,
  ChevronDown,
  LogOut,
} from "lucide-react";

import { useAuth } from "../../contexts/AuthContext";

const navigation = [
  {
    title: "WORKSPACE",
    items: [
      { name: "Overview", path: "/", icon: LayoutDashboard },
      { name: "AI Assistant", path: "/assistant", icon: Bot },
      { name: "Organizations", path: "/organizations", icon: Building2 },
    ],
  },
  {
    title: "BUSINESS TOOLS",
    items: [
      { name: "CRM", path: "/crm", icon: Users },
      { name: "Workflows", path: "/workflows", icon: Workflow },
      { name: "Documents", path: "/documents", icon: FileText },
    ],
  },
];

export default function Sidebar() {
  const { user, logout } = useAuth();
  const navigate = useNavigate();

  const initials =
    user?.name
      ?.trim()
      .split(/\s+/)
      .map((part) => part.charAt(0))
      .join("")
      .slice(0, 2)
      .toUpperCase() || "NA";

  function handleLogout() {
    logout();
    navigate("/login", { replace: true });
  }

  return (
    <aside className="sticky top-0 flex h-screen w-64 shrink-0 flex-col overflow-y-auto border-r border-white/[0.08] bg-[#0d1220] px-4 py-5">

      {/* Brand */}
      <div className="flex shrink-0 items-center gap-3 px-2">
        <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-violet-600 shadow-lg shadow-violet-900/30">
          <Sparkles size={21} className="text-white" />
        </div>

        <div>
          <h1 className="text-lg font-bold tracking-wide text-white">
            NEXUS<span className="text-violet-400">AI</span>
          </h1>

          <p className="text-[10px] tracking-[0.2em] text-slate-500">
            INTELLIGENCE PLATFORM
          </p>
        </div>
      </div>

      {/* Workspace selector */}
      <button
        type="button"
        className="mt-9 flex w-full shrink-0 items-center justify-between rounded-xl border border-white/[0.08] bg-white/[0.03] p-3 text-left transition hover:bg-white/[0.06]"
      >
        <div className="min-w-0">
          <p className="text-[10px] font-medium tracking-wider text-slate-500">
            CURRENT WORKSPACE
          </p>

          <p className="mt-1 truncate text-sm font-medium text-slate-200">
            Your workspace
          </p>
        </div>

        <ChevronDown size={16} className="shrink-0 text-slate-400" />
      </button>

      {/* Navigation */}
      <nav className="mt-9 flex-1 space-y-8">
        {navigation.map((group) => (
          <div key={group.title}>
            <p className="mb-3 px-3 text-[10px] font-semibold tracking-[0.18em] text-slate-500">
              {group.title}
            </p>

            <div className="space-y-1">
              {group.items.map((item) => {
                const Icon = item.icon;

                return (
                  <NavLink
                    key={item.path}
                    to={item.path}
                    end={item.path === "/"}
                    className={({ isActive }) =>
                      `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm transition-all ${
                        isActive
                          ? "border border-violet-400/15 bg-violet-500/15 font-medium text-violet-300"
                          : "text-slate-400 hover:bg-white/[0.05] hover:text-white"
                      }`
                    }
                  >
                    <Icon size={18} strokeWidth={1.8} />
                    <span>{item.name}</span>
                  </NavLink>
                );
              })}
            </div>
          </div>
        ))}
      </nav>

      {/* Bottom section */}
      <div className="mt-8 shrink-0 space-y-2 border-t border-white/[0.08] pt-4">

        {/* Help */}
        <button
          type="button"
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-slate-400 transition hover:bg-white/[0.05] hover:text-white"
        >
          <HelpCircle size={18} />
          Help & Support
        </button>

        {/* Settings */}
        <button
          type="button"
          className="flex w-full items-center gap-3 rounded-xl px-3 py-2.5 text-sm text-slate-400 transition hover:bg-white/[0.05] hover:text-white"
        >
          <Settings size={18} />
          Settings
        </button>

        {/* Dynamic user profile */}
        <div className="mt-4 flex min-w-0 items-center gap-3 rounded-xl border border-white/[0.06] bg-white/[0.04] p-3">
          <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full border border-violet-400/20 bg-violet-600/20 text-sm font-semibold text-violet-300">
            {initials}
          </div>

          <div className="min-w-0 flex-1">
            <p className="truncate text-sm font-semibold text-white">
              {user?.name || "Loading user"}
            </p>

            <p className="truncate text-xs text-slate-500">
              {user?.email || ""}
            </p>
          </div>
        </div>

        {/* Visible logout button */}
        <button
          type="button"
          onClick={handleLogout}
          className="flex w-full shrink-0 items-center justify-center gap-3 rounded-xl border border-red-400/15 bg-red-500/[0.06] px-4 py-3 text-sm font-medium text-red-300 transition hover:border-red-400/30 hover:bg-red-500/15 hover:text-red-200"
        >
          <LogOut size={18} />
          <span>Sign out</span>
        </button>

      </div>
    </aside>
  );
}
