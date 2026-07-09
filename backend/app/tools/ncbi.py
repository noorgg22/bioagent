"""Tool: query_ncbi — fetch gene metadata from NCBI E-utilities."""

from __future__ import annotations

import xml.etree.ElementTree as ET

import httpx

from ..schemas import NCBIInput, NCBIOutput

ESEARCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi"
ESUMMARY_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"
EFETCH_URL = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/efetch.fcgi"


def query_ncbi(inp: NCBIInput) -> NCBIOutput:
    """Fetch gene information from NCBI Gene database.

    Searches by symbol + organism, then fetches the gene summary.
    """
    # Step 1: search for gene ID
    search_params = {
        "db": "gene",
        "term": f"{inp.gene_symbol}[Gene Name] AND {inp.organism}[Organism]",
        "retmode": "json",
        "retmax": "1",
    }
    with httpx.Client(timeout=15.0) as client:
        resp = client.get(ESEARCH_URL, params=search_params)
        resp.raise_for_status()
        search_data = resp.json()

    ids = search_data.get("esearchresult", {}).get("idlist", [])
    if not ids:
        return NCBIOutput(
            gene_id="",
            symbol=inp.gene_symbol,
            description="Gene not found in NCBI",
            aliases=[],
            chromosome="",
            summary="",
        )

    gene_id = ids[0]

    # Step 2: fetch gene summary via esummary
    with httpx.Client(timeout=15.0) as client:
        summary_params = {"db": "gene", "id": gene_id, "retmode": "json"}
        resp = client.get(ESUMMARY_URL, params=summary_params)
        resp.raise_for_status()
        summary_data = resp.json()

    doc = summary_data.get("result", {}).get(gene_id, {})

    description = doc.get("description", "")
    chromosome = doc.get("chromosome", "")
    aliases_raw = doc.get("otheraliases", "")
    aliases = [a.strip() for a in aliases_raw.split(",") if a.strip()] if aliases_raw else []
    summary = doc.get("summary", "")

    return NCBIOutput(
        gene_id=gene_id,
        symbol=inp.gene_symbol,
        description=description,
        aliases=aliases,
        chromosome=chromosome,
        summary=summary[:800] if summary else "",  # truncate long summaries
    )
