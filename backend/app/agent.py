"""BioAgent — Claude tool-use loop with streaming SSE events."""

from __future__ import annotations

import asyncio
import json
import os
import time
from typing import Any, AsyncGenerator

import anthropic

from .manifest import RunManifest
from .schemas import (
    DiffExpInput,
    EnrichmentInput,
    LiteratureInput,
    LoadMatrixInput,
    NCBIInput,
    PlotPCAInput,
    PlotVolcanoInput,
)
from .tools.differential_expression import run_differential_expression
from .tools.enrichment import run_enrichment
from .tools.literature import search_literature
from .tools.load_matrix import load_count_matrix
from .tools.ncbi import query_ncbi
from .tools.plots import plot_pca, plot_volcano

SYSTEM_PROMPT = """You are BioAgent, an expert AI bioinformatics assistant.

When a user describes an analysis:
1. PLAN first — write a short numbered plan in plain English before calling any tools.
2. Execute tools one by one, explaining what each step does and why.
3. Interpret results biologically — don't just list numbers, explain what they mean.
4. Surface caveats: if data is small, note it; if a gene is unexpected, flag it.
5. Cite PubMed literature to support key findings.
6. Always call load_count_matrix first before any analysis tool.

You have access to these tools:
- load_count_matrix: validate and load a count matrix CSV
- run_differential_expression: run DESeq2 to find differentially expressed genes
- plot_volcano: generate a volcano plot of DE results
- plot_pca: generate a PCA plot of sample clustering
- run_enrichment: pathway/GO enrichment analysis via Enrichr
- query_ncbi: look up a gene in NCBI Gene database
- search_literature: search PubMed for relevant papers

Rules:
- Never run arbitrary code.
- Always explain results in biological terms.
- If you lack data for a step, say so clearly rather than guessing.
"""

TOOL_DEFINITIONS: list[dict[str, Any]] = [
    {
        "name": "load_count_matrix",
        "description": "Load and validate an RNA-seq count matrix CSV. Call this first before any analysis.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Absolute path to the counts CSV file"},
            },
            "required": ["file_path"],
        },
    },
    {
        "name": "run_differential_expression",
        "description": "Run DESeq2 differential expression analysis comparing two conditions.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string", "description": "Path to counts CSV"},
                "metadata_path": {"type": "string", "description": "Path to metadata CSV (sample,condition columns)"},
                "condition_col": {"type": "string", "description": "Column name for condition in metadata", "default": "condition"},
                "ref_level": {"type": "string", "description": "Reference condition (e.g. 'control')", "default": "control"},
            },
            "required": ["file_path", "metadata_path"],
        },
    },
    {
        "name": "plot_volcano",
        "description": "Generate a volcano plot from differential expression results.",
        "input_schema": {
            "type": "object",
            "properties": {
                "de_results": {
                    "type": "array",
                    "description": "List of DE gene results with gene, log2FoldChange, pvalue, padj, baseMean fields",
                    "items": {"type": "object"},
                },
                "fc_threshold": {"type": "number", "description": "log2FC threshold", "default": 1.0},
                "pval_threshold": {"type": "number", "description": "Adjusted p-value threshold", "default": 0.05},
            },
            "required": ["de_results"],
        },
    },
    {
        "name": "plot_pca",
        "description": "Generate a PCA plot showing sample clustering by condition.",
        "input_schema": {
            "type": "object",
            "properties": {
                "file_path": {"type": "string"},
                "metadata_path": {"type": "string"},
                "condition_col": {"type": "string", "default": "condition"},
            },
            "required": ["file_path", "metadata_path"],
        },
    },
    {
        "name": "run_enrichment",
        "description": "Run pathway or GO enrichment analysis on a list of gene symbols.",
        "input_schema": {
            "type": "object",
            "properties": {
                "gene_list": {
                    "type": "array",
                    "items": {"type": "string"},
                    "description": "List of significant gene symbols",
                },
                "gene_sets": {
                    "type": "string",
                    "description": "Gene set library: 'KEGG_2021_Human', 'GO_Biological_Process_2023', etc.",
                    "default": "KEGG_2021_Human",
                },
                "organism": {"type": "string", "default": "human"},
            },
            "required": ["gene_list"],
        },
    },
    {
        "name": "query_ncbi",
        "description": "Look up a gene in the NCBI Gene database for symbol, description, chromosome, and summary.",
        "input_schema": {
            "type": "object",
            "properties": {
                "gene_symbol": {"type": "string", "description": "Gene symbol, e.g. 'TP53'"},
                "organism": {"type": "string", "default": "Homo sapiens"},
            },
            "required": ["gene_symbol"],
        },
    },
    {
        "name": "search_literature",
        "description": "Search PubMed for recent papers relevant to a query.",
        "input_schema": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "PubMed search query"},
                "max_results": {"type": "integer", "default": 5},
            },
            "required": ["query"],
        },
    },
]


