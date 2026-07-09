"""Pydantic v2 models for all BioAgent tool inputs and outputs."""

from __future__ import annotations

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# load_count_matrix
# ---------------------------------------------------------------------------

class LoadMatrixInput(BaseModel):
    file_path: str = Field(..., description="Absolute path to the counts CSV file")


class LoadMatrixOutput(BaseModel):
    n_genes: int
    n_samples: int
    samples: list[str]
    genes: list[str]
    qc_summary: dict[str, object]


# ---------------------------------------------------------------------------
# run_differential_expression
# ---------------------------------------------------------------------------

class DEGene(BaseModel):
    gene: str
    log2FoldChange: float
    pvalue: float
    padj: float
    baseMean: float


class DiffExpInput(BaseModel):
    file_path: str = Field(..., description="Path to counts CSV")
    metadata_path: str = Field(..., description="Path to metadata CSV")
    condition_col: str = Field(default="condition", description="Column in metadata CSV denoting condition")
    ref_level: str = Field(default="control", description="Reference condition level")


class DiffExpOutput(BaseModel):
    results: list[DEGene]
    n_significant: int = Field(..., description="Number of genes with padj < 0.05")
    top_genes: list[str] = Field(..., description="Top 10 significant gene symbols")


# ---------------------------------------------------------------------------
# plots
# ---------------------------------------------------------------------------

class PlotOutput(BaseModel):
    image_b64: str = Field(..., description="Base64-encoded PNG image")
    format: str = Field(default="png")
    description: str = Field(default="")


class PlotVolcanoInput(BaseModel):
    de_results: list[DEGene]
    fc_threshold: float = Field(default=1.0, description="log2FC threshold for significance line")
    pval_threshold: float = Field(default=0.05, description="Adjusted p-value threshold")


class PlotPCAInput(BaseModel):
    file_path: str
    metadata_path: str
    condition_col: str = Field(default="condition")


# ---------------------------------------------------------------------------
# enrichment
# ---------------------------------------------------------------------------

class EnrichmentTerm(BaseModel):
    term: str
    genes: list[str]
    es: float = Field(..., description="Enrichment score")
    pval: float
    fdr: float


class EnrichmentInput(BaseModel):
    gene_list: list[str] = Field(..., description="List of significant gene symbols")
    gene_sets: str = Field(default="KEGG_2021_Human", description="Gene set library name for gseapy")
    organism: str = Field(default="human")


class EnrichmentOutput(BaseModel):
    results: list[EnrichmentTerm]
    n_terms: int


# ---------------------------------------------------------------------------
# ncbi
# ---------------------------------------------------------------------------

class NCBIInput(BaseModel):
    gene_symbol: str
    organism: str = Field(default="Homo sapiens")


class NCBIOutput(BaseModel):
    gene_id: str
    symbol: str
    description: str
    aliases: list[str]
    chromosome: str
    summary: str


# ---------------------------------------------------------------------------
# literature
# ---------------------------------------------------------------------------

class Paper(BaseModel):
    pmid: str
    title: str
    authors: list[str]
    year: str
    abstract: str
    url: str


class LiteratureInput(BaseModel):
    query: str
    max_results: int = Field(default=5)


class LiteratureOutput(BaseModel):
    papers: list[Paper]
