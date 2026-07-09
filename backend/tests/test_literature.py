"""Tests for search_literature tool (network calls mocked)."""

from unittest.mock import MagicMock, patch

from app.schemas import LiteratureInput
from app.tools.literature import search_literature

MOCK_XML = """<?xml version="1.0"?>
<PubmedArticleSet>
<PubmedArticle>
  <MedlineCitation>
    <PMID Version="1">12345678</PMID>
    <Article>
      <Journal>
        <JournalIssue>
          <PubDate>
            <Year>2023</Year>
          </PubDate>
        </JournalIssue>
      </Journal>
      <ArticleTitle>TNF-alpha signaling in inflammatory disease</ArticleTitle>
      <Abstract>
        <AbstractText>Tumor necrosis factor alpha (TNF-alpha) is a key cytokine in inflammation.</AbstractText>
      </Abstract>
      <AuthorList>
        <Author>
          <LastName>Smith</LastName>
          <Initials>J</Initials>
        </Author>
        <Author>
          <LastName>Jones</LastName>
          <Initials>A</Initials>
        </Author>
      </AuthorList>
    </Article>
  </MedlineCitation>
</PubmedArticle>
</PubmedArticleSet>
"""


def _make_client_mock(search_json, fetch_text):
    """Build a context-manager-compatible httpx.Client mock."""
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)

    search_resp = MagicMock()
    search_resp.raise_for_status = MagicMock()
    search_resp.json.return_value = search_json

    fetch_resp = MagicMock()
    fetch_resp.raise_for_status = MagicMock()
    fetch_resp.text = fetch_text

    mock_client.get.side_effect = [search_resp, fetch_resp]
    return mock_client


@patch("httpx.Client")
def test_search_literature_returns_papers(mock_client_class):
    mock_client_class.return_value = _make_client_mock(
        {"esearchresult": {"idlist": ["12345678"]}},
        MOCK_XML,
    )
    result = search_literature(LiteratureInput(query="TNF signaling inflammation"))
    assert len(result.papers) == 1
    paper = result.papers[0]
    assert paper.pmid == "12345678"
    assert "TNF" in paper.title
    assert paper.year == "2023"
    assert any("Smith" in a for a in paper.authors)
    assert paper.url.startswith("https://pubmed")


@patch("httpx.Client")
def test_search_literature_no_results(mock_client_class):
    mock_client = MagicMock()
    mock_client.__enter__ = MagicMock(return_value=mock_client)
    mock_client.__exit__ = MagicMock(return_value=False)
    empty_resp = MagicMock()
    empty_resp.raise_for_status = MagicMock()
    empty_resp.json.return_value = {"esearchresult": {"idlist": []}}
    mock_client.get.return_value = empty_resp
    mock_client_class.return_value = mock_client

    result = search_literature(LiteratureInput(query="xyzzy nonexistent query 99999"))
    assert result.papers == []
