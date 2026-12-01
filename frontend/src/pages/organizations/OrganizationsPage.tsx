import { useEffect, useState, type FormEvent } from "react";

import {
  Building2,
  Plus,
  Users,
  CalendarDays,
  RefreshCw,
  X,
  Search,
  ChevronDown,
  ChevronUp,
  Mail,
  Clock,
  CheckCircle2,
  XCircle,
  AlertCircle,
  Send,
  Ban,
} from "lucide-react";

import { useAuth } from "../../contexts/AuthContext";

import {
  getOrganizations,
  createOrganization,
  getOrganizationMembers,
  inviteOrganizationMember,
  getOrganizationInvitations,
  revokeOrganizationInvitation,
  updateOrganizationMemberRole,
  type Organization,
  type OrganizationMember,
  type OrganizationInvitation,
} from "../../services/organizationService";

// ==================================================
// DATE FORMATTER
// ==================================================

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

// ==================================================
// INVITATION STATUS STYLING
// ==================================================

function getInvitationStatusStyle(
  status: OrganizationInvitation["status"]
) {
  switch (status) {
    case "pending":
      return "border-amber-400/20 bg-amber-400/10 text-amber-300";

    case "accepted":
      return "border-emerald-400/20 bg-emerald-400/10 text-emerald-300";

    case "revoked":
      return "border-red-400/20 bg-red-400/10 text-red-300";

    case "expired":
      return "border-slate-400/20 bg-slate-400/10 text-slate-300";

    default:
      return "border-white/10 bg-white/5 text-slate-300";
  }
}

function getInvitationStatusIcon(
  status: OrganizationInvitation["status"]
) {
  switch (status) {
    case "pending":
      return <Clock size={13} />;

    case "accepted":
      return <CheckCircle2 size={13} />;

    case "revoked":
      return <XCircle size={13} />;

    case "expired":
      return <AlertCircle size={13} />;

    default:
      return null;
  }
}

// ==================================================
// ORGANIZATIONS PAGE
// ==================================================

