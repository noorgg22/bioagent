"""Tool: load_count_matrix — validate and load an RNA-seq count matrix CSV."""

from __future__ import annotations

import pandas as pd

from ..schemas import LoadMatrixInput, LoadMatrixOutput


def load_count_matrix(inp: LoadMatrixInput) -> LoadMatrixOutput:
    """Load and validate a count matrix CSV (genes × samples).

    The CSV must have a 'gene' column (first column) and integer count values.
    Returns shape info and basic QC metrics.
    """
    df = pd.read_csv(inp.file_path, index_col=0)

    # Coerce to integer counts
    if not all(df.dtypes.apply(lambda d: pd.api.types.is_integer_dtype(d))):
        df = df.round(0).astype(int)

    n_genes, n_samples = df.shape
    samples = list(df.columns)
    genes = list(df.index)

    total_counts_per_sample: dict[str, int] = df.sum(axis=0).to_dict()
    zero_count_genes = int((df.sum(axis=1) == 0).sum())
    low_count_genes = int((df.sum(axis=1) < 10).sum())
    median_library_size = float(pd.Series(list(total_counts_per_sample.values())).median())

    qc_summary: dict[str, object] = {
        "total_counts_per_sample": {k: int(v) for k, v in total_counts_per_sample.items()},
        "zero_count_genes": zero_count_genes,
        "low_count_genes_lt10": low_count_genes,
        "median_library_size": median_library_size,
    }

    return LoadMatrixOutput(
        n_genes=n_genes,
        n_samples=n_samples,
        samples=samples,
        genes=genes,
        qc_summary=qc_summary,
    )
