"""Tool: run_differential_expression — DESeq2 via pydeseq2."""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from ..schemas import DEGene, DiffExpInput, DiffExpOutput


def run_differential_expression(inp: DiffExpInput) -> DiffExpOutput:
    """Run differential expression analysis using pydeseq2.

    Loads counts CSV (genes × samples) and metadata CSV (samples × conditions).
    Returns a ranked list of DEGenes sorted by adjusted p-value.
    """
    # ---- load data --------------------------------------------------------
    counts_df = pd.read_csv(inp.file_path, index_col=0)
    metadata_df = pd.read_csv(inp.metadata_path, index_col=0)

    # pydeseq2 expects: counts rows=samples, cols=genes (integers)
    counts_T = counts_df.T.copy()
    counts_T = counts_T.round(0).astype(int)

    # Align samples
    common = counts_T.index.intersection(metadata_df.index)
    counts_T = counts_T.loc[common]
    metadata_df = metadata_df.loc[common]

    # ---- run DESeq2 -------------------------------------------------------
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        from pydeseq2.dds import DeseqDataSet
        from pydeseq2.ds import DeseqStats

        dds = DeseqDataSet(
            counts=counts_T,
            metadata=metadata_df,
            design_factors=inp.condition_col,
            quiet=True,
        )
        dds.deseq2()

        # Determine test level (the non-reference level)
        levels = metadata_df[inp.condition_col].unique().tolist()
        test_level = next(lv for lv in levels if lv != inp.ref_level)

        stat_res = DeseqStats(
            dds,
            contrast=[inp.condition_col, test_level, inp.ref_level],
            quiet=True,
        )
        stat_res.summary()
        results_df = stat_res.results_df.copy()

    # ---- tidy results -----------------------------------------------------
    results_df = results_df.dropna(subset=["padj"])
    results_df = results_df.sort_values("padj")

    de_genes: list[DEGene] = []
    for gene, row in results_df.iterrows():
        de_genes.append(
            DEGene(
                gene=str(gene),
                log2FoldChange=float(row.get("log2FoldChange", np.nan)),
                pvalue=float(row.get("pvalue", 1.0)),
                padj=float(row["padj"]),
                baseMean=float(row.get("baseMean", 0.0)),
            )
        )

    significant = [g for g in de_genes if g.padj < 0.05]
    top_genes = [g.gene for g in significant[:10]]

    return DiffExpOutput(
        results=de_genes,
        n_significant=len(significant),
        top_genes=top_genes,
    )
