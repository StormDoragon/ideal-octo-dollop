"use client";

import { useMemo, useState } from "react";

const VERSION = "4.0.0";

type ChatMessage = {
  id: number;
  role: "user" | "agent";
  text: string;
};

type TaskItem = {
  id: string;
  title: string;
  status: "queued" | "running" | "done";
  progress: number;
};

type RunResult = {
  goal: string;
  status: string;
  next_goal: string;
  autonomous_status: string;
  reflection: string;
  reflection_score?: number;
};

type RunResponse = {
  result: RunResult;
};

const initialMessages: ChatMessage[] = [
  { id: 1, role: "agent", text: "Control room online. What should I run next?" },
  { id: 2, role: "user", text: "Search for the latest Python security updates." },
  { id: 3, role: "agent", text: "Queued. Dispatching web_search and updating memory store." },
];

const initialTasks: TaskItem[] = [
  { id: "T-101", title: "Plan execution sequence", status: "done", progress: 100 },
  { id: "T-102", title: "Run external web search", status: "running", progress: 66 },
  { id: "T-103", title: "Persist result in ChromaDB", status: "queued", progress: 15 },
];

const initialLogs = [
  "[11:18:02] strategist.plan(goal) -> 3 steps",
  "[11:18:03] executor.execute('search latest python updates')",
  "[11:18:03] tool.web_search -> 200 OK",
  "[11:18:04] critic.review(result) -> quality: acceptable",
  "[11:18:04] memory.store(step, result, feedback)",
];

const initialMemories = [
  { key: "search latest python updates", value: "Stored with id: c5a2...f19" },
  { key: "api layer run endpoint", value: "Stored with id: b8f4...a61" },
  { key: "tool routing pattern", value: "Stored with id: 7a1d...ee3" },
];

