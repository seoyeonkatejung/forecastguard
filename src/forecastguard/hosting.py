"""Resolve workspace names within a visitor's isolated hosted directory."""
from pathlib import Path

def resolve_workspace(value: str, base: Path | None = None) -> Path:
    if not value.strip():
        raise ValueError('Enter a workspace name.')
    path=Path(value.strip()).expanduser()
    if base is None:
        return path.resolve()
    base=base.resolve()
    resolved=(path if path.is_absolute() else base/path).resolve()
    if not resolved.is_relative_to(base) or resolved == base:
        raise ValueError('Choose a workspace name inside your own session.')
    return resolved
