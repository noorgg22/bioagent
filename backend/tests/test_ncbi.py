"""Tests for query_ncbi tool (network calls mocked)."""

import json
from unittest.mock import MagicMock, patch

import pytest

from app.schemas import NCBIInput
from app.tools.ncbi import query_ncbi


def _mock_search_response():
    mock = MagicMock()
    mock.raise_for_status = MagicMock()
    mock.json.return_value = {
        "esearchresult": {
            "idlist": ["7157"],
            "count": "1",
        }
    }
    return mock


def _mock_summary_response():
    mock = MagicMock()
    mock.raise_for_status = MagicMock()
    mock.json.return_value = {
        "result": {
            "7157": {
                "description": "tumor protein p53",
                "chromosome": "17",
                "otheraliases": "BCC7, LFS1, P53, TRP53",
                "summary": "This gene encodes a tumor suppressor protein containing transcriptional activation...",
            }
        }
    }
    return mock


@patch("httpx.Client")
def test_query_ncbi_tp53(mock_client_class):
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    # First call = search, second call = summary
    mock_client.get.side_effect = [_mock_search_response(), _mock_summary_response()]
    mock_client_class.return_value = mock_client

    result = query_ncbi(NCBIInput(gene_symbol="TP53"))
    assert result.gene_id == "7157"
    assert result.symbol == "TP53"
    assert result.chromosome == "17"
    assert "P53" in result.aliases


@patch("httpx.Client")
def test_query_ncbi_not_found(mock_client_class):
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    not_found = MagicMock()
    not_found.raise_for_status = MagicMock()
    not_found.json.return_value = {"esearchresult": {"idlist": []}}
    mock_client.get.return_value = not_found
    mock_client_class.return_value = mock_client

    result = query_ncbi(NCBIInput(gene_symbol="FAKEGENE999"))
    assert result.gene_id == ""
    assert "not found" in result.description.lower()
