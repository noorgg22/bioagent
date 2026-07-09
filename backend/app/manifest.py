"""Reproducibility manifest — records every run's inputs, tool calls, and outputs."""

from __future__ import annotations

import hashlib
import importlib.metadata
import json
import os
import time
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


TRACKED_PACKAGES = [
    "pydeseq2", "gseapy", "pandas", "numpy", "scipy",
    "matplotlib", "biopython", "anthropic", "fastapi",
]


def _pkg_version(pkg: str) -> str:
    try:
        return importlib.metadata.version(pkg)
    except importlib.metadata.PackageNotFoundError:
        return "not-installed"


def _hash_file(path: str) -> str:
    try:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            h.update(f.read())
        return h.hexdigest()[:16]
    except OSError:
        return ""


@dataclass
class ToolCallRecord:
    tool: str
    params: dict[str, Any]
    result_summary: str
    result_hash: str
    duration_ms: float
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


@dataclass
class RunManifest:
    run_id: str = field(default_factory=lambda: str(uuid.uuid4()))
    timestamp: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    inputs: dict[str, Any] = field(default_factory=dict)
    tool_calls: list[ToolCallRecord] = field(default_factory=list)
    library_versions: dict[str, str] = field(default_factory=dict)
    output_summary: dict[str, Any] = field(default_factory=dict)

    def __post_init__(self) -> None:
        self.library_versions = {p: _pkg_version(p) for p in TRACKED_PACKAGES}

    def add_input_file(self, label: str, path: str) -> None:
        self.inputs[label] = {"path": path, "sha256": _hash_file(path)}

    def record_tool_call(
        self,
        tool: str,
        params: dict[str, Any],
        result_obj: Any,
        duration_ms: float,
    ) -> None:
        result_str = json.dumps(result_obj, default=str)[:200]
        result_hash = hashlib.sha256(result_str.encode()).hexdigest()[:16]
        self.tool_calls.append(
            ToolCallRecord(
                tool=tool,
                params=params,
                result_summary=result_str,
                result_hash=result_hash,
                duration_ms=round(duration_ms, 1),
            )
        )

    def save(self, directory: str = "manifests") -> str:
        """Write manifest JSON and return the file path."""
        Path(directory).mkdir(parents=True, exist_ok=True)
        path = os.path.join(directory, f"run_{self.run_id[:8]}.json")
        data = {
            "run_id": self.run_id,
            "timestamp": self.timestamp,
            "inputs": self.inputs,
            "library_versions": self.library_versions,
            "tool_calls": [
                {
                    "tool": tc.tool,
                    "params": tc.params,
                    "result_summary": tc.result_summary,
                    "result_hash": tc.result_hash,
                    "duration_ms": tc.duration_ms,
                    "timestamp": tc.timestamp,
                }
                for tc in self.tool_calls
            ],
            "output_summary": self.output_summary,
        }
        with open(path, "w") as f:
            json.dump(data, f, indent=2, default=str)
        return path
