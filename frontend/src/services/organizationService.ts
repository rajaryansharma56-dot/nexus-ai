
const API_BASE_URL = "http://127.0.0.1:8000";

// Organization data returned by FastAPI.
export interface Organization {
  id: number;
  name: string;
  created_at: string | null;
  role: string;
}

// Organization member data returned by FastAPI.
export interface OrganizationMember {
  user_id: number;
  name: string;
  email: string;
  role: string;
  joined_at: string | null;
}

// Handle errors returned by the backend.
async function handleApiError(response: Response): Promise<never> {
  let message = `Request failed (${response.status}).`;

  try {
    const data = await response.json();

    if (typeof data.detail === "string") {
      message = data.detail;
    } else if (data.detail) {
      message = JSON.stringify(data.detail);
    }
  } catch {
    // Keep the default error message.
  }

  throw new Error(message);
}

// Fetch organizations belonging to the logged-in user.
export async function getOrganizations(
  accessToken: string
): Promise<Organization[]> {
  const response = await fetch(`${API_BASE_URL}/organizations`, {
    method: "GET",
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
  });

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json() as Promise<Organization[]>;
}

// Create a new organization.
export async function createOrganization(
  name: string,
  accessToken: string
): Promise<Organization> {
  const response = await fetch(`${API_BASE_URL}/organizations`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({ name }),
  });

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json() as Promise<Organization>;
}

// Fetch members of a specific organization.
export async function getOrganizationMembers(
  organizationId: number,
  accessToken: string
): Promise<OrganizationMember[]> {
  const response = await fetch(
    `${API_BASE_URL}/organizations/${organizationId}/members`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json() as Promise<OrganizationMember[]>;
}
// Send an invitation to join an organization.
export async function inviteOrganizationMember(
  organizationId: number,
  email: string,
  role: string,
  accessToken: string
): Promise<{ message: string; invitation_id: number }> {
  const response = await fetch(
    `${API_BASE_URL}/organizations/${organizationId}/invitations`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ email, role }),
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}
export interface OrganizationInvitation {
  id: number;
  organization_id: number;
  email: string;
  role: string;
  expires_at: string;
  accepted_at: string | null;
  revoked_at: string | null;
  status: "pending" | "accepted" | "revoked" | "expired";
}

export interface OrganizationInvitationsResponse {
  organization_id: number;
  total_invitations: number;
  invitations: OrganizationInvitation[];
}
// Fetch invitations for an organization.
export async function getOrganizationInvitations(
  organizationId: number,
  accessToken: string
): Promise<OrganizationInvitationsResponse> {
  const response = await fetch(
    `${API_BASE_URL}/organizations/${organizationId}/invitations`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}
// Revoke a pending organization invitation.
export async function revokeOrganizationInvitation(
  organizationId: number,
  invitationId: number,
  accessToken: string
): Promise<{
  message: string;
  invitation_id: number;
  organization_id: number;
  email: string;
  status: string;
  revoked_at: string;
}> {
  const response = await fetch(
    `${API_BASE_URL}/organizations/${organizationId}/invitations/${invitationId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}
 // Update an organization member's role.
export async function updateOrganizationMemberRole(
  organizationId: number,
  userId: number,
  role: "admin" | "member",
  accessToken: string
): Promise<{ message: string; user_id: number; role: string }> {
  const response = await fetch(
    `${API_BASE_URL}/organizations/${organizationId}/members/${userId}/role`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ role }),
    }
  );

  if (!response.ok) {
    await handleApiError(response);
  }

  return response.json();
}
