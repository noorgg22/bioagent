"""Tests for plot_volcano and plot_pca tools."""

import base64

import pytest

from app.schemas import DEGene, PlotPCAInput, PlotVolcanoInput
from app.tools.plots import plot_pca, plot_volcano

SAMPLE_DE = [
    DEGene(gene="TP53", log2FoldChange=2.1, pvalue=0.001, padj=0.01, baseMean=450.0),
    DEGene(gene="EGFR", log2FoldChange=-2.5, pvalue=0.002, padj=0.02, baseMean=200.0),
    DEGene(gene="GAPDH", log2FoldChange=0.1, pvalue=0.9, padj=0.95, baseMean=1800.0),
    DEGene(gene="TNF", log2FoldChange=3.2, pvalue=0.0001, padj=0.001, baseMean=300.0),
    DEGene(gene="IL6", log2FoldChange=2.8, pvalue=0.0005, padj=0.005, baseMean=150.0),
]


def test_volcano_returns_image():
    inp = PlotVolcanoInput(de_results=SAMPLE_DE)
    result = plot_volcano(inp)
    assert result.format == "png"
    assert len(result.image_b64) > 100
    decoded = base64.b64decode(result.image_b64)
    assert decoded[:8] == b"\x89PNG\r\n\x1a\n"


def test_volcano_description():
    inp = PlotVolcanoInput(de_results=SAMPLE_DE, pval_threshold=0.05, fc_threshold=1.0)
    result = plot_volcano(inp)
    assert "significant" in result.description.lower()


def test_pca_returns_image(counts_path, meta_path):
    inp = PlotPCAInput(file_path=counts_path, metadata_path=meta_path)
    result = plot_pca(inp)
    assert result.format == "png"
    assert len(result.image_b64) > 100
    decoded = base64.b64decode(result.image_b64)
    assert decoded[:8] == b"\x89PNG\r\n\x1a\n"


def test_pca_description(counts_path, meta_path):
    inp = PlotPCAInput(file_path=counts_path, metadata_path=meta_path)
    result = plot_pca(inp)
    assert "PC1" in result.description
    assert "%" in result.description
