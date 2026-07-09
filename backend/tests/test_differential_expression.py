"""Tests for run_differential_expression tool."""

import pytest

from app.schemas import DiffExpInput
from app.tools.differential_expression import run_differential_expression


def test_de_returns_results(counts_path, meta_path):
    inp = DiffExpInput(file_path=counts_path, metadata_path=meta_path)
    result = run_differential_expression(inp)
    assert len(result.results) > 0


def test_de_has_significant_genes(counts_path, meta_path):
    inp = DiffExpInput(file_path=counts_path, metadata_path=meta_path)
    result = run_differential_expression(inp)
    assert result.n_significant > 0


def test_de_results_sorted_by_padj(counts_path, meta_path):
    inp = DiffExpInput(file_path=counts_path, metadata_path=meta_path)
    result = run_differential_expression(inp)
    padjs = [g.padj for g in result.results]
    assert padjs == sorted(padjs)


def test_de_gene_fields(counts_path, meta_path):
    inp = DiffExpInput(file_path=counts_path, metadata_path=meta_path)
    result = run_differential_expression(inp)
    gene = result.results[0]
    assert gene.gene != ""
    assert isinstance(gene.log2FoldChange, float)
    assert isinstance(gene.padj, float)
    assert 0.0 <= gene.padj <= 1.0


def test_de_top_genes_nonempty(counts_path, meta_path):
    inp = DiffExpInput(file_path=counts_path, metadata_path=meta_path)
    result = run_differential_expression(inp)
    assert len(result.top_genes) > 0
