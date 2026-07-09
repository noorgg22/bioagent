"""Shared pytest fixtures — absolute paths to sample data."""

from pathlib import Path
import pytest

# Repo root is 2 levels up from backend/tests/
REPO_ROOT = Path(__file__).parent.parent.parent
DATA_DIR = REPO_ROOT / "data" / "sample"


@pytest.fixture
def counts_path() -> str:
    return str(DATA_DIR / "counts.csv")


@pytest.fixture
def meta_path() -> str:
    return str(DATA_DIR / "metadata.csv")
