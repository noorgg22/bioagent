import { useRef, useState } from "react";

interface ChatProps {
  onSend: (message: string) => void;
  isStreaming: boolean;
  onCountsUploaded: (path: string) => void;
  onMetaUploaded: (path: string) => void;
  countsPath: string | null;
  metaPath: string | null;
}

const ACCENT = "#a3e635";
const BG = "#161b27";
const BORDER = "rgba(255,255,255,0.08)";

export default function Chat({
  onSend,
  isStreaming,
  onCountsUploaded,
  onMetaUploaded,
  countsPath,
  metaPath,
}: ChatProps) {
  const [input, setInput] = useState("");
  const [uploadStatus, setUploadStatus] = useState<string | null>(null);
  const countsRef = useRef<HTMLInputElement>(null);
  const metaRef = useRef<HTMLInputElement>(null);

  const uploadFile = async (file: File, onSuccess: (path: string) => void, label: string) => {
    const API_BASE = import.meta.env.VITE_API_URL ?? "";
    setUploadStatus(`Uploading ${label}…`);
    try {
      const form = new FormData();
      form.append("file", file);
      const res = await fetch(`${API_BASE}/upload`, { method: "POST", body: form });
      if (!res.ok) throw new Error(`Server error ${res.status}`);
      const data = await res.json();
      onSuccess(data.path);
      setUploadStatus(null);
    } catch (err) {
      setUploadStatus(`Upload failed: ${err instanceof Error ? err.message : "unknown error"}`);
      setTimeout(() => setUploadStatus(null), 4000);
    }
  };

  const handleSend = () => {
    if (!input.trim() || isStreaming) return;
    onSend(input.trim());
    setInput("");
  };

  const fileName = (path: string | null) => path ? path.split("/").pop() ?? "" : null;

  return (
    <div style={{
      width: "35%",
      minWidth: 320,
      display: "flex",
      flexDirection: "column",
      background: BG,
      borderRight: `1px solid ${BORDER}`,
    }}>
      {/* Header */}
      <div style={{ padding: "20px 20px 12px", borderBottom: `1px solid ${BORDER}` }}>
        <div style={{ fontSize: 18, fontWeight: 700, color: ACCENT, letterSpacing: "-0.5px" }}>
          🧬 BioAgent
        </div>
        <div style={{ fontSize: 12, color: "#64748b", marginTop: 2 }}>
          Agentic bioinformatics workbench
        </div>
      </div>

      {/* File uploads */}
      <div style={{ padding: "12px 16px", borderBottom: `1px solid ${BORDER}`, display: "flex", flexDirection: "column", gap: 8 }}>
        <div style={{ fontSize: 11, color: "#64748b", fontWeight: 600, textTransform: "uppercase", letterSpacing: "0.5px" }}>
          Upload Data
        </div>
        <UploadButton
          label="Counts matrix (CSV)"
          fileName={fileName(countsPath)}
          inputRef={countsRef}
          onChange={(f) => uploadFile(f, onCountsUploaded, "counts matrix")}
          accent={ACCENT}
        />
        <UploadButton
          label="Sample metadata (CSV)"
          fileName={fileName(metaPath)}
          inputRef={metaRef}
          onChange={(f) => uploadFile(f, onMetaUploaded, "metadata")}
          accent="#60a5fa"
        />
        {uploadStatus && (
          <div style={{ fontSize: 11, color: uploadStatus.startsWith("Upload failed") ? "#f87171" : ACCENT, marginTop: 4 }}>
            {uploadStatus}
          </div>
        )}
      </div>

      {/* Suggestions */}
      {!isStreaming && (
        <div style={{ padding: "12px 16px", borderBottom: `1px solid ${BORDER}` }}>
          <div style={{ fontSize: 11, color: "#64748b", fontWeight: 600, marginBottom: 8, textTransform: "uppercase", letterSpacing: "0.5px" }}>
            Try asking
          </div>
          {[
            "Find differentially expressed genes and show the top enriched pathways",
            "Which genes are most upregulated in treated vs control?",
            "Show a volcano plot and PCA of the samples",
            "Search recent papers on TNF-alpha in inflammatory disease",
          ].map((q) => (
            <button
              key={q}
              onClick={() => setInput(q)}
              style={{
                display: "block",
                width: "100%",
                textAlign: "left",
                background: "rgba(255,255,255,0.04)",
                border: `1px solid ${BORDER}`,
                borderRadius: 6,
                padding: "6px 10px",
                marginBottom: 4,
                color: "#94a3b8",
                fontSize: 12,
                cursor: "pointer",
              }}
            >
              {q}
            </button>
          ))}
        </div>
      )}

      {/* Spacer */}
      <div style={{ flex: 1 }} />

      {/* Input area */}
      <div style={{ padding: "12px 16px", borderTop: `1px solid ${BORDER}` }}>
        {isStreaming && (
          <div style={{ fontSize: 12, color: ACCENT, marginBottom: 8, display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ animation: "pulse 1s infinite", display: "inline-block" }}>●</span>
            Agent is running…
          </div>
        )}
        <textarea
          value={input}
          onChange={(e) => setInput(e.target.value)}
          onKeyDown={(e) => { if (e.key === "Enter" && !e.shiftKey) { e.preventDefault(); handleSend(); } }}
          placeholder="Describe your analysis in plain English…"
          rows={3}
          disabled={isStreaming}
          style={{
            width: "100%",
            background: "rgba(255,255,255,0.05)",
            border: `1px solid ${BORDER}`,
            borderRadius: 8,
            padding: "10px 12px",
            color: "#e2e8f0",
            fontSize: 13,
            resize: "none",
            outline: "none",
            fontFamily: "inherit",
          }}
        />
        <button
          onClick={handleSend}
          disabled={isStreaming || !input.trim()}
          style={{
            marginTop: 8,
            width: "100%",
            padding: "10px",
            background: isStreaming || !input.trim() ? "rgba(255,255,255,0.08)" : ACCENT,
            color: isStreaming || !input.trim() ? "#64748b" : "#0f1117",
            border: "none",
            borderRadius: 8,
            fontWeight: 700,
            fontSize: 13,
            cursor: isStreaming || !input.trim() ? "not-allowed" : "pointer",
            transition: "background 0.15s",
          }}
        >
          {isStreaming ? "Running…" : "Run Analysis →"}
        </button>
      </div>

      <style>{`@keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }`}</style>
    </div>
  );
}

function UploadButton({
  label,
  fileName,
  inputRef,
  onChange,
  accent,
}: {
  label: string;
  fileName: string | null;
  inputRef: React.RefObject<HTMLInputElement | null>;
  onChange: (f: File) => void;
  accent: string;
}) {
  return (
    <div>
      <input
        ref={inputRef}
        type="file"
        accept=".csv"
        style={{ display: "none" }}
        onChange={(e) => { if (e.target.files?.[0]) onChange(e.target.files[0]); }}
      />
      <button
        onClick={() => inputRef.current?.click()}
        style={{
          width: "100%",
          textAlign: "left",
          background: "rgba(255,255,255,0.04)",
          border: `1px solid ${fileName ? accent + "55" : "rgba(255,255,255,0.08)"}`,
          borderRadius: 6,
          padding: "7px 10px",
          color: fileName ? accent : "#64748b",
          fontSize: 12,
          cursor: "pointer",
          display: "flex",
          alignItems: "center",
          gap: 6,
        }}
      >
        <span>{fileName ? "✓" : "+"}</span>
        <span style={{ flex: 1, overflow: "hidden", textOverflow: "ellipsis", whiteSpace: "nowrap" }}>
          {fileName ?? label}
        </span>
      </button>
    </div>
  );
}