export default function HomePage() {
  const [messages, setMessages] = useState<ChatMessage[]>(initialMessages);
  const [taskItems, setTaskItems] = useState<TaskItem[]>(initialTasks);
  const [logItems, setLogItems] = useState<string[]>(initialLogs);
  const [memoryItems, setMemoryItems] = useState(initialMemories);
  const [personalApiKey, setPersonalApiKey] = useState("");
  const [input, setInput] = useState("");
  const [mode, setMode] = useState<"bounded" | "convergent" | "infinite">("bounded");
  const [viewer, setViewer] = useState<"logs" | "memory">("logs");
  const [isSending, setIsSending] = useState(false);
  const [errorMessage, setErrorMessage] = useState("");
  const [reflectionScore, setReflectionScore] = useState<number | null>(null);

  const completed = useMemo(() => taskItems.filter((task) => task.status === "done").length, [taskItems]);

  const appendLog = (line: string) => {
    const timestamp = new Date().toLocaleTimeString();
    setLogItems((prev) => [`[${timestamp}] ${line}`, ...prev]);
  };

  const sendMessage = async () => {
    const value = input.trim();
    if (!value || isSending) {
      return;
    }

    setErrorMessage("");
    setIsSending(true);

    const apiBaseUrl = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://127.0.0.1:8000";

    setMessages((prev) => [
      ...prev,
      { id: prev.length + 1, role: "user", text: value },
    ]);
    setInput("");

    setTaskItems([
      { id: "T-201", title: "Run primary goal", status: "running", progress: 40 },
      { id: "T-202", title: "Run autonomous follow-up goal", status: "queued", progress: 0 },
      { id: "T-203", title: "Run reflection loop", status: "queued", progress: 0 },
    ]);
    appendLog(`dispatch /run with goal: ${value}`);

    try {
      const response = await fetch(`${apiBaseUrl}/run`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ goal: value, api_key: personalApiKey || undefined, mode }),
      });

      if (!response.ok) {
        throw new Error(`API error ${response.status}`);
      }

      const data = (await response.json()) as RunResponse;
      const run = data.result;

      setTaskItems([
        { id: "T-201", title: `Primary: ${run.goal}`, status: "done", progress: 100 },
        { id: "T-202", title: `Autonomous: ${run.next_goal || "none"}`, status: "done", progress: 100 },
        { id: "T-203", title: "Reflection loop", status: "done", progress: 100 },
      ]);

      setMessages((prev) => [
        ...prev,
        {
          id: prev.length + 1,
          role: "agent",
          text:
            `Primary status: ${run.status}. ` +
            `Next goal: ${run.next_goal || "none"}. ` +
            `Autonomous status: ${run.autonomous_status}.`,
        },
        { id: prev.length + 2, role: "agent", text: `Reflection: ${run.reflection}` },
      ]);

      setMemoryItems((prev) => [
        { key: run.goal, value: `Primary status: ${run.status}` },
        { key: run.next_goal || "autonomous-goal", value: `Autonomous status: ${run.autonomous_status}` },
        { key: "reflection", value: run.reflection },
        ...prev,
      ]);

      appendLog(`primary status -> ${run.status}`);
      appendLog(`autonomous status -> ${run.autonomous_status}`);
      appendLog("reflection generated");

      // Derive a simple reflection quality score from the reflection length as a proxy
      const score = Math.min(100, Math.round((run.reflection.length / 500) * 100));
      setReflectionScore(score);
    } catch (error) {
      const message = error instanceof Error ? error.message : "Unknown error";
      setErrorMessage(message);
      setMessages((prev) => [
        ...prev,
        {
          id: prev.length + 1,
          role: "agent",
          text: `Run failed: ${message}. Confirm API server is running on port 8000.`,
        },
      ]);
      appendLog(`run failed -> ${message}`);
    } finally {
      setIsSending(false);
    }
  };

  return (
    <main className="mx-auto min-h-screen max-w-7xl px-4 py-6 md:px-8 md:py-10">
      <header className="reveal mb-6 rounded-3xl border border-slate/10 bg-white/75 p-5 shadow-card md:mb-8 md:p-7">
        <div className="flex items-center gap-3">
          <p className="font-[var(--font-ibm-plex-mono)] text-xs uppercase tracking-[0.25em] text-rust">
            Agent Orchestrator Frontend
          </p>
          <span className="rounded-full border border-rust/30 px-2 py-0.5 font-[var(--font-ibm-plex-mono)] text-xs text-rust">
            v{VERSION} π
          </span>
        </div>
        <h1 className="mt-2 text-2xl font-semibold leading-tight md:text-4xl">
          Chat, Tasks, and Memory in one control surface.
        </h1>
        {reflectionScore !== null && (
          <p className="mt-3 font-[var(--font-ibm-plex-mono)] text-xs text-slate/70">
            Last reflection quality:{" "}
            <span className={reflectionScore >= 90 ? "text-teal font-semibold" : "text-rust"}>
              {reflectionScore}%{reflectionScore >= 90 ? " π" : ""}
            </span>
          </p>
        )}
      </header>

      <section className="grid gap-5 md:grid-cols-2 xl:grid-cols-3">
        <article className="glass reveal rounded-3xl p-4 shadow-card md:p-5" style={{ animationDelay: "80ms" }}>
          <div className="mb-3 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Chat Interface</h2>
            <span className="rounded-full bg-teal/10 px-3 py-1 font-[var(--font-ibm-plex-mono)] text-xs text-teal">
              Live
            </span>
          </div>
          <div className="h-72 space-y-3 overflow-y-auto rounded-2xl bg-white/70 p-3 md:h-80">
            {messages.map((message) => (
              <div
                key={message.id}
                className={[
                  "max-w-[85%] rounded-2xl px-3 py-2 text-sm",
                  message.role === "user" ? "ml-auto bg-rust text-white" : "bg-slate text-white",
                ].join(" ")}
              >
                {message.text}
              </div>
            ))}
          </div>

          <div className="mt-3 flex gap-2">
            <input
              value={personalApiKey}
              onChange={(event) => setPersonalApiKey(event.target.value)}
              type="password"
              placeholder="Personal OpenAI API key"
              className="w-full rounded-xl border border-slate/20 bg-white px-3 py-2 text-sm outline-none ring-rust transition focus:ring-2"
            />
          </div>

          <div className="mt-2 flex gap-2">
            <select
              value={mode}
              onChange={(e) => setMode(e.target.value as typeof mode)}
              className="rounded-xl border border-slate/20 bg-white px-3 py-2 text-sm outline-none ring-rust transition focus:ring-2"
            >
              <option value="bounded">bounded</option>
              <option value="convergent">convergent</option>
              <option value="infinite">infinite</option>
            </select>
          </div>

          <div className="mt-2 flex gap-2">
            <input
              value={input}
              onChange={(event) => setInput(event.target.value)}
              onKeyDown={(event) => {
                if (event.key === "Enter") {
                  sendMessage();
                }
              }}
              placeholder="Send a goal..."
              className="w-full rounded-xl border border-slate/20 bg-white px-3 py-2 text-sm outline-none ring-rust transition focus:ring-2"
            />
            <button
              type="button"
              onClick={sendMessage}
              disabled={isSending}
              className="rounded-xl bg-rust px-4 py-2 text-sm font-medium text-white transition hover:bg-[#b94d20] disabled:cursor-not-allowed disabled:opacity-70"
            >
              {isSending ? (
                <span className="inline-flex items-center gap-1">
                  <span className="inline-block animate-spin">3.14…</span>
                </span>
              ) : "Send"}
            </button>
          </div>
          {errorMessage ? <p className="mt-2 text-xs text-rust">{errorMessage}</p> : null}
        </article>

        <article className="glass reveal rounded-3xl p-4 shadow-card md:p-5" style={{ animationDelay: "160ms" }}>
          <div className="mb-4 flex items-center justify-between">
            <h2 className="text-lg font-semibold">Task Dashboard</h2>
            <p className="font-[var(--font-ibm-plex-mono)] text-xs uppercase tracking-[0.18em] text-slate/70">
              {completed}/{taskItems.length} complete
            </p>
          </div>
          <div className="space-y-3">
            {taskItems.map((task) => (
              <div key={task.id} className="rounded-2xl bg-white/70 p-3">
                <div className="flex items-center justify-between">
                  <p className="font-medium">{task.title}</p>
                  <span className="font-[var(--font-ibm-plex-mono)] text-xs uppercase text-slate/70">
                    {task.status}
                  </span>
                </div>
                <p className="mt-1 font-[var(--font-ibm-plex-mono)] text-xs text-slate/80">{task.id}</p>
                <div className="mt-2 h-2 overflow-hidden rounded-full bg-slate/10">
                  <div
                    className="h-full rounded-full bg-gradient-to-r from-teal to-sky"
                    style={{ width: `${task.progress}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
        </article>

        <article className="glass reveal rounded-3xl p-4 shadow-card md:p-5 md:col-span-2 xl:col-span-1" style={{ animationDelay: "240ms" }}>
          <div className="mb-4 flex gap-2">
            <button
              type="button"
              onClick={() => setViewer("logs")}
              className={[
                "rounded-xl px-3 py-2 text-sm",
                viewer === "logs" ? "bg-slate text-white" : "bg-white text-slate",
              ].join(" ")}
            >
              Logs
            </button>
            <button
              type="button"
              onClick={() => setViewer("memory")}
              className={[
                "rounded-xl px-3 py-2 text-sm",
                viewer === "memory" ? "bg-slate text-white" : "bg-white text-slate",
              ].join(" ")}
            >
              Memory Viewer
            </button>
          </div>

          {viewer === "logs" ? (
            <div className="space-y-2 rounded-2xl bg-[#0f172a] p-3 font-[var(--font-ibm-plex-mono)] text-xs text-[#bae6fd]">
              {logItems.map((line, index) => (
                <p key={index}>{line}</p>
              ))}
            </div>
          ) : (
            <div className="space-y-2 rounded-2xl bg-white/75 p-3">
              {memoryItems.map((item) => (
                <div key={item.key} className="rounded-xl border border-slate/10 p-2">
                  <p className="text-sm font-medium">{item.key}</p>
                  <p className="mt-1 font-[var(--font-ibm-plex-mono)] text-xs text-slate/80">{item.value}</p>
                </div>
              ))}
            </div>
          )}
        </article>
      </section>

      <footer className="mt-8 text-center font-[var(--font-ibm-plex-mono)] text-xs text-slate/40">
        ideal-octo-dollop v{VERSION}
      </footer>
    </main>
  );
}
