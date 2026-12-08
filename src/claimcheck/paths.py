"""Repository paths shared by every module (the repo root holds data/, policy/, reports/, results/)."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
