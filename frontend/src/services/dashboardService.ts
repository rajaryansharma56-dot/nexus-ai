const API_BASE_URL = "http://127.0.0.1:8000";

export interface DashboardOverview {
  user: {
    id: number;
    name: string;
    email: string;
  };

  statistics: {
    total_organizations: number;
    total_members: number;
    pending_invitations: number;
  };

  recent_organizations: {
    id: number;
    name: string;
    role: string;
    created_at: string | null;
  }[];

  generated_at: string;
}

export async function getDashboardOverview(
  accessToken: string
): Promise<DashboardOverview> {
  const response = await fetch(
    `${API_BASE_URL}/dashboard/overview`,
    {
      method: "GET",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
    }
  );

  if (!response.ok) {
    throw new Error(
      `Dashboard request failed: ${response.status}`
    );
  }

  return response.json();
}