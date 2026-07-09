import type { AgentEvent } from "../App";

interface WorkspaceProps {
  events: AgentEvent[];
  isStreaming: boolean;
}

const BG = "#0f1117";
const BORDER = "rgba(255,255,255,0.08)";
const ACCENT = "#a3e635";
const TOOL_COLOR: Record<string, string> = {
  load_count_matrix: "#60a5fa",
  run_differential_expression: "#f472b6",
  plot_volcano: "#fb923c",
  plot_pca: "#a78bfa",
  run_enrichment: "#34d399",
  query_ncbi: "#fbbf24",
  search_literature: "#38bdf8",
};

export default function Workspace({ events, isStreaming }: WorkspaceProps) {
  const textEvents = events.filter((e) => e.type === "text") as { type: "text"; content: string }[];
  const toolCallEvents = events.filter((e) => e.type === "tool_call" || e.type === "tool_result");
  const doneEvent = events.find((e) => e.type === "done") as { type: "done"; manifest_path: string } | undefined;

  // Collect plot results
  const plotResults = events
    .filter((e): e is { type: "tool_result"; tool: string; result: Record<string, unknown>; duration_ms: number } =>
      e.type === "tool_result" && (e.tool === "plot_volcano" || e.tool === "plot_pca") && !!(e.result as Record<string, unknown>).image_b64
    );

  // Collect enrichment results
  const enrichmentResult = events.find(
    (e): e is { type: "tool_result"; tool: string; result: Record<string, unknown>; duration_ms: number } =>
      e.type === "tool_result" && e.tool === "run_enrichment"
  );

  // Collect literature results
  const literatureResult = events.find(
    (e): e is { type: "tool_result"; tool: string; result: Record<string, unknown>; duration_ms: number } =>
      e.type === "tool_result" && e.tool === "search_literature"
  );

  if (events.length === 0 && !isStreaming) {
    return (
      <div style={{ flex: 1, background: BG, display: "flex", alignItems: "center", justifyContent: "center" }}>
        <div style={{ textAlign: "center", color: "#334155" }}>
          <div style={{ fontSize: 48, marginBottom: 12 }}>🔬</div>
          <div style={{ fontSize: 16, fontWeight: 600 }}>Results appear here</div>
          <div style={{ fontSize: 13, marginTop: 4 }}>Upload your data and ask a question to begin</div>
        </div>
      </div>
    );
  }

  return (
    <div style={{ flex: 1, background: BG, display: "flex", flexDirection: "column", overflow: "hidden" }}>
      <div style={{ padding: "16px 24px 12px", borderBottom: `1px solid ${BORDER}`, flexShrink: 0, display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <span style={{ fontSize: 13, fontWeight: 600, color: "#64748b" }}>Workspace</span>
        {isStreaming && (
          <span style={{ fontSize: 12, color: ACCENT, display: "flex", alignItems: "center", gap: 6 }}>
            <span style={{ display: "inline-block", width: 8, height: 8, borderRadius: "50%", background: ACCENT, animation: "pulse 1.2s ease-in-out infinite" }} />
            Agent thinking…
          </span>
        )}
      </div>
      {isStreaming && (
        <div style={{ height: 2, background: `linear-gradient(90deg, transparent, ${ACCENT}, transparent)`, animation: "scan 1.8s linear infinite", flexShrink: 0 }} />
      )}

      <div style={{ flex: 1, overflowY: "auto", padding: "20px 24px", display: "flex", flexDirection: "column", gap: 20 }}>

        {/* Agent narrative text */}
        {textEvents.length > 0 && (
          <Section title="Agent Response">
            <div style={{
              fontSize: 13,
              lineHeight: 1.7,
              color: "#cbd5e1",
              whiteSpace: "pre-wrap",
              fontFamily: "inherit",
            }}>
              {textEvents.map((e) => e.content).join("")}
              {isStreaming && <span style={{ animation: "blink 1s infinite" }}>▋</span>}
            </div>
          </Section>
        )}

        {/* Execution log */}
        {toolCallEvents.length > 0 && (
          <Section title="Execution Log">
            <div style={{ display: "flex", flexDirection: "column", gap: 6 }}>
              {events.map((event, i) => {
                if (event.type === "tool_call") {
                  const color = TOOL_COLOR[event.tool] ?? "#94a3b8";
                  // Check if this tool_call has a corresponding tool_result
                  const hasResult = events.slice(i + 1).some(
                    (e) => e.type === "tool_result" && e.tool === event.tool
                  );
                  return (
                    <div key={i} style={{
                      display: "flex",
                      alignItems: "flex-start",
                      gap: 10,
                      background: "rgba(255,255,255,0.03)",
                      border: `1px solid ${hasResult ? BORDER : color + "44"}`,
                      borderRadius: 6,
                      padding: "8px 12px",
                    }}>
                      <span style={{ color, fontFamily: "monospace", fontSize: 12, fontWeight: 700, flexShrink: 0 }}>
                        {hasResult ? "→" : <span style={{ animation: "pulse 1s infinite", display: "inline-block" }}>⟳</span>} {event.tool}
                      </span>
                      <span style={{ color: "#475569", fontSize: 11, fontFamily: "monospace", wordBreak: "break-all" }}>
                        {JSON.stringify(summariseInput(event.tool, event.input))}
                      </span>
                    </div>
                  );
                }
                if (event.type === "tool_result") {
                  const color = TOOL_COLOR[event.tool] ?? "#94a3b8";
                  const hasError = "error" in event.result;
                  return (
                    <div key={i} style={{
                      display: "flex",
                      alignItems: "center",
                      gap: 10,
                      padding: "4px 12px",
                    }}>
                      <span style={{ color: hasError ? "#f87171" : "#22c55e", fontSize: 12, fontFamily: "monospace" }}>
                        {hasError ? "✗" : "✓"} {event.tool}
                      </span>
                      <span style={{ color: "#334155", fontSize: 11 }}>
                        {event.duration_ms.toFixed(0)}ms
                      </span>
                    </div>
                  );
                }
                return null;
              })}
            </div>
          </Section>
        )}

        {/* Plots */}
        {plotResults.map((e, i) => (
          <Section key={i} title={e.tool === "plot_volcano" ? "Volcano Plot" : "PCA Plot"}>
            <img
              src={`data:image/png;base64,${(e.result as Record<string, string>).image_b64}`}
              alt={e.tool}
              style={{ maxWidth: "100%", borderRadius: 8, border: `1px solid ${BORDER}` }}
            />
            {(e.result as Record<string, string>).description && (
              <p style={{ fontSize: 12, color: "#64748b", marginTop: 6 }}>
                {(e.result as Record<string, string>).description}
              </p>
            )}
          </Section>
        ))}

        {/* Enrichment results */}
        {enrichmentResult && (() => {
          const out = enrichmentResult.result as { results?: Array<{ term: string; pval: number; fdr: number; genes: string[] }> };
          return out.results && out.results.length > 0 ? (
            <Section title="Pathway Enrichment">
              <table style={{ width: "100%", borderCollapse: "collapse", fontSize: 12 }}>
                <thead>
                  <tr style={{ color: "#64748b" }}>
                    <th style={{ textAlign: "left", padding: "4px 8px", borderBottom: `1px solid ${BORDER}` }}>#</th>
                    <th style={{ textAlign: "left", padding: "4px 8px", borderBottom: `1px solid ${BORDER}` }}>Term</th>
                    <th style={{ textAlign: "right", padding: "4px 8px", borderBottom: `1px solid ${BORDER}` }}>FDR</th>
                    <th style={{ textAlign: "left", padding: "4px 8px", borderBottom: `1px solid ${BORDER}` }}>Genes</th>
                  </tr>
                </thead>
                <tbody>
                  {out.results.slice(0, 10).map((t, i) => (
                    <tr key={i} style={{ borderBottom: `1px solid rgba(255,255,255,0.04)` }}>
                      <td style={{ padding: "5px 8px", color: "#475569" }}>{i + 1}</td>
                      <td style={{ padding: "5px 8px", color: "#cbd5e1" }}>{t.term}</td>
                      <td style={{ padding: "5px 8px", textAlign: "right", color: t.fdr < 0.05 ? "#34d399" : "#94a3b8", fontFamily: "monospace" }}>
                        {t.fdr.toExponential(2)}
                      </td>
                      <td style={{ padding: "5px 8px", color: "#475569", fontSize: 11 }}>
                        {t.genes.slice(0, 4).join(", ")}{t.genes.length > 4 ? "…" : ""}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </Section>
          ) : null;
        })()}

        {/* Literature */}
        {literatureResult && (() => {
          const out = literatureResult.result as { papers?: Array<{ pmid: string; title: string; authors: string[]; year: string; abstract: string; url: string }> };
          return out.papers && out.papers.length > 0 ? (
            <Section title="Literature">
              <div style={{ display: "flex", flexDirection: "column", gap: 10 }}>
                {out.papers.map((p) => (
                  <div key={p.pmid} style={{
                    background: "rgba(255,255,255,0.03)",
                    border: `1px solid ${BORDER}`,
                    borderRadius: 8,
                    padding: "10px 14px",
                  }}>
                    <a href={p.url} target="_blank" rel="noreferrer" style={{ color: "#60a5fa", fontSize: 13, fontWeight: 600, textDecoration: "none" }}>
                      {p.title}
                    </a>
                    <div style={{ fontSize: 11, color: "#64748b", marginTop: 2 }}>
                      {p.authors.join(", ")} · {p.year} · PMID {p.pmid}
                    </div>
                    {p.abstract && (
                      <div style={{ fontSize: 12, color: "#94a3b8", marginTop: 5, lineHeight: 1.5 }}>
                        {p.abstract.slice(0, 280)}{p.abstract.length > 280 ? "…" : ""}
                      </div>
                    )}
                  </div>
                ))}
              </div>
            </Section>
          ) : null;
        })()}

        {/* Done / manifest */}
        {doneEvent && (
          <div style={{ fontSize: 11, color: "#334155", padding: "8px 0", borderTop: `1px solid ${BORDER}` }}>
            ✓ Run complete · Manifest: <code style={{ fontFamily: "monospace" }}>{doneEvent.manifest_path}</code>
          </div>
        )}
      </div>

      <style>{`
        @keyframes blink { 0%,100%{opacity:1} 50%{opacity:0} }
        @keyframes pulse { 0%,100%{opacity:1;transform:scale(1)} 50%{opacity:0.4;transform:scale(0.8)} }
        @keyframes scan { 0%{background-position:-200% 0} 100%{background-position:200% 0} }
      `}</style>
    </div>
  );
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
  return (
    <div>
      <div style={{ fontSize: 11, fontWeight: 700, color: "#475569", textTransform: "uppercase", letterSpacing: "0.6px", marginBottom: 10 }}>
        {title}
      </div>
      {children}
    </div>
  );
}

function summariseInput(tool: string, input: Record<string, unknown>): Record<string, unknown> {
  // Truncate large arrays for display
  const result: Record<string, unknown> = {};
  for (const [k, v] of Object.entries(input)) {
    if (Array.isArray(v) && v.length > 5) {
      result[k] = `[${v.length} items]`;
    } else if (typeof v === "string" && v.length > 60) {
      result[k] = v.slice(0, 60) + "…";
    } else {
      result[k] = v;
    }
  }
  return result;
}
