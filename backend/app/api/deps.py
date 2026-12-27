"""API dependencies. DB path via EEIP_DB env var (default: eeip/data/eeip.db)."""
from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path

from app.data.cache import SnapshotStore

DEFAULT_DB = Path(__file__).resolve().parents[3] / "data" / "eeip.db"


@lru_cache(maxsize=1)
def get_store() -> SnapshotStore:
    return SnapshotStore(os.environ.get("EEIP_DB", str(DEFAULT_DB)))
