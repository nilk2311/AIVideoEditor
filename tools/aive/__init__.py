"""Shared helpers for AI Video Editor tools."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
CACHE = ROOT / ".cache"
PROJECTS = ROOT / "projects"
OUTPUT = ROOT / "output"
