import { useEffect, useState } from "react";

import {
  Activity,
  ArrowUpRight,
  Bot,
  Building2,
  CheckCircle2,
  Clock3,
  Mail,
  Plus,
  Users,
  Zap,
} from "lucide-react";

import { useAuth } from "../../contexts/AuthContext";
import {
  getDashboardOverview,
  type DashboardOverview,
} from "../../services/dashboardService";

function formatDate(date: string | null) {
  if (!date) return "Date unavailable";

  const parsedDate = new Date(date);

  if (Number.isNaN(parsedDate.getTime())) {
    return "Date unavailable";
  }

  return parsedDate.toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
}

export default function DashboardPage() {
  const { accessToken, user } = useAuth();

  const [overview, setOverview] = useState<DashboardOverview | null>(null);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let isActive = true;

    async function loadDashboard() {
      if (!accessToken) {
        setIsLoading(false);
        setError("Your session is unavailable. Please sign in again.");
        return;
      }

      try {
        setIsLoading(true);
        setError("");

        const data = await getDashboardOverview(accessToken);

        if (isActive) {
          setOverview(data);
        }
      } catch (err) {
        if (isActive) {
          setError(
            err instanceof Error
              ? err.message
              : "Unable to load dashboard data."
          );
        }
      } finally {
        if (isActive) {
          setIsLoading(false);
        }
      }
    }

    loadDashboard();

    return () => {
      isActive = false;
    };
  }, [accessToken]);

  const metrics = [
    {
      title: "Organizations",
      value: overview?.statistics.total_organizations ?? "—",
      description: "Workspaces you belong to",
      icon: Building2,
    },
    {
      title: "Team memberships",
      value: overview?.statistics.total_members ?? "—",
      description: "Membership records across your workspaces",
      icon: Users,
    },
    {
      title: "Pending invitations",
      value: overview?.statistics.pending_invitations ?? "—",
      description: "Invitations awaiting acceptance",
      icon: Mail,
    },
    {
      title: "AI Agents",
      value: "—",
      description: "Agent deployment is coming soon",
      icon: Bot,
    },
  ];

  return (
    <div className="mx-auto max-w-[1600px] space-y-8">

      {/* Welcome section */}
      <section className="relative overflow-hidden rounded-2xl border border-violet-400/15 bg-gradient-to-br from-violet-600/20 via-[#151a35] to-[#10172b] p-7 sm:p-9">
        <div className="pointer-events-none absolute -right-16 -top-24 h-72 w-72 rounded-full bg-violet-500/10 blur-3xl" />

        <div className="relative max-w-2xl">
          <div className="inline-flex items-center gap-2 rounded-full border border-violet-400/20 bg-violet-400/10 px-3 py-1.5 text-xs font-medium text-violet-300">
            <Zap size={13} />
            YOUR AI BUSINESS WORKSPACE
          </div>

          <h1 className="mt-5 text-3xl font-semibold tracking-tight text-white sm:text-4xl">
            Welcome{user?.name ? `, ${user.name}` : ""}.
          </h1>

          <p className="mt-3 max-w-xl text-sm leading-6 text-slate-400 sm:text-base">
            Bring your business operations, intelligent automation,
            and information together in one workspace.
          </p>

          <button
            type="button"
            className="mt-7 inline-flex items-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white shadow-lg shadow-violet-950/30 transition hover:bg-violet-500"
          >
            <Plus size={17} />
            Explore your workspace
            <ArrowUpRight size={15} />
          </button>
        </div>
      </section>

      {/* Error message */}
      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300"
        >
          {error}
        </div>
      )}

      {/* Metrics */}
      <section>
        <div className="mb-5 flex items-center justify-between">
          <div>
            <h2 className="text-lg font-semibold text-white">
              Workspace overview
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              Your business activity at a glance.
            </p>
          </div>

          <span className="rounded-lg border border-white/[0.08] bg-white/[0.03] px-3 py-2 text-xs text-slate-400">
            {isLoading ? "Loading..." : "Live data"}
          </span>
        </div>

        <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
          {metrics.map((metric) => {
            const Icon = metric.icon;

            return (
              <article
                key={metric.title}
                className="rounded-2xl border border-white/[0.08] bg-[#111827]/70 p-5 transition hover:border-violet-400/20"
              >
                <div className="flex items-center justify-between">
                  <p className="text-sm text-slate-400">
                    {metric.title}
                  </p>

                  <div className="rounded-xl border border-violet-400/10 bg-violet-400/10 p-2.5 text-violet-300">
                    <Icon size={19} />
                  </div>
                </div>

                <p className="mt-6 text-3xl font-semibold tracking-tight text-white">
                  {isLoading ? "..." : metric.value}
                </p>

                <p className="mt-2 text-xs text-slate-500">
                  {metric.description}
                </p>
              </article>
            );
          })}
        </div>
      </section>

      {/* Main panels */}
      <section className="grid grid-cols-1 gap-5 xl:grid-cols-3">

        {/* AI workspace */}
        <article className="rounded-2xl border border-white/[0.08] bg-[#111827]/70 p-6 xl:col-span-2">
          <div className="flex items-center justify-between">
            <div>
              <div className="flex items-center gap-2">
                <Bot size={19} className="text-violet-300" />

                <h2 className="font-semibold text-white">
                  AI workspace
                </h2>
              </div>

              <p className="mt-2 text-sm text-slate-500">
                Your intelligent business operations center.
              </p>
            </div>

            <span className="rounded-full border border-amber-400/15 bg-amber-400/10 px-3 py-1 text-xs text-amber-300">
              Setup required
            </span>
          </div>

          <div className="mt-7 rounded-xl border border-dashed border-white/10 bg-white/[0.02] px-5 py-10 text-center">
            <div className="mx-auto flex h-12 w-12 items-center justify-center rounded-2xl bg-violet-500/10 text-violet-300">
              <Activity size={23} />
            </div>

            <h3 className="mt-4 font-medium text-white">
              Your AI workspace is ready to grow
            </h3>

            <p className="mx-auto mt-2 max-w-sm text-sm leading-6 text-slate-500">
              Configure your first AI agent to start automating
              business operations.
            </p>
          </div>
        </article>

        {/* Recent organizations */}
        <article className="rounded-2xl border border-white/[0.08] bg-[#111827]/70 p-6">
          <div className="flex items-center gap-2">
            <Clock3 size={18} className="text-violet-300" />

            <h2 className="font-semibold text-white">
              Recent organizations
            </h2>
          </div>

          {isLoading ? (
            <p className="mt-7 text-sm text-slate-500">
              Loading organizations...
            </p>
          ) : overview?.recent_organizations.length ? (
            <div className="mt-7 space-y-5">
              {overview.recent_organizations.map((organization) => (
                <div key={organization.id} className="flex gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-xl bg-violet-500/10 text-violet-300">
                    <Building2 size={17} />
                  </div>

                  <div className="min-w-0">
                    <p className="truncate text-sm font-medium text-slate-200">
                      {organization.name}
                    </p>

                    <p className="mt-1 text-xs capitalize text-slate-500">
                      Role: {organization.role}
                    </p>

                    <p className="mt-2 text-[11px] text-slate-600">
                      Created {formatDate(organization.created_at)}
                    </p>
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div className="mt-7 rounded-xl border border-dashed border-white/10 px-4 py-8 text-center">
              <CheckCircle2
                size={22}
                className="mx-auto text-slate-500"
              />

              <p className="mt-3 text-sm text-slate-300">
                No organizations yet
              </p>

              <p className="mt-1 text-xs text-slate-500">
                Your organizations will appear here.
              </p>
            </div>
          )}
        </article>
      </section>
    </div>
  );
}