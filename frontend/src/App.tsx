import { useState } from "react";
import Chat from "./components/Chat";
import Workspace from "./components/Workspace";

export type AgentEvent =
  | { type: "text"; content: string }
  | { type: "tool_call"; tool: string; input: Record<string, unknown> }
  | { type: "tool_result"; tool: string; result: Record<string, unknown>; duration_ms: number }
  | { type: "done"; manifest_path: string }
  | { type: "error"; message: string };

export default function App() {
  const [events, setEvents] = useState<AgentEvent[]>([]);
  const [isStreaming, setIsStreaming] = useState(false);
  const [countsPath, setCountsPath] = useState<string | null>(null);
  const [metaPath, setMetaPath] = useState<string | null>(null);

  const sendMessage = async (message: string) => {
    setEvents([]);
    setIsStreaming(true);

    const params = new URLSearchParams({ message });
    if (countsPath) params.set("file_path", countsPath);
    if (metaPath) params.set("metadata_path", metaPath);

    const API_BASE = import.meta.env.VITE_API_URL ?? "";
    const es = new EventSource(`${API_BASE}/chat?${params.toString()}`);

    es.onmessage = (e) => {
      try {
        const event = JSON.parse(e.data) as AgentEvent;
        setEvents((prev) => {
          // Merge consecutive text events
          if (event.type === "text" && prev.length > 0) {
            const last = prev[prev.length - 1];
            if (last.type === "text") {
              return [...prev.slice(0, -1), { type: "text", content: last.content + event.content }];
            }
          }
          return [...prev, event];
        });
        if (event.type === "done" || event.type === "error") {
          es.close();
          setIsStreaming(false);
        }
      } catch {
        // ignore parse errors
      }
    };

    es.onerror = () => {
      es.close();
      setIsStreaming(false);
    };
  };

  return (
    <div style={{ display: "flex", height: "100vh", gap: 0 }}>
      <Chat
        onSend={sendMessage}
        isStreaming={isStreaming}
        onCountsUploaded={setCountsPath}
        onMetaUploaded={setMetaPath}
        countsPath={countsPath}
        metaPath={metaPath}
      />
      <Workspace events={events} isStreaming={isStreaming} />
    </div>
  );
}
