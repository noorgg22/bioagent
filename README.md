# BioAgent — Agentic Bioinformatics Workbench

**Upload RNA-seq data. Ask a question in plain English. Get a full analysis back.**

BioAgent is an AI-powered web app that runs a complete bioinformatics pipeline from a single sentence — differential expression, volcano plot, PCA, pathway enrichment, and PubMed literature search — with every step visible in real time.

🔬 **Live demo → [frontend-theta-ten-29.vercel.app](https://frontend-theta-ten-29.vercel.app)**

---

## Demo

<!-- 
  TO ADD VIDEO: 
  1. Go to https://github.com/noorgg22/bioagent/issues/new
  2. Drag your .mov file into the comment box — GitHub will upload it and give you a URL
  3. Paste the URL below inside the <video> tag
-->

> Upload your counts matrix and metadata CSV, type what you want to know, and the agent plans and executes the full pipeline automatically.

---

## What it does

You type something like:

> *"Run differential expression between treated and control, show a volcano plot and PCA, then find the top enriched pathways"*

The agent then:

1. **Loads and validates** your count matrix — checks dimensions, sample alignment, library sizes
2. **Runs differential expression** — log-CPM normalization, Welch t-test per gene, Benjamini-Hochberg FDR correction
3. **Generates a volcano plot** — log₂FC vs −log₁₀(padj), significant genes labeled
4. **Generates a PCA plot** — samples colored by condition, variance explained per axis
5. **Runs pathway enrichment** — KEGG gene sets via gseapy Enrichr, ranked by FDR
6. **Searches PubMed** — finds recent papers relevant to the top biological findings
7. **Writes a biological interpretation** — summarizes what the data means, with caveats

Every tool call is shown in the execution log with timing. Every run produces a reproducibility manifest.

---

## Architecture

```
┌─────────────────────┐     SSE streaming      ┌──────────────────────────────┐
│   React Frontend    │ ──────────────────────► │   FastAPI Backend (Python)   │
│                     │                         │                              │
│  ┌───────┐ ┌──────┐ │ ◄── events (JSON/SSE) ─ │  ┌──────────┐ ┌──────────┐ │
│  │ Chat  │ │Work- │ │                         │  │  Claude  │ │ Manifest │ │
│  │ Panel │ │space │ │                         │  │  Agent   │ │ Writer   │ │
│  └───────┘ └──────┘ │                         │  └────┬─────┘ └──────────┘ │
└─────────────────────┘                         │       │ tool calls           │
                                                │  ┌────▼─────────────────┐   │
                                                │  │     Tool Registry    │   │
                                                │  │  load_matrix  plots  │   │
                                                │  │  diff_exp  enrichment│   │
                                                │  │  ncbi      literature│   │
                                                │  └──────────┬──────────┘   │
                                                │             │               │
                                                │  ┌──────────▼──────────┐   │
                                                │  │  Scientific Stack   │   │
                                                │  │  scipy · gseapy     │   │
                                                │  │  pandas · matplotlib│   │
                                                │  │  biopython · httpx  │   │
                                                │  └─────────────────────┘   │
                                                └──────────────────────────────┘
```

The frontend connects to the backend via **Server-Sent Events (SSE)** — tool calls, results, plots, and text stream in as they happen. No polling, no waiting for a final response.

---

## Tools available to the agent

| Tool | What it does |
|------|-------------|
| `load_count_matrix` | Validates and loads a counts CSV — checks for zero-count genes, reports library sizes and dimensions |
| `run_differential_expression` | Log-CPM normalization + Welch t-test + BH FDR per gene, returns ranked DE gene list |
| `plot_volcano` | Volcano plot: log₂FC on x-axis, −log₁₀(padj) on y-axis, significant genes highlighted and labeled |
| `plot_pca` | PCA of all samples colored by condition, % variance explained per axis |
| `run_enrichment` | KEGG pathway enrichment via gseapy Enrichr, ranked by FDR |
| `query_ncbi` | Gene metadata lookup from NCBI Gene database |
| `search_literature` | PubMed search returning titles, authors, years, abstracts, and links |

---

## Local setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- [uv](https://docs.astral.sh/uv/) — `curl -LsSf https://astral.sh/uv/install.sh | sh`
- An Anthropic API key

### 1. Clone and install backend
```bash
git clone https://github.com/noorgg22/bioagent
cd bioagent/backend
uv sync
```

### 2. Install frontend
```bash
cd ../frontend
npm install
```

### 3. Set your API key
```bash
export ANTHROPIC_API_KEY=sk-ant-...
```

### 4. Run both servers

**Backend** (terminal 1):
```bash
cd backend
uv run uvicorn app.main:app --reload --port 8000
```

**Frontend** (terminal 2):
```bash
cd frontend
npm run dev
```

Open **http://localhost:5173**

---

## Input format

**Counts matrix CSV** — genes as rows, samples as columns, integer read counts:
```
gene,CTRL_1,CTRL_2,CTRL_3,TREAT_1,TREAT_2,TREAT_3
PPARG,120,134,98,22,18,31
IL6,44,51,39,189,201,177
...
```

**Metadata CSV** — samples as rows, condition column required:
```
sample,condition
CTRL_1,control
CTRL_2,control
TREAT_1,treated
TREAT_2,treated
...
```

Sample data (89 genes × 12 samples) is in `data/sample/`.

---

## Reproducibility

Every run writes a JSON manifest to `backend/manifests/` capturing input file hashes, exact tool call sequence with parameters, library versions, and per-tool timing. The manifest path is shown at the bottom of every completed run.

---

## Project structure

```
bioagent/
  backend/
    app/
      main.py          # FastAPI app + SSE endpoint
      agent.py         # Claude tool-use loop
      schemas.py       # Pydantic models
      manifest.py      # Run manifest writer
      tools/
        count_matrix.py
        differential_expression.py
        plots.py
        enrichment.py
        ncbi.py
        literature.py
    tests/
    pyproject.toml
  frontend/
    src/
      App.tsx
      components/
        Chat.tsx
        Workspace.tsx
  data/sample/
```

---

## Running tests
```bash
cd backend
uv run pytest tests/ -v
```

---

Built by [Gui Trindade](https://gui-portfolio-tau.vercel.app) · PhD student in Bioinformatics & Computational Biology @ George Mason University
