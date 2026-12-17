"""Portable JSON, hashing, and immutable artifact helpers."""
from __future__ import annotations
import hashlib
import json
import os
import tempfile
from datetime import datetime, timezone
from importlib.metadata import version
from pathlib import Path
import numpy as np
import pandas as pd


def plain(value):
    """Convert numerical objects to strict JSON; unavailable numbers become null."""
    if isinstance(value, dict):
        return {str(k): plain(v) for k, v in value.items()}
    if isinstance(value, (list, tuple, np.ndarray)):
        return [plain(v) for v in value]
    if isinstance(value, (pd.Timestamp, datetime)):
        return value.isoformat()
    if isinstance(value, (np.integer,)):
        return int(value)
    if isinstance(value, (np.bool_,)):
        return bool(value)
    if isinstance(value, (np.floating, float)):
        return float(value) if np.isfinite(value) else None
    if value is pd.NA or value is pd.NaT:
        return None
    return value


def hash_object(value) -> str:
    """Deterministic cache identity for JSON-compatible configuration."""
    return hashlib.sha256(json.dumps(plain(value), sort_keys=True, allow_nan=False).encode()).hexdigest()


def atomic_json(path: Path, data: dict) -> None:
    """Replace a manifest only after the complete next version has been written."""
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix='.save-', dir=path.parent)
    try:
        with os.fdopen(fd, 'w') as out:
            json.dump(plain(data), out, indent=2, allow_nan=False)
            out.flush()
            os.fsync(out.fileno())
        os.replace(temporary, path)
    finally:
        Path(temporary).unlink(missing_ok=True)


def now() -> str:
    """UTC timestamp for manifests, never for retail-day grouping."""
    return datetime.now(timezone.utc).isoformat()


def environment() -> dict:
    """Record the actual numerical and app environment."""
    import platform
    names = ['streamlit', 'duckdb', 'pandas', 'numpy', 'scipy', 'statsmodels', 'plotly', 'openpyxl']
    return {'python': platform.python_version(), 'packages': {n: version(n) for n in names}}


def implementation_hash() -> str:
    """Invalidate cached numerical outputs when package code or dependencies change."""
    files = {p.name: hashlib.sha256(p.read_bytes()).hexdigest() for p in Path(__file__).parent.glob('*.py')}
    return hash_object({'source': files, 'environment': environment()})
