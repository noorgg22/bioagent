"""Tests for run_enrichment tool (network calls mocked)."""

import json
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest

from app.schemas import EnrichmentInput
from app.tools.enrichment import run_enrichment


def _mock_enrichr_result():
    """Build a mock gseapy Enrichr result object."""
    df = pd.DataFrame(
        {
            "Term": ["TNF signaling pathway", "IL-17 signaling pathway", "NF-kappa B signaling pathway"],
            "Genes": ["TNF;IL6;IL1B", "IL6;CXCL8;IL1B", "NFkB1;TNF;IL6"],
            "P-value": [0.001, 0.005, 0.01],
            "Adjusted P-value": [0.01, 0.04, 0.08],
            "Combined Score": [120.5, 85.3, 60.2],
        }
    )
    mock = MagicMock()
    mock.results = df
    return mock


@patch("gseapy.enrichr")
def test_enrichment_returns_terms(mock_enrichr):
    mock_enrichr.return_value = _mock_enrichr_result()
    inp = EnrichmentInput(gene_list=["TNF", "IL6", "IL1B", "NFkB1", "CXCL8"])
    result = run_enrichment(inp)
    assert result.n_terms > 0
    assert len(result.results) > 0


@patch("gseapy.enrichr")
def test_enrichment_term_fields(mock_enrichr):
    mock_enrichr.return_value = _mock_enrichr_result()
    inp = EnrichmentInput(gene_list=["TNF", "IL6"])
    result = run_enrichment(inp)
    term = result.results[0]
    assert term.term != ""
    assert isinstance(term.pval, float)
    assert isinstance(term.fdr, float)
    assert len(term.genes) > 0


@patch("gseapy.enrichr")
def test_enrichment_sorted_by_fdr(mock_enrichr):
    mock_enrichr.return_value = _mock_enrichr_result()
    inp = EnrichmentInput(gene_list=["TNF", "IL6", "IL1B"])
    result = run_enrichment(inp)
    fdrs = [t.fdr for t in result.results]
    assert fdrs == sorted(fdrs)


def test_enrichment_empty_gene_list():
    result = run_enrichment(EnrichmentInput(gene_list=[]))
    assert result.n_terms == 0
    assert result.results == []