def _dispatch_tool(name: str, tool_input: dict[str, Any]) -> Any:
    """Execute the named tool and return a JSON-serialisable result."""
    if name == "load_count_matrix":
        result = load_count_matrix(LoadMatrixInput(**tool_input))
        return result.model_dump()

    elif name == "run_differential_expression":
        result = run_differential_expression(DiffExpInput(**tool_input))
        return result.model_dump()

    elif name == "plot_volcano":
        from .schemas import DEGene
        de_list = [DEGene(**g) for g in tool_input.get("de_results", [])]
        inp = PlotVolcanoInput(
            de_results=de_list,
            fc_threshold=tool_input.get("fc_threshold", 1.0),
            pval_threshold=tool_input.get("pval_threshold", 0.05),
        )
        result = plot_volcano(inp)
        return result.model_dump()

    elif name == "plot_pca":
        result = plot_pca(PlotPCAInput(**tool_input))
        return result.model_dump()

    elif name == "run_enrichment":
        result = run_enrichment(EnrichmentInput(**tool_input))
        return result.model_dump()

    elif name == "query_ncbi":
        result = query_ncbi(NCBIInput(**tool_input))
        return result.model_dump()

    elif name == "search_literature":
        result = search_literature(LiteratureInput(**tool_input))
        return result.model_dump()

    else:
        raise ValueError(f"Unknown tool: {name}")


async def run_agent(
    user_message: str,
    file_path: str | None = None,
    metadata_path: str | None = None,
) -> AsyncGenerator[str, None]:
    """Run the agent loop, yielding SSE-formatted event strings.

    Event types:
      {"type": "text", "content": "..."}
      {"type": "tool_call", "tool": "...", "input": {...}}
      {"type": "tool_result", "tool": "...", "result": {...}, "duration_ms": N}
      {"type": "done", "manifest_path": "..."}
      {"type": "error", "message": "..."}
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        yield f"data: {json.dumps({'type': 'error', 'message': 'ANTHROPIC_API_KEY not set'})}\n\n"
        return

    client = anthropic.AsyncAnthropic(api_key=api_key)
    manifest = RunManifest()

    if file_path:
        manifest.add_input_file("counts", file_path)
    if metadata_path:
        manifest.add_input_file("metadata", metadata_path)

    # Inject file paths into user message context
    context = user_message
    if file_path:
        context += f"\n\n[Counts file: {file_path}]"
    if metadata_path:
        context += f"\n[Metadata file: {metadata_path}]"

    messages: list[dict[str, Any]] = [{"role": "user", "content": context}]
    max_iterations = 12

    for _ in range(max_iterations):
        # Stream from Claude
        accumulated_text = ""
        tool_uses: list[dict[str, Any]] = []
        stop_reason = "end_turn"

        async with client.messages.stream(
            model="claude-sonnet-4-6",
            max_tokens=4096,
            system=SYSTEM_PROMPT,
            tools=TOOL_DEFINITIONS,
            messages=messages,
        ) as stream:
            async for event in stream:
                if event.type == "content_block_delta":
                    if hasattr(event.delta, "text"):
                        accumulated_text += event.delta.text
                        yield f"data: {json.dumps({'type': 'text', 'content': event.delta.text})}\n\n"
                elif event.type == "message_delta":
                    if hasattr(event.delta, "stop_reason"):
                        stop_reason = event.delta.stop_reason or "end_turn"

            # Get the full message for tool use blocks
            final_msg = await stream.get_final_message()

        # Collect tool use blocks
        for block in final_msg.content:
            if block.type == "tool_use":
                tool_uses.append({"id": block.id, "name": block.name, "input": block.input})

        if stop_reason != "tool_use" or not tool_uses:
            break

        # Add assistant message to history
        messages.append({"role": "assistant", "content": final_msg.content})

        # Execute each tool
        tool_results: list[dict[str, Any]] = []
        for tu in tool_uses:
            yield f"data: {json.dumps({'type': 'tool_call', 'tool': tu['name'], 'input': tu['input']})}\n\n"

            t0 = time.perf_counter()
            try:
                result = await asyncio.to_thread(_dispatch_tool, tu["name"], tu["input"])
                duration_ms = (time.perf_counter() - t0) * 1000
                manifest.record_tool_call(tu["name"], tu["input"], result, duration_ms)

                # For image results, don't send the full b64 in the log event
                display_result = result
                if isinstance(result, dict) and "image_b64" in result:
                    display_result = {**result, "image_b64": f"[PNG, {len(result['image_b64'])} chars b64]"}

                yield f"data: {json.dumps({'type': 'tool_result', 'tool': tu['name'], 'result': display_result, 'duration_ms': round(duration_ms, 1)})}\n\n"

                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu["id"],
                    "content": json.dumps(result),
                })
            except Exception as exc:
                duration_ms = (time.perf_counter() - t0) * 1000
                error_msg = str(exc)
                yield f"data: {json.dumps({'type': 'tool_result', 'tool': tu['name'], 'result': {'error': error_msg}, 'duration_ms': round(duration_ms, 1)})}\n\n"
                tool_results.append({
                    "type": "tool_result",
                    "tool_use_id": tu["id"],
                    "content": json.dumps({"error": error_msg}),
                    "is_error": True,
                })

        messages.append({"role": "user", "content": tool_results})

    manifest_path = manifest.save()
    yield f"data: {json.dumps({'type': 'done', 'manifest_path': manifest_path})}\n\n"
