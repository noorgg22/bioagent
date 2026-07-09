"""Tool: plot_volcano and plot_pca — return base64-encoded PNG images."""

from __future__ import annotations

import base64
import io

import matplotlib
matplotlib.use("Agg")  # non-interactive backend
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

from ..schemas import DEGene, PlotOutput, PlotPCAInput, PlotVolcanoInput


def _fig_to_b64(fig: plt.Figure) -> str:
    buf = io.BytesIO()
    fig.savefig(buf, format="png", dpi=120, bbox_inches="tight")
    plt.close(fig)
    buf.seek(0)
    return base64.b64encode(buf.read()).decode("utf-8")


def plot_volcano(inp: PlotVolcanoInput) -> PlotOutput:
    """Volcano plot: -log10(padj) vs log2FoldChange, significant genes in red."""
    results = inp.de_results
    genes = [r.gene for r in results]
    lfc = np.array([r.log2FoldChange for r in results])
    padj = np.array([r.padj for r in results])

    neg_log_p = -np.log10(np.clip(padj, 1e-300, 1.0))
    sig_mask = (padj < inp.pval_threshold) & (np.abs(lfc) >= inp.fc_threshold)

    fig, ax = plt.subplots(figsize=(8, 6))
    ax.scatter(lfc[~sig_mask], neg_log_p[~sig_mask], alpha=0.5, s=20, color="#aaaaaa", label="Not significant")
    ax.scatter(lfc[sig_mask], neg_log_p[sig_mask], alpha=0.8, s=25, color="#e74c3c", label="Significant")

    # Label top 10 significant genes
    sig_indices = np.where(sig_mask)[0]
    top_idx = sorted(sig_indices, key=lambda i: neg_log_p[i], reverse=True)[:10]
    for i in top_idx:
        ax.annotate(genes[i], (lfc[i], neg_log_p[i]), fontsize=7, ha="left", va="bottom",
                    xytext=(3, 3), textcoords="offset points")

    ax.axhline(-np.log10(inp.pval_threshold), color="black", linestyle="--", linewidth=0.8)
    ax.axvline(inp.fc_threshold, color="black", linestyle="--", linewidth=0.8)
    ax.axvline(-inp.fc_threshold, color="black", linestyle="--", linewidth=0.8)

    ax.set_xlabel("log₂ Fold Change (treated / control)", fontsize=11)
    ax.set_ylabel("-log₁₀(adjusted p-value)", fontsize=11)
    ax.set_title("Volcano Plot — Differential Expression", fontsize=13, fontweight="bold")
    ax.legend(fontsize=9)
    fig.tight_layout()

    return PlotOutput(
        image_b64=_fig_to_b64(fig),
        format="png",
        description=f"Volcano plot: {sig_mask.sum()} significant genes (padj<{inp.pval_threshold}, |log2FC|>{inp.fc_threshold})",
    )


def plot_pca(inp: PlotPCAInput) -> PlotOutput:
    """PCA of samples, colored by condition."""
    from sklearn.decomposition import PCA  # bundled with scipy/numpy env

    counts_df = pd.read_csv(inp.file_path, index_col=0)
    metadata_df = pd.read_csv(inp.metadata_path, index_col=0)

    # log1p-normalise (samples as rows)
    expr = np.log1p(counts_df.values.T.astype(float))  # shape: samples × genes

    pca = PCA(n_components=2)
    coords = pca.fit_transform(expr)
    var_exp = pca.explained_variance_ratio_

    samples = list(counts_df.columns)
    conditions = [metadata_df.loc[s, inp.condition_col] if s in metadata_df.index else "unknown" for s in samples]
    unique_conds = sorted(set(conditions))
    palette = ["#2ecc71", "#e74c3c", "#3498db", "#f39c12"]
    color_map = {c: palette[i % len(palette)] for i, c in enumerate(unique_conds)}

    fig, ax = plt.subplots(figsize=(7, 6))
    for cond in unique_conds:
        idx = [i for i, c in enumerate(conditions) if c == cond]
        ax.scatter(coords[idx, 0], coords[idx, 1], label=cond, color=color_map[cond], s=80, alpha=0.9)
        for i in idx:
            ax.annotate(samples[i], (coords[i, 0], coords[i, 1]), fontsize=7,
                        xytext=(4, 4), textcoords="offset points")

    ax.set_xlabel(f"PC1 ({var_exp[0]*100:.1f}% variance)", fontsize=11)
    ax.set_ylabel(f"PC2 ({var_exp[1]*100:.1f}% variance)", fontsize=11)
    ax.set_title("PCA — Sample Clustering", fontsize=13, fontweight="bold")
    ax.legend(fontsize=9)
    fig.tight_layout()

    return PlotOutput(
        image_b64=_fig_to_b64(fig),
        format="png",
        description=f"PCA plot: PC1={var_exp[0]*100:.1f}%, PC2={var_exp[1]*100:.1f}% variance explained",
    )
