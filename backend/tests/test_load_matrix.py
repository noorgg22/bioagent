"""Tests for load_count_matrix tool."""

import pytest

from app.schemas import LoadMatrixInput
from app.tools.load_matrix import load_count_matrix


def test_load_matrix_shape(counts_path):
    result = load_count_matrix(LoadMatrixInput(file_path=counts_path))
    assert result.n_genes == 50
    assert result.n_samples == 8


def test_load_matrix_samples(counts_path):
    result = load_count_matrix(LoadMatrixInput(file_path=counts_path))
    assert "ctrl_1" in result.samples
    assert "trt_1" in result.samples


def test_load_matrix_genes(counts_path):
    result = load_count_matrix(LoadMatrixInput(file_path=counts_path))
    assert "TP53" in result.genes
    assert "GAPDH" in result.genes


def test_load_matrix_qc(counts_path):
    result = load_count_matrix(LoadMatrixInput(file_path=counts_path))
    qc = result.qc_summary
    assert "total_counts_per_sample" in qc
    assert "zero_count_genes" in qc
    assert qc["zero_count_genes"] == 0


def test_load_matrix_file_not_found():
    with pytest.raises(Exception):
        load_count_matrix(LoadMatrixInput(file_path="/nonexistent/path.csv"))
