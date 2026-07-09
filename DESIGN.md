# BioAgent — Design Decisions

## Why fixed tools, not arbitrary code execution

The agent never runs user-provided or model-generated code. Every operation is a fixed, validated Python function with a Pydantic input/output schema. This is the correct design for two reasons:

1. **Safety**: Arbitrary code execution is a security liability, especially with external data. A model could hallucinate `os.system("rm -rf /")`.
2. **Reproducibility**: Fixed tools with logged parameters can be re-run deterministically. Arbitrary code can't be meaningfully recorded or audited.

Trade-off: the agent can only do what the tool set supports. If a user needs a novel analysis, a new tool must be written. This is a feature — it forces explicit, tested, type-checked implementations.

## Why pydeseq2 for differential expression

pydeseq2 is a Python reimplementation of DESeq2, the gold-standard R package for RNA-seq differential expression. Alternatives considered:

- **edgeR/limma (R)**: require subprocess calls into R — adds fragility and deployment complexity.
- **diffxpy**: less maintained, fewer citations.
- **Mann-Whitney / t-test on log-counts**: not appropriate for count data with overdispersion.

pydeseq2 uses the same negative binomial model and shrinkage estimation as the R package, produces results validated against R DESeq2, and stays in pure Python.

## Why SSE streaming, not WebSockets

Server-Sent Events (SSE) over HTTP GET are sufficient because:
- Communication is one-directional during a run: server → client.
- SSE is simpler to implement, proxy, and debug than WebSockets.
- Works natively with `EventSource` in the browser, no library needed.
- Compatible with all standard HTTP infrastructure (load balancers, CDNs).

WebSockets would add value if the user needed to interrupt a running analysis mid-stream — a future extension.

## Why the agent has a max iteration limit

The tool-use loop is capped at 12 iterations. Without a cap, a model stuck in a tool error loop would consume tokens indefinitely. In practice, a complete analysis (load → DE → plot → enrich → literature) uses 5–7 tool calls.

## Pydantic models for every tool boundary

All tool inputs and outputs are Pydantic v2 models, not raw dicts. This means:
- Type errors are caught before the tool runs, not mid-execution.
- The JSON schema for Claude's tool definitions is derived from the same models.
- Tests can construct model objects directly without dict marshalling.

## Manifest design

The manifest captures what actually ran, not what was planned. Each tool call records its params and a hash of the result, so any run can be compared or re-executed. Library versions are snapshotted at manifest creation time using `importlib.metadata`.
