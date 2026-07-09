# BioAgent — Agentic Bioinformatics Workbench

A web app where a biologist describes an analysis in plain English and an LLM agent plans it, executes real bioinformatics steps, and returns results (plots, tables, pathway enrichment, literature) with every step transparent and reproducible.

## Architecture

```
┌─────────────────────┐     SSE streaming      ┌──────────────────────────────┐
│   React Frontend    │ ──────────────────────► │   FastAPI Backend (Python)   │
│                     │                         │                              │
│  ┌───────┐ ┌──────┐ │ ◄── events (JSON/SSE) ─ │  ┌──────────┐ ┌──────────┐ │
│  │ Chat  │ │Work- │ │                         │  │  Agent   │ │ Manifest │ │
│  │ Panel │ │space │ │                         │  │  Loop    │ │ Writer   │ │
│  └───────┘ └──────┘ │                         │  └────┬─────┘ └──────────┘ │
└─────────────────────┘                         │       │ tool calls           │
                                                │  ┌────▼─────────────────┐   │
                                                │  │     Tool Registry    │   │
                                                │  │  load_matrix  plots  │   │
                                                │  │  diff_exp  enrichment│   │
                                                │  │  ncbi      literature│   │
                                                │  └─────────────────────┘   │
                                                │       │                      │
                                                │  ┌────▼─────────────────┐   │
                                                │  │  Bioinformatics Libs │   │
                                                │  │  pydeseq2 · gseapy   │   │
                                                │  │  pandas · matplotlib │   │
                                                │  │  biopython · httpx   │   │
                                                │  └──────────────────────┘  │
                                                └──────────────────────────────┘
```

## Setup

### Prerequisites
- Python 3.11+
- Node.js 18+
- [uv](https://docs.astral.sh/uv/) (`curl -LsSf https://astral.sh/uv/install.sh | sh`)
- An Anthropic API key

### 1. Clone and install backend
```bash
git clone https://github.com/<your-username>/bioagent
cd bioagent/backend
uv sync
```

### 2. Install frontend
```bash
cd ../frontend
npm install
```

### 3. Set environment variable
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

Open http://localhost:5173

## Usage

1. Upload your **counts CSV** (genes × samples, integer counts)
2. Upload your **metadata CSV** (columns: `sample`, `condition`)
3. Type a plain-English request, e.g.:
   > "Find differentially expressed genes between treated and control, then identify the top enriched pathways and look up the top hit in NCBI"

The agent will plan, execute tools, and stream results in real time.

## Sample data

Toy RNA-seq dataset (50 genes × 8 samples) is in `data/sample/`:
- `counts.csv` — read counts
- `metadata.csv` — sample conditions

## Running tests
```bash
cd backend
uv run pytest tests/ -v
```

## Tools available to the agent

| Tool | Description |
|------|-------------|
| `load_count_matrix` | Validate and load a counts CSV with QC metrics |
| `run_differential_expression` | DESeq2 DE analysis via pydeseq2 |
| `plot_volcano` | Volcano plot (log2FC vs −log10 padj) |
| `plot_pca` | PCA of samples colored by condition |
| `run_enrichment` | Pathway/GO enrichment via gseapy Enrichr |
| `query_ncbi` | Gene metadata from NCBI Gene database |
| `search_literature` | PubMed search for relevant papers |

## Reproducibility

Every run writes a JSON manifest to `backend/manifests/` capturing:
- Input file hashes
- Exact sequence of tool calls with parameters
- Library versions
- Timing

## Project structure
```
bioagent/
  backend/
    app/
      main.py          # FastAPI app
      agent.py         # Claude tool-use loop
      schemas.py       # Pydantic models
      manifest.py      # Reproducibility manifest
      tools/           # One module per tool
    tests/             # pytest tests
    pyproject.toml
  frontend/
    src/
      App.tsx
      components/Chat.tsx
      components/Workspace.tsx
  data/sample/         # Example dataset
  .github/workflows/   # CI
```
