"""Tool: search_literature — search PubMed via NCBI E-utilities."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import httpx

from ..schemas import LiteratureInput, LiteratureOutput, Paper

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def search_literature(inp: LiteratureInput) -> LiteratureOutput:
    """Search PubMed for recent papers matching the query.

    Returns titles, authors, year, PMID, abstract, and link for each paper.
    """
    # Step 1: get PMIDs
    search_params = {
        "db": "pubmed",
        "term": inp.query,
        "retmax": str(inp.max_results),
        "retmode": "json",
        "sort": "relevance",
    }
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(ESEARCH_URL, params=search_params)
        resp.raise_for_status()
        search_data = resp.json()

    pmids = search_data.get("esearchresult", {}).get("idlist", [])
    if not pmids:
        return LiteratureOutput(papers=[])

    # Step 2: fetch full records as XML
    fetch_params = {
        "db": "pubmed",
        "id": ",".join(pmids),
        "retmode": "xml",
    }
    with httpx.Client(timeout=20.0) as client:
        resp = client.get(EFETCH_URL, params=fetch_params)
        resp.raise_for_status()
        xml_text = resp.text

    root = ET.fromstring(xml_text)
    papers: list[Paper] = []

    for article in root.findall(".//PubmedArticle"):
        pmid_el = article.find(".//PMID")
        pmid = pmid_el.text if pmid_el is not None else ""

        title_el = article.find(".//ArticleTitle")
        title = "".join(title_el.itertext()) if title_el is not None else ""

        # Year
        pub_year = ""
        year_el = article.find(".//PubDate/Year")
        if year_el is not None:
            pub_year = year_el.text or ""
        if not pub_year:
            medline_el = article.find(".//MedlineDate")
            if medline_el is not None:
                pub_year = (medline_el.text or "")[:4]

        # Authors
        authors: list[str] = []
        for author in article.findall(".//Author"):
            last = author.findtext("LastName", "")
            initials = author.findtext("Initials", "")
            if last:
                authors.append(f"{last} {initials}".strip())

        # Abstract
        abstract_parts = article.findall(".//AbstractText")
        abstract = " ".join("".join(el.itertext()) for el in abstract_parts)

        papers.append(
            Paper(
                pmid=pmid,
                title=title,
                authors=authors[:5],  # cap at 5 authors
                year=pub_year,
                abstract=abstract[:500] if abstract else "",
                url=f"https://pubmed.ncbi.nlm.nih.gov/{pmid}/",
            )
        )

    return LiteratureOutput(papers=papers)
