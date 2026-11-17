import {
  Search,
  Bell,
  ChevronDown,
  Command,
} from "lucide-react";

interface TopbarProps {
  title: string;
  description?: string;
}

export default function Topbar({
  title,
  description,
}: TopbarProps) {
  return (
    <header className="sticky top-0 z-30 flex min-h-20 items-center justify-between border-b border-white/[0.08] bg-[#0b1020]/90 px-5 backdrop-blur-xl sm:px-8">
      {/* Page identity */}
      <div>
        <h2 className="text-xl font-semibold tracking-tight text-white">
          {title}
        </h2>

        {description && (
          <p className="mt-1 text-xs text-slate-500">
            {description}
          </p>
        )}
      </div>

      {/* Actions */}
      <div className="flex items-center gap-3">
        {/* Search */}
        <div className="hidden items-center gap-2 rounded-xl border border-white/[0.08] bg-white/[0.03] px-3 py-2.5 md:flex">
          <Search size={16} className="text-slate-500" />

          <input
            type="search"
            placeholder="Search workspace..."
            className="w-40 bg-transparent text-sm text-white outline-none placeholder:text-slate-500 lg:w-52"
            aria-label="Search workspace"
          />

          <span className="flex items-center gap-1 rounded-md border border-white/10 px-1.5 py-1 text-[10px] text-slate-500">
            <Command size={11} />
            K
          </span>
        </div>

        {/* Notifications */}
        <button
          type="button"
          aria-label="Notifications"
          className="relative rounded-xl border border-white/[0.08] bg-white/[0.03] p-2.5 text-slate-400 transition hover:bg-white/[0.07] hover:text-white"
        >
          <Bell size={18} />

          <span className="absolute right-2 top-2 h-1.5 w-1.5 rounded-full bg-violet-400" />
        </button>

        {/* Profile */}
        <button
          type="button"
          className="flex items-center gap-2 rounded-xl p-1.5 transition hover:bg-white/[0.05]"
          aria-label="User profile menu"
        >
          <div className="flex h-9 w-9 items-center justify-center rounded-full border border-violet-400/20 bg-violet-500/15 text-xs font-semibold text-violet-300">
            RA
          </div>

          <div className="hidden text-left sm:block">
            <p className="text-xs font-medium text-white">
              Raj Aryan Sharma
            </p>
            <p className="mt-0.5 text-[10px] text-slate-500">
              Workspace Owner
            </p>
          </div>

          <ChevronDown
            size={15}
            className="hidden text-slate-500 sm:block"
          />
        </button>
      </div>
    </header>
  );
}