export default function OrganizationsPage() {
  const { accessToken } = useAuth();

  // ------------------------------------------------
  // ORGANIZATION STATE
  // ------------------------------------------------

  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isCreating, setIsCreating] = useState(false);

  const [organizationName, setOrganizationName] = useState("");
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [searchTerm, setSearchTerm] = useState("");

  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  // ------------------------------------------------
  // MEMBER STATE
  // ------------------------------------------------

  const [selectedOrganizationId, setSelectedOrganizationId] =
    useState<number | null>(null);

  const [members, setMembers] = useState<OrganizationMember[]>([]);
  const [isLoadingMembers, setIsLoadingMembers] = useState(false);
  const [updatingMemberId, setUpdatingMemberId] = useState<number | null>(null);

  // ------------------------------------------------
  // INVITATION CREATION STATE
  // ------------------------------------------------

  const [invitationEmail, setInvitationEmail] = useState("");

  const [invitationRole, setInvitationRole] =
    useState<"admin" | "member">("member");

  const [isInviting, setIsInviting] = useState(false);

  const [invitationOrganizationId, setInvitationOrganizationId] =
    useState<number | null>(null);

  // ------------------------------------------------
  // INVITATION MANAGEMENT STATE
  // ------------------------------------------------

  const [
    selectedInvitationOrganizationId,
    setSelectedInvitationOrganizationId,
  ] = useState<number | null>(null);

  const [invitations, setInvitations] = useState<
    OrganizationInvitation[]
  >([]);

  const [isLoadingInvitations, setIsLoadingInvitations] =
    useState(false);

  const [invitationLoadError, setInvitationLoadError] = useState("");

  const [revokingInvitationId, setRevokingInvitationId] =
    useState<number | null>(null);

  // ==================================================
  // LOAD ORGANIZATIONS
  // ==================================================

  async function loadOrganizations() {
    if (!accessToken) {
      setError("Your session is unavailable. Please sign in again.");
      setIsLoading(false);
      return;
    }

    try {
      setIsLoading(true);
      setError("");

      const data = await getOrganizations(accessToken);

      setOrganizations(data);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to load organizations."
      );
    } finally {
      setIsLoading(false);
    }
  }

  useEffect(() => {
    void loadOrganizations();
  }, [accessToken]);

  // ==================================================
  // CREATE ORGANIZATION
  // ==================================================

  async function handleCreateOrganization(
    event: FormEvent<HTMLFormElement>
  ) {
    event.preventDefault();

    if (!accessToken) {
      setError("Please sign in again.");
      return;
    }

    const trimmedName = organizationName.trim();

    if (trimmedName.length < 2) {
      setError("Organization name must contain at least 2 characters.");
      return;
    }

    try {
      setIsCreating(true);
      setError("");
      setSuccess("");

      const createdOrganization = await createOrganization(
        trimmedName,
        accessToken
      );

      setOrganizations((current) => [
        createdOrganization,
        ...current,
      ]);

      setOrganizationName("");
      setShowCreateForm(false);

      setSuccess("Organization created successfully.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to create organization."
      );
    } finally {
      setIsCreating(false);
    }
  }

  // ==================================================
  // VIEW ORGANIZATION MEMBERS
  // ==================================================

  async function handleViewMembers(organizationId: number) {
    if (selectedOrganizationId === organizationId) {
      setSelectedOrganizationId(null);
      setMembers([]);
      return;
    }

    if (!accessToken) {
      setError("Please sign in again.");
      return;
    }

    try {
      setSelectedOrganizationId(organizationId);
      setMembers([]);
      setIsLoadingMembers(true);
      setError("");

      const data = await getOrganizationMembers(
        organizationId,
        accessToken
      );

      setMembers(data);
    } catch (err) {
      setSelectedOrganizationId(null);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to load organization members."
      );
    } finally {
      setIsLoadingMembers(false);
    }
  }

  // ==================================================
  // UPDATE ORGANIZATION MEMBER ROLE
  // ==================================================

  async function handleUpdateMemberRole(
    organizationId: number,
    userId: number,
    role: "admin" | "member"
  ) {
    if (!accessToken) {
      setError("Please sign in again.");
      return;
    }

    const organization = organizations.find(
      (item) => item.id === organizationId
    );

    if (organization?.role !== "owner") {
      setError("Only organization owners can update member roles.");
      return;
    }

    const targetMember = members.find(
      (member) => member.user_id === userId
    );

    if (!targetMember || targetMember.role === "owner") {
      setError("This member's role cannot be changed.");
      return;
    }

    if (targetMember.role === role) return;

    try {
      setUpdatingMemberId(userId);
      setError("");
      setSuccess("");

      await updateOrganizationMemberRole(
        organizationId,
        userId,
        role,
        accessToken
      );

      const updatedMembers = await getOrganizationMembers(
        organizationId,
        accessToken
      );

      setMembers(updatedMembers);
      setSuccess("Member role updated successfully.");
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to update member role."
      );
    } finally {
      setUpdatingMemberId(null);
    }
  }

  // ==================================================
  // LOAD ORGANIZATION INVITATIONS
  // ==================================================

  async function loadOrganizationInvitations(
    organizationId: number
  ) {
    if (!accessToken) {
      setInvitationLoadError("Please sign in again.");
      return;
    }

    try {
      setIsLoadingInvitations(true);
      setInvitationLoadError("");

      const data = await getOrganizationInvitations(
        organizationId,
        accessToken
      );

      setInvitations(data.invitations);
    } catch (err) {
      setInvitations([]);

      setInvitationLoadError(
        err instanceof Error
          ? err.message
          : "Unable to load invitations."
      );
    } finally {
      setIsLoadingInvitations(false);
    }
  }

  // ==================================================
  // VIEW INVITATION HISTORY
  // ==================================================

  async function handleViewInvitations(organizationId: number) {
    if (selectedInvitationOrganizationId === organizationId) {
      setSelectedInvitationOrganizationId(null);
      setInvitations([]);
      setInvitationLoadError("");
      return;
    }

    setSelectedInvitationOrganizationId(organizationId);
    setInvitations([]);

    await loadOrganizationInvitations(organizationId);
  }

  // ==================================================
  // INVITE ORGANIZATION MEMBER
  // ==================================================

  async function handleInviteMember(
    event: FormEvent<HTMLFormElement>,
    organizationId: number
  ) {
    event.preventDefault();

    if (!accessToken) {
      setError("Please sign in again.");
      return;
    }

    const email = invitationEmail.trim().toLowerCase();

    if (!email) {
      setError("Enter an email address.");
      return;
    }

    try {
      setIsInviting(true);
      setError("");
      setSuccess("");

      await inviteOrganizationMember(
        organizationId,
        email,
        invitationRole,
        accessToken
      );

      setInvitationEmail("");
      setInvitationRole("member");
      setInvitationOrganizationId(null);

      setSuccess(
        `Invitation record created for ${email}. Check its delivery status separately.`
      );

      if (selectedInvitationOrganizationId === organizationId) {
        await loadOrganizationInvitations(organizationId);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to create the invitation."
      );
    } finally {
      setIsInviting(false);
    }
  }

  // ==================================================
  // REVOKE ORGANIZATION INVITATION
  // ==================================================

  async function handleRevokeInvitation(
    organizationId: number,
    invitationId: number
  ) {
    if (!accessToken) {
      setError("Please sign in again.");
      return;
    }

    const confirmed = window.confirm(
      "Are you sure you want to revoke this invitation? The recipient will no longer be able to use it."
    );

    if (!confirmed) {
      return;
    }

    try {
      setRevokingInvitationId(invitationId);
      setError("");
      setSuccess("");

      await revokeOrganizationInvitation(
        organizationId,
        invitationId,
        accessToken
      );

      setSuccess("Invitation revoked successfully.");

      await loadOrganizationInvitations(organizationId);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to revoke invitation."
      );
    } finally {
      setRevokingInvitationId(null);
    }
  }

  // ==================================================
  // DERIVED DATA
  // ==================================================

  const filteredOrganizations = organizations.filter(
    (organization) =>
      organization.name
        .toLowerCase()
        .includes(searchTerm.toLowerCase())
  );

  const ownedOrganizations = organizations.filter(
    (organization) => organization.role === "owner"
  );

  const pendingInvitations = invitations.filter(
    (invitation) => invitation.status === "pending"
  ).length;

  // ==================================================
  // PAGE UI
  // ==================================================

  return (
    <div className="mx-auto max-w-[1600px] space-y-8">

      {/* PAGE HEADING */}

      <section className="flex flex-col justify-between gap-5 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <Building2 size={21} className="text-violet-400" />

            <h1 className="text-2xl font-semibold text-white">
              Organizations
            </h1>
          </div>

          <p className="mt-2 text-sm text-slate-400">
            Create and manage your business workspaces.
          </p>
        </div>

        <button
          type="button"
          onClick={() => {
            setShowCreateForm(true);
            setError("");
            setSuccess("");
          }}
          className="inline-flex items-center justify-center gap-2 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-500"
        >
          <Plus size={17} />
          Create organization
        </button>
      </section>

      {/* NOTIFICATIONS */}

      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-400/20 bg-red-400/10 p-4 text-sm text-red-300"
        >
          {error}
        </div>
      )}

      {success && (
        <div
          role="status"
          className="rounded-xl border border-emerald-400/20 bg-emerald-400/10 p-4 text-sm text-emerald-300"
        >
          {success}
        </div>
      )}

      {/* ORGANIZATION STATISTICS */}

      <section className="grid grid-cols-1 gap-4 sm:grid-cols-2">
        <article className="rounded-2xl border border-white/[0.08] bg-[#111827]/70 p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Total organizations
            </p>

            <Building2 size={20} className="text-violet-300" />
          </div>

          <p className="mt-5 text-3xl font-semibold text-white">
            {isLoading ? "..." : organizations.length}
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Workspaces you belong to
          </p>
        </article>

        <article className="rounded-2xl border border-white/[0.08] bg-[#111827]/70 p-5">
          <div className="flex items-center justify-between">
            <p className="text-sm text-slate-400">
              Owned organizations
            </p>

            <Users size={20} className="text-violet-300" />
          </div>

          <p className="mt-5 text-3xl font-semibold text-white">
            {isLoading ? "..." : ownedOrganizations.length}
          </p>

          <p className="mt-2 text-xs text-slate-500">
            Workspaces where you are the owner
          </p>
        </article>
      </section>

      {/* CREATE ORGANIZATION FORM */}

      {showCreateForm && (
        <section className="rounded-2xl border border-violet-400/20 bg-[#111827] p-6">
          <div className="mb-5 flex items-center justify-between">
            <h2 className="text-lg font-semibold text-white">
              Create a new organization
            </h2>

            <button
              type="button"
              onClick={() => {
                setShowCreateForm(false);
                setOrganizationName("");
              }}
              aria-label="Close form"
              className="rounded-lg p-2 text-slate-400 transition hover:bg-white/10 hover:text-white"
            >
              <X size={18} />
            </button>
          </div>

          <form onSubmit={handleCreateOrganization}>
            <label
              htmlFor="organization-name"
              className="mb-2 block text-sm font-medium text-slate-300"
            >
              Organization name
            </label>

            <div className="flex flex-col gap-3 sm:flex-row">
              <input
                id="organization-name"
                type="text"
                required
                minLength={2}
                maxLength={100}
                value={organizationName}
                onChange={(event) =>
                  setOrganizationName(event.target.value)
                }
                placeholder="Example: TechNova Solutions"
                className="min-w-0 flex-1 rounded-xl border border-white/10 bg-white/[0.03] px-4 py-3 text-sm text-white outline-none transition placeholder:text-slate-600 focus:border-violet-400/50"
              />

              <button
                type="submit"
                disabled={isCreating}
                className="rounded-xl bg-violet-600 px-6 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
              >
                {isCreating ? "Creating..." : "Create"}
              </button>
            </div>

            <p className="mt-3 text-xs text-slate-500">
              You will automatically become the owner of this organization.
            </p>
          </form>
        </section>
      )}

      {/* ORGANIZATION LIST */}

      <section className="rounded-2xl border border-white/[0.08] bg-[#111827]/70 p-5 sm:p-6">

        {/* LIST HEADER */}

        <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
          <div>
            <h2 className="text-lg font-semibold text-white">
              Your workspaces
            </h2>

            <p className="mt-1 text-sm text-slate-500">
              All organizations associated with your account.
            </p>
          </div>

          <div className="flex gap-2">
            <div className="flex items-center gap-2 rounded-xl border border-white/10 bg-white/[0.03] px-3">
              <Search size={16} className="text-slate-500" />

              <input
                type="search"
                value={searchTerm}
                onChange={(event) =>
                  setSearchTerm(event.target.value)
                }
                placeholder="Search organizations..."
                aria-label="Search organizations"
                className="w-full bg-transparent py-2.5 text-sm text-white outline-none placeholder:text-slate-600 sm:w-48"
              />
            </div>

            <button
              type="button"
              onClick={() => void loadOrganizations()}
              disabled={isLoading}
              title="Refresh organizations"
              aria-label="Refresh organizations"
              className="rounded-xl border border-white/10 bg-white/[0.03] p-3 text-slate-400 transition hover:bg-white/[0.07] hover:text-white disabled:opacity-50"
            >
              <RefreshCw
                size={17}
                className={isLoading ? "animate-spin" : ""}
              />
            </button>
          </div>
        </div>

        {/* ORGANIZATION LOADING */}

        {isLoading ? (
          <div className="py-16 text-center">
            <RefreshCw
              size={25}
              className="mx-auto animate-spin text-violet-400"
            />

            <p className="mt-4 text-sm text-slate-400">
              Loading your organizations...
            </p>
          </div>
        ) : filteredOrganizations.length > 0 ? (

          /* ORGANIZATION CARDS */

          <div className="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
            {filteredOrganizations.map((organization) => (
              <article
                key={organization.id}
                className="rounded-xl border border-white/[0.08] bg-white/[0.02] p-5 transition hover:border-violet-400/20 hover:bg-white/[0.04]"
              >

                {/* ORGANIZATION DETAILS */}

                <div className="flex items-start justify-between gap-3">
                  <div className="flex min-w-0 items-center gap-3">
                    <div className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl border border-violet-400/10 bg-violet-500/10 text-violet-300">
                      <Building2 size={21} />
                    </div>

                    <div className="min-w-0">
                      <h3 className="truncate font-semibold text-white">
                        {organization.name}
                      </h3>

                      <p className="mt-1 text-xs text-slate-500">
                        Organization #{organization.id}
                      </p>
                    </div>
                  </div>

                  <span className="shrink-0 rounded-full border border-violet-400/15 bg-violet-400/10 px-3 py-1 text-[11px] font-medium capitalize text-violet-300">
                    {organization.role}
                  </span>
                </div>

                <div className="mt-5 flex items-center gap-2 border-t border-white/[0.06] pt-4 text-xs text-slate-500">
                  <CalendarDays size={14} />
                  Created {formatDate(organization.created_at)}
                </div>

                {/* MEMBER MANAGEMENT */}

                <button
                  type="button"
                  onClick={() =>
                    void handleViewMembers(organization.id)
                  }
                  aria-expanded={
                    selectedOrganizationId === organization.id
                  }
                  className="mt-4 flex w-full items-center justify-between rounded-lg border border-white/[0.08] bg-white/[0.03] px-4 py-3 text-sm text-slate-300 transition hover:bg-white/[0.07] hover:text-white"
                >
                  <span className="flex items-center gap-2">
                    <Users size={16} className="text-violet-300" />
                    View members
                  </span>

                  {selectedOrganizationId === organization.id ? (
                    <ChevronUp size={17} />
                  ) : (
                    <ChevronDown size={17} />
                  )}
                </button>

                {selectedOrganizationId === organization.id && (
                  <div className="mt-4 border-t border-white/[0.06] pt-4">
                    <h4 className="mb-4 text-sm font-semibold text-white">
                      Organization members
                    </h4>

                    {isLoadingMembers ? (
                      <div className="flex items-center justify-center gap-2 py-6 text-sm text-slate-400">
                        <RefreshCw size={16} className="animate-spin" />
                        Loading members...
                      </div>
                    ) : members.length > 0 ? (
                      <div className="space-y-3">
                        {members.map((member) => (
                          <div
                            key={member.user_id}
                            className="flex items-center justify-between gap-3 rounded-lg bg-white/[0.03] p-3"
                          >
                            <div className="min-w-0">
                              <p className="truncate text-sm font-medium text-white">
                                {member.name}
                              </p>

                              <p className="mt-1 flex items-center gap-1.5 truncate text-xs text-slate-500">
                                <Mail size={12} />
                                {member.email}
                              </p>

                              <p className="mt-1 text-xs text-slate-600">
                                Joined {formatDate(member.joined_at)}
                              </p>
                            </div>

                            {organization.role === "owner" &&
                            member.role !== "owner" ? (
                              <div className="flex shrink-0 flex-col items-end gap-1">
                                <select
                                  value={member.role}
                                  disabled={updatingMemberId === member.user_id}
                                  onChange={(event) =>
                                    void handleUpdateMemberRole(
                                      organization.id,
                                      member.user_id,
                                      event.target.value as "admin" | "member"
                                    )
                                  }
                                  aria-label={`Change role for ${member.name}`}
                                  className="rounded-lg border border-violet-400/20 bg-slate-900 px-3 py-2 text-xs capitalize text-violet-300 outline-none transition focus:border-violet-400 disabled:cursor-not-allowed disabled:opacity-50"
                                >
                                  <option value="admin">Admin</option>
                                  <option value="member">Member</option>
                                </select>

                                {updatingMemberId === member.user_id && (
                                  <span className="text-[10px] text-slate-400">
                                    Updating...
                                  </span>
                                )}
                              </div>
                            ) : (
                              <span className="shrink-0 rounded-full border border-violet-400/15 bg-violet-400/10 px-3 py-1 text-xs capitalize text-violet-300">
                                {member.role}
                              </span>
                            )}
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="py-5 text-center text-sm text-slate-500">
                        No members found.
                      </p>
                    )}
                  </div>
                )}

                {/* OWNER-ONLY INVITATION FORM */}

                {organization.role === "owner" && (
                  <div className="mt-3">
                    <button
                      type="button"
                      onClick={() => {
                        setInvitationOrganizationId((current) =>
                          current === organization.id
                            ? null
                            : organization.id
                        );

                        setInvitationEmail("");
                        setInvitationRole("member");
                        setError("");
                        setSuccess("");
                      }}
                      aria-expanded={
                        invitationOrganizationId === organization.id
                      }
                      className="flex w-full items-center justify-center gap-2 rounded-lg border border-violet-400/20 bg-violet-500/10 px-4 py-3 text-sm font-medium text-violet-300 transition hover:bg-violet-500/15"
                    >
                      <Mail size={16} />
                      Invite teammate
                    </button>

                    {invitationOrganizationId === organization.id && (
                      <form
                        onSubmit={(event) =>
                          void handleInviteMember(
                            event,
                            organization.id
                          )
                        }
                        className="mt-3 space-y-3 rounded-xl border border-violet-400/15 bg-violet-500/[0.04] p-4"
                      >
                        <div>
                          <label
                            htmlFor={`invite-email-${organization.id}`}
                            className="mb-2 block text-sm font-medium text-slate-300"
                          >
                            Teammate email
                          </label>

                          <input
                            id={`invite-email-${organization.id}`}
                            type="email"
                            required
                            value={invitationEmail}
                            onChange={(event) =>
                              setInvitationEmail(event.target.value)
                            }
                            placeholder="teammate@example.com"
                            className="w-full rounded-lg border border-white/10 bg-white/[0.03] px-3 py-2.5 text-sm text-white outline-none placeholder:text-slate-600 focus:border-violet-400/50"
                          />
                        </div>

                        <div>
                          <label
                            htmlFor={`invite-role-${organization.id}`}
                            className="mb-2 block text-sm font-medium text-slate-300"
                          >
                            Organization role
                          </label>

                          <select
                            id={`invite-role-${organization.id}`}
                            value={invitationRole}
                            onChange={(event) =>
                              setInvitationRole(
                                event.target.value as "admin" | "member"
                              )
                            }
                            className="w-full rounded-lg border border-white/10 bg-[#111827] px-3 py-2.5 text-sm text-white outline-none focus:border-violet-400/50"
                          >
                            <option value="member">Member</option>
                            <option value="admin">Admin</option>
                          </select>
                        </div>

                        <button
                          type="submit"
                          disabled={isInviting}
                          className="flex w-full items-center justify-center gap-2 rounded-lg bg-violet-600 px-4 py-2.5 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-60"
                        >
                          <Send size={15} />

                          {isInviting
                            ? "Creating invitation..."
                            : "Create invitation"}
                        </button>

                        <p className="text-xs text-slate-500">
                          Email delivery depends on your configured email provider.
                          Invitation records are tracked separately.
                        </p>
                      </form>
                    )}
                  </div>
                )}

                {/* OWNER-ONLY INVITATION MANAGEMENT */}

                {organization.role === "owner" && (
                  <div className="mt-3">
                    <button
                      type="button"
                      onClick={() =>
                        void handleViewInvitations(organization.id)
                      }
                      aria-expanded={
                        selectedInvitationOrganizationId === organization.id
                      }
                      className="flex w-full items-center justify-between rounded-lg border border-white/[0.08] bg-white/[0.03] px-4 py-3 text-sm text-slate-300 transition hover:bg-white/[0.07] hover:text-white"
                    >
                      <span className="flex items-center gap-2">
                        <Mail size={16} className="text-violet-300" />
                        Manage invitations
                      </span>

                      {selectedInvitationOrganizationId === organization.id ? (
                        <ChevronUp size={17} />
                      ) : (
                        <ChevronDown size={17} />
                      )}
                    </button>

                    {selectedInvitationOrganizationId === organization.id && (
                      <div className="mt-4 rounded-xl border border-white/[0.08] bg-white/[0.02] p-4">

                        {/* INVITATION HISTORY HEADER */}

                        <div className="mb-4 flex items-center justify-between gap-3">
                          <div>
                            <h4 className="text-sm font-semibold text-white">
                              Invitation history
                            </h4>

                            <p className="mt-1 text-xs text-slate-500">
                              Track invitations sent from this workspace.
                            </p>
                          </div>

                          <button
                            type="button"
                            onClick={() =>
                              void loadOrganizationInvitations(
                                organization.id
                              )
                            }
                            disabled={isLoadingInvitations}
                            aria-label="Refresh invitations"
                            title="Refresh invitations"
                            className="rounded-lg border border-white/10 p-2 text-slate-400 transition hover:bg-white/10 hover:text-white disabled:opacity-50"
                          >
                            <RefreshCw
                              size={15}
                              className={
                                isLoadingInvitations
                                  ? "animate-spin"
                                  : ""
                              }
                            />
                          </button>
                        </div>

                        {/* PENDING INVITATION COUNT */}

                        {!isLoadingInvitations &&
                          !invitationLoadError && (
                            <div className="mb-4 rounded-lg border border-white/[0.06] bg-white/[0.03] p-3">
                              <div className="flex items-center justify-between">
                                <span className="text-xs text-slate-400">
                                  Pending invitations
                                </span>

                                <span className="text-lg font-semibold text-amber-300">
                                  {pendingInvitations}
                                </span>
                              </div>
                            </div>
                          )}

                        {/* INVITATION LOADING */}

                        {isLoadingInvitations ? (
                          <div className="flex items-center justify-center gap-2 py-8 text-sm text-slate-400">
                            <RefreshCw
                              size={17}
                              className="animate-spin"
                            />
                            Loading invitations...
                          </div>
                        ) : invitationLoadError ? (
                          <div
                            role="alert"
                            className="rounded-lg border border-red-400/20 bg-red-400/10 p-3 text-sm text-red-300"
                          >
                            {invitationLoadError}
                          </div>
                        ) : invitations.length > 0 ? (

                          /* INVITATION CARDS */

                          <div className="space-y-3">
                            {invitations.map((invitation) => (
                              <div
                                key={invitation.id}
                                className="rounded-lg border border-white/[0.06] bg-white/[0.03] p-3"
                              >

                                {/* INVITATION DETAILS */}

                                <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
                                  <div className="min-w-0">
                                    <p className="break-all text-sm font-medium text-white">
                                      {invitation.email}
                                    </p>

                                    <p className="mt-1 text-xs capitalize text-slate-500">
                                      Role: {invitation.role}
                                    </p>

                                    <p className="mt-1 text-[11px] text-slate-600">
                                      Invitation #{invitation.id}
                                    </p>
                                  </div>

                                  <span
                                    className={`inline-flex w-fit shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-1 text-xs capitalize ${getInvitationStatusStyle(
                                      invitation.status
                                    )}`}
                                  >
                                    {getInvitationStatusIcon(
                                      invitation.status
                                    )}

                                    {invitation.status}
                                  </span>
                                </div>

                                {/* INVITATION DATES */}

                                <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 border-t border-white/[0.06] pt-3 text-xs text-slate-500">
                                  <span>
                                    Expires:{" "}
                                    {formatDate(invitation.expires_at)}
                                  </span>

                                  {invitation.accepted_at && (
                                    <span>
                                      Accepted:{" "}
                                      {formatDate(invitation.accepted_at)}
                                    </span>
                                  )}

                                  {invitation.revoked_at && (
                                    <span>
                                      Revoked:{" "}
                                      {formatDate(invitation.revoked_at)}
                                    </span>
                                  )}
                                </div>

                                {/* REVOKE PENDING INVITATION */}

                                {invitation.status === "pending" && (
                                  <div className="mt-3 flex justify-end">
                                    <button
                                      type="button"
                                      onClick={() =>
                                        void handleRevokeInvitation(
                                          organization.id,
                                          invitation.id
                                        )
                                      }
                                      disabled={
                                        revokingInvitationId ===
                                        invitation.id
                                      }
                                      className="inline-flex items-center gap-2 rounded-lg border border-red-400/20 bg-red-400/10 px-3 py-2 text-xs font-medium text-red-300 transition hover:bg-red-400/20 disabled:cursor-not-allowed disabled:opacity-50"
                                    >
                                      {revokingInvitationId === invitation.id ? (
                                        <RefreshCw
                                          size={14}
                                          className="animate-spin"
                                        />
                                      ) : (
                                        <Ban size={14} />
                                      )}

                                      {revokingInvitationId === invitation.id
                                        ? "Revoking..."
                                        : "Revoke invitation"}
                                    </button>
                                  </div>
                                )}
                              </div>
                            ))}
                          </div>
                        ) : (

                          /* EMPTY INVITATION HISTORY */

                          <div className="py-8 text-center">
                            <Mail
                              size={24}
                              className="mx-auto text-slate-600"
                            />

                            <p className="mt-3 text-sm text-slate-400">
                              No invitations found.
                            </p>

                            <p className="mt-1 text-xs text-slate-600">
                              Invitations created for this organization will
                              appear here.
                            </p>
                          </div>
                        )}
                      </div>
                    )}
                  </div>
                )}
              </article>
            ))}
          </div>
        ) : (

          /* EMPTY ORGANIZATION LIST */

          <div className="py-16 text-center">
            <div className="mx-auto flex h-14 w-14 items-center justify-center rounded-2xl bg-violet-500/10 text-violet-300">
              <Building2 size={25} />
            </div>

            <h3 className="mt-5 font-semibold text-white">
              {searchTerm
                ? "No matching organizations"
                : "No organizations found"}
            </h3>

            <p className="mt-2 text-sm text-slate-500">
              {searchTerm
                ? "Try a different search term."
                : "Create your first organization to get started."}
            </p>
          </div>
        )}
      </section>
    </div>
  );
}
