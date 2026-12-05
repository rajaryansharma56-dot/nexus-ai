import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { vscDarkPlus } from "react-syntax-highlighter/dist/esm/styles/prism";
import { useEffect, useState } from "react";
import {
  Bot,
  MessageSquare,
  Plus,
  Send,
  RefreshCw,
  Building2,
  Sparkles,
  Pencil,
  Trash2,
} from "lucide-react";

import { useAuth } from "../../contexts/AuthContext";
import {
  getOrganizations,
  type Organization,
} from "../../services/organizationService";

import {
  getAIConversations,
  createAIConversation,
  getAIMessages,
  sendAIMessage,
  renameAIConversation,
  deleteAIConversation,
  type AIConversation,
  type AIMessage,
} from "../../services/aiService";

export default function AIAssistantPage() {
  const { accessToken } = useAuth();

  const [organizations, setOrganizations] = useState<Organization[]>([]);
  const [organizationId, setOrganizationId] = useState("");

  const [conversations, setConversations] = useState<AIConversation[]>([]);
  const [conversationId, setConversationId] = useState("");

  const [messages, setMessages] = useState<AIMessage[]>([]);
  const [messageInput, setMessageInput] = useState("");

  const [isLoadingOrganizations, setIsLoadingOrganizations] = useState(true);
  const [isLoadingConversations, setIsLoadingConversations] = useState(false);
  const [isLoadingMessages, setIsLoadingMessages] = useState(false);
  const [isSending, setIsSending] = useState(false);
  const [isCreating, setIsCreating] = useState(false);

  const [error, setError] = useState("");

  // LOAD ORGANIZATIONS
  useEffect(() => {
    if (!accessToken) return;

    async function loadOrganizations() {
      try {
        setIsLoadingOrganizations(true);
        setError("");

        const data = await getOrganizations(accessToken!);

        setOrganizations(data);

        if (data.length > 0) {
          setOrganizationId(String(data[0].id));
        }
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load organizations."
        );
      } finally {
        setIsLoadingOrganizations(false);
      }
    }

    void loadOrganizations();
  }, [accessToken]);

  // LOAD CONVERSATIONS WHEN ORGANIZATION CHANGES
  useEffect(() => {
    if (!accessToken || !organizationId) {
      setConversations([]);
      setConversationId("");
      setMessages([]);
      return;
    }

    async function loadConversations() {
      try {
        setIsLoadingConversations(true);
        setError("");
        setMessages([]);
        setConversationId("");

        const data = await getAIConversations(
          Number(organizationId),
          accessToken!
        );

        setConversations(data);

        if (data.length > 0) {
          setConversationId(String(data[0].id));
        }
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load conversations."
        );
      } finally {
        setIsLoadingConversations(false);
      }
    }

    void loadConversations();
  }, [organizationId, accessToken]);

  // LOAD SELECTED CONVERSATION MESSAGES
  useEffect(() => {
    if (!accessToken || !conversationId) {
      setMessages([]);
      return;
    }

    async function loadMessages() {
      try {
        setIsLoadingMessages(true);
        setError("");

        const data = await getAIMessages(
          Number(conversationId),
          accessToken!
        );

        setMessages(data);
      } catch (err) {
        setError(
          err instanceof Error
            ? err.message
            : "Unable to load messages."
        );
      } finally {
        setIsLoadingMessages(false);
      }
    }

    void loadMessages();
  }, [conversationId, accessToken]);

  // CREATE CONVERSATION
  async function handleCreateConversation() {
    if (!accessToken || !organizationId) return;

    try {
      setIsCreating(true);
      setError("");

      const conversation = await createAIConversation(
        Number(organizationId),
        accessToken
      );

      setConversations((current) => [conversation, ...current]);
      setConversationId(String(conversation.id));
      setMessages([]);
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to create a conversation."
      );
    } finally {
      setIsCreating(false);
    }
  }

  // RENAME CONVERSATION
  async function handleRenameConversation(conversation: AIConversation) {
    if (!accessToken) return;

    const newTitle = window.prompt(
      "Enter a new conversation title:",
      conversation.title
    );

    if (newTitle === null) return;

    const title = newTitle.trim();

    if (!title) {
      setError("Conversation title cannot be empty.");
      return;
    }

    try {
      setError("");

      const updated = await renameAIConversation(
        conversation.id,
        title,
        accessToken
      );

      setConversations((current) =>
        current.map((item) =>
          item.id === conversation.id
            ? { ...item, ...updated }
            : item
        )
      );
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to rename conversation."
      );
    }
  }
  // DELETE CONVERSATION
  async function handleDeleteConversation(conversation: AIConversation) {
    if (!accessToken) return;

    const confirmed = window.confirm(
      `Delete "${conversation.title}"? This action cannot be undone.`
    );

    if (!confirmed) return;

    try {
      setError("");

      await deleteAIConversation(conversation.id, accessToken);

      const remaining = conversations.filter(
        (item) => item.id !== conversation.id
      );

      setConversations(remaining);

      if (conversationId === String(conversation.id)) {
        setConversationId(
          remaining.length > 0 ? String(remaining[0].id) : ""
        );
        setMessages([]);
      }
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : "Unable to delete conversation."
      );
    }
  }
  // SEND MESSAGE
  async function handleSendMessage(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();

    const content = messageInput.trim();

    if (!content || !accessToken || !conversationId || isSending) {
      return;
    }

    try {
      setIsSending(true);
      setError("");
      setMessageInput("");

      const response = await sendAIMessage(
        Number(conversationId),
        content,
        accessToken
      );

      setMessages((current) => [
        ...current,
        response.user_message,
        response.assistant_message,
      ]);

      setConversations((current) =>
        current.map((conversation) =>
          conversation.id === Number(conversationId)
            ? {
                ...conversation,
                title: response.title,
                updated_at: response.updated_at,
              }
            : conversation
        )
      );
    } catch (err) {
      setMessageInput(content);

      setError(
        err instanceof Error
          ? err.message
          : "Unable to send your message."
      );
    } finally {
      setIsSending(false);
    }
  }

  return (
    <div className="mx-auto flex h-[calc(100vh-150px)] max-w-[1600px] flex-col gap-5">

      {/* PAGE HEADER */}
      <section className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <div className="flex items-center gap-2">
            <Sparkles size={21} className="text-violet-400" />
            <h1 className="text-2xl font-semibold text-white">
              AI Workspace Assistant
            </h1>
          </div>

          <p className="mt-2 text-sm text-slate-400">
            Your intelligent assistant for workspace operations and business insights.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-xl border border-emerald-400/15 bg-emerald-400/5 px-4 py-2">
          <span className="h-2 w-2 rounded-full bg-emerald-400" />
          <span className="text-xs font-medium text-emerald-300">
            AI Workspace
          </span>
        </div>
      </section>

      {/* ERROR */}
      {error && (
        <div
          role="alert"
          className="rounded-xl border border-red-400/20 bg-red-400/10 p-3 text-sm text-red-300"
        >
          {error}
        </div>
      )}

      {/* MAIN ASSISTANT AREA */}
      <section className="flex min-h-0 flex-1 overflow-hidden rounded-2xl border border-white/[0.08] bg-[#111827]/80">

        {/* SIDEBAR */}
        <aside className="flex w-64 shrink-0 flex-col border-r border-white/[0.08] bg-[#0d1424] sm:w-72">

          <div className="border-b border-white/[0.08] p-4">
            <label className="mb-2 flex items-center gap-2 text-xs font-medium text-slate-400">
              <Building2 size={14} />
              WORKSPACE
            </label>

            <select
              value={organizationId}
              onChange={(event) => setOrganizationId(event.target.value)}
              disabled={isLoadingOrganizations || organizations.length === 0}
              className="w-full rounded-lg border border-white/10 bg-[#111827] px-3 py-3 text-sm text-white outline-none focus:border-violet-400/50 disabled:opacity-50"
            >
              {isLoadingOrganizations ? (
                <option value="">Loading workspaces...</option>
              ) : organizations.length === 0 ? (
                <option value="">No workspaces available</option>
              ) : (
                organizations.map((organization) => (
                  <option
                    key={organization.id}
                    value={String(organization.id)}
                  >
                    {organization.name}
                  </option>
                ))
              )}
            </select>
          </div>

          <div className="p-4">
            <button
              type="button"
              onClick={() => void handleCreateConversation()}
              disabled={!organizationId || isCreating}
              className="flex w-full items-center justify-center gap-2 rounded-xl bg-violet-600 px-4 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-50"
            >
              {isCreating ? (
                <RefreshCw size={16} className="animate-spin" />
              ) : (
                <Plus size={17} />
              )}

              New conversation
            </button>
          </div>

          <div className="min-h-0 flex-1 overflow-y-auto px-3 pb-4">
            <p className="px-2 pb-3 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
              Recent conversations
            </p>

            {isLoadingConversations ? (
              <div className="flex items-center justify-center gap-2 py-8 text-xs text-slate-400">
                <RefreshCw size={14} className="animate-spin" />
                Loading...
              </div>
            ) : conversations.length > 0 ? (
              <div className="space-y-1">
                {conversations.map((conversation) => (
                  <div
                    key={conversation.id}
                    className={`flex items-center gap-1 rounded-lg ${
                      conversationId === String(conversation.id)
                        ? "bg-violet-500/15"
                        : "hover:bg-white/[0.05]"
                    }`}
                  >
                    <button
                      type="button"
                      onClick={() => setConversationId(String(conversation.id))}
                      className={`flex min-w-0 flex-1 items-center gap-3 rounded-lg px-3 py-3 text-left text-sm transition ${
                        conversationId === String(conversation.id)
                          ? "text-violet-200"
                          : "text-slate-400 hover:text-white"
                      }`}
                    >
                      <MessageSquare size={15} className="shrink-0" />
                      <span className="truncate">
                        {conversation.title || "New conversation"}
                      </span>
                    </button>

                    <button
                      type="button"
                      onClick={() => void handleRenameConversation(conversation)}
                      aria-label="Rename conversation"
                      title="Rename conversation"
                      className="mr-2 rounded-md p-2 text-slate-500 transition hover:bg-white/10 hover:text-violet-300"
                    >
                      <Pencil size={14} />
                    </button>

                    <button
                      type="button"
                      onClick={() => void handleDeleteConversation(conversation)}
                      aria-label="Delete conversation"
                      title="Delete conversation"
                      className="mr-2 rounded-md p-2 text-slate-500 transition hover:bg-red-500/10 hover:text-red-400"
                    >
                      <Trash2 size={14} />
                    </button>
                  </div>
                ))}
              </div>
            ) : (
              <p className="px-2 py-6 text-center text-xs text-slate-500">
                No conversations yet.
              </p>
            )}
          </div>

          <div className="border-t border-white/[0.08] p-4">
            <div className="flex items-center gap-2 text-xs text-slate-500">
              <Bot size={16} className="text-violet-400" />
              NEXUS AI Assistant
            </div>
          </div>
        </aside>

        {/* CHAT AREA */}
        <div className="flex min-w-0 flex-1 flex-col">

          {/* CHAT HEADER */}
          <div className="flex items-center gap-3 border-b border-white/[0.08] px-5 py-4">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-500/10 text-violet-300">
              <Bot size={19} />
            </div>

            <div>
              <h2 className="text-sm font-semibold text-white">
                NEXUS AI
              </h2>
              <p className="text-xs text-slate-500">
                Workspace intelligence
              </p>
            </div>
          </div>

          {/* MESSAGES */}
          <div className="min-h-0 flex-1 space-y-5 overflow-y-auto p-5 sm:p-7">

            {!conversationId && !isLoadingConversations && (
              <div className="flex h-full flex-col items-center justify-center text-center">
                <div className="flex h-16 w-16 items-center justify-center rounded-2xl border border-violet-400/15 bg-violet-500/10 text-violet-300">
                  <Sparkles size={29} />
                </div>

                <h3 className="mt-5 text-lg font-semibold text-white">
                  Welcome to NEXUS AI
                </h3>

                <p className="mt-2 max-w-sm text-sm text-slate-400">
                  Create a conversation and start exploring your workspace with AI.
                </p>

                <button
                  type="button"
                  onClick={() => void handleCreateConversation()}
                  disabled={!organizationId || isCreating}
                  className="mt-5 rounded-xl bg-violet-600 px-5 py-3 text-sm font-semibold text-white transition hover:bg-violet-500 disabled:opacity-50"
                >
                  Start a conversation
                </button>
              </div>
            )}

            {isLoadingMessages && (
              <div className="flex items-center justify-center gap-2 py-8 text-sm text-slate-400">
                <RefreshCw size={16} className="animate-spin" />
                Loading conversation...
              </div>
            )}

            {!isLoadingMessages &&
              messages.map((message) => (
                <div
                  key={message.id}
                  className={`flex ${
                    message.role === "user" ? "justify-end" : "justify-start"
                  }`}
                >
                  <div
                    className={`max-w-[85%] rounded-2xl px-4 py-3 ${
                      message.role === "user"
                        ? "bg-violet-600 text-white"
                        : "border border-white/[0.08] bg-[#1a2438] text-slate-200"
                    }`}
                  >
                    {message.role === "assistant" && (
                      <div className="mb-2 flex items-center gap-2 text-xs font-semibold text-violet-300">
                        <Bot size={14} />
                        NEXUS AI
                      </div>
                    )}

                    {message.role === "assistant" ? (
  <div className="prose prose-invert prose-sm max-w-none break-words prose-headings:text-white prose-p:text-slate-200 prose-strong:text-white prose-li:text-slate-200 prose-code:text-violet-300 prose-pre:bg-[#0b1220] prose-pre:border prose-pre:border-white/10 prose-a:text-violet-400 prose-blockquote:border-violet-500 prose-th:text-white prose-td:text-slate-300">
    <ReactMarkdown
      remarkPlugins={[remarkGfm]}
      components={{
        code({ className, children, ...props }) {
          const match = /language-([\w-]+)/.exec(className || "");

          return match ? (
            <SyntaxHighlighter
              style={vscDarkPlus}
              language={match[1]}
              PreTag="div"
              customStyle={{
                margin: "0.75rem 0",
                padding: "1rem",
                borderRadius: "0.75rem",
                background: "#0b1220",
                fontSize: "0.85rem",
              }}
            >
              {String(children).replace(/\n$/, "")}
            </SyntaxHighlighter>
          ) : (
            <code className={className} {...props}>
              {children}
            </code>
          );
        },
      }}
    >
      {message.content}
    </ReactMarkdown>
  </div>
) : (
  <p className="whitespace-pre-wrap break-words text-sm leading-7">
    {message.content}
  </p>
)}
                  </div>
                </div>
              ))}

            {isSending && (
              <div className="flex justify-start">
                <div className="rounded-xl border border-white/[0.08] bg-[#1a2438] px-4 py-3 text-sm text-slate-400">
                  NEXUS AI is thinking...
                </div>
              </div>
            )}
          </div>

          {/* MESSAGE INPUT */}
          <div className="border-t border-white/[0.08] p-4 sm:p-5">
            <form
              onSubmit={handleSendMessage}
              className="flex items-end gap-3 rounded-xl border border-white/10 bg-white/[0.03] p-2 focus-within:border-violet-400/40"
            >
              <textarea
                value={messageInput}
                onChange={(event) => setMessageInput(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === "Enter" && !event.shiftKey) {
                    event.preventDefault();
                    event.currentTarget.form?.requestSubmit();
                  }
                }}
                placeholder={
                  conversationId
                    ? "Ask NEXUS AI anything about your workspace..."
                    : "Create a conversation to start messaging..."
                }
                disabled={!conversationId || isSending}
                rows={2}
                className="max-h-32 min-h-[48px] min-w-0 flex-1 resize-none bg-transparent px-3 py-3 text-sm text-white outline-none placeholder:text-slate-500 disabled:cursor-not-allowed"
              />

              <button
                type="submit"
                disabled={!conversationId || !messageInput.trim() || isSending}
                aria-label="Send message"
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-xl bg-violet-600 text-white transition hover:bg-violet-500 disabled:cursor-not-allowed disabled:opacity-40"
              >
                {isSending ? (
                  <RefreshCw size={17} className="animate-spin" />
                ) : (
                  <Send size={17} />
                )}
              </button>
            </form>

            <p className="mt-2 text-center text-[11px] text-slate-600">
              NEXUS AI can make mistakes. Verify important information.
            </p>
          </div>
        </div>
      </section>
    </div>
  );
}
