"""Tool: run_enrichment — pathway/GO enrichment via gseapy Enrichr."""

from __future__ import annotations

import gseapy as gp

from ..schemas import EnrichmentInput, EnrichmentOutput, EnrichmentTerm


def run_enrichment(inp: EnrichmentInput) -> EnrichmentOutput:
    """Run over-representation analysis using gseapy Enrichr.

    Args:
        inp: EnrichmentInput with gene_list, gene_sets (e.g. 'KEGG_2021_Human'), organism

    Returns:
        EnrichmentOutput with top enriched terms sorted by adjusted p-value.
    """
    if not inp.gene_list:
        return EnrichmentOutput(results=[], n_terms=0)

    enr = gp.enrichr(
        gene_list=inp.gene_list,
        gene_sets=inp.gene_sets,
        organism=inp.organism,
        outdir=None,
        verbose=False,
    )

    df = enr.results
    if df is None or df.empty:
        return EnrichmentOutput(results=[], n_terms=0)

    df = df.sort_values("Adjusted P-value").head(20)

    terms: list[EnrichmentTerm] = []
    for _, row in df.iterrows():
        genes_in_term = [g.strip() for g in str(row.get("Genes", "")).split(";") if g.strip()]
        terms.append(
            EnrichmentTerm(
                term=str(row["Term"]),
                genes=genes_in_term,
                es=float(row.get("Combined Score", 0.0)),
                pval=float(row.get("P-value", 1.0)),
                fdr=float(row.get("Adjusted P-value", 1.0)),
            )
        )

    return EnrichmentOutput(results=terms, n_terms=len(terms))
