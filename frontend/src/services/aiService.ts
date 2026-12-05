const API_BASE_URL = "http://127.0.0.1:8000";

export interface AIConversation {
  id: number;
  title: string;
  organization_id: number;
  created_at: string;
  updated_at: string;
}

export interface AIMessage {
  id: number;
  role: "user" | "assistant";
  content: string;
  created_at: string;
}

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
    // Keep default error message.
  }

  throw new Error(message);
}

export async function getAIConversations(
  organizationId: number,
  accessToken: string
): Promise<AIConversation[]> {
  const response = await fetch(
    `${API_BASE_URL}/ai/conversations?organization_id=${organizationId}`,
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  if (!response.ok) await handleApiError(response);

  return response.json();
}

export async function createAIConversation(
  organizationId: number,
  accessToken: string
): Promise<AIConversation> {
  const response = await fetch(`${API_BASE_URL}/ai/conversations`, {
    method: "POST",
    headers: {
      Authorization: `Bearer ${accessToken}`,
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      organization_id: organizationId,
      title: "New conversation",
    }),
  });

  if (!response.ok) await handleApiError(response);

  return response.json();
}

export async function getAIMessages(
  conversationId: number,
  accessToken: string
): Promise<AIMessage[]> {
  const response = await fetch(
    `${API_BASE_URL}/ai/conversations/${conversationId}/messages`,
    {
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  if (!response.ok) await handleApiError(response);

  return response.json();
}

export async function sendAIMessage(
  conversationId: number,
  content: string,
  accessToken: string
) {
  const response = await fetch(
    `${API_BASE_URL}/ai/conversations/${conversationId}/messages`,
    {
      method: "POST",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ content }),
    }
  );

  if (!response.ok) await handleApiError(response);

  return response.json();
}

export async function renameAIConversation(
  conversationId: number,
  title: string,
  accessToken: string
) {
  const response = await fetch(
    `${API_BASE_URL}/ai/conversations/${conversationId}`,
    {
      method: "PATCH",
      headers: {
        Authorization: `Bearer ${accessToken}`,
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ title }),
    }
  );

  if (!response.ok) await handleApiError(response);

  return response.json();
}

export async function deleteAIConversation(
  conversationId: number,
  accessToken: string
): Promise<void> {
  const response = await fetch(
    `${API_BASE_URL}/ai/conversations/${conversationId}`,
    {
      method: "DELETE",
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
    }
  );

  if (!response.ok) await handleApiError(response);
}
