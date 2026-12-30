"""Load the versioned Phase 0 catalog and approved planning constraints."""

import json
from functools import lru_cache
from pathlib import Path

# The backend-local copy is included by the Vercel API service. Keep it in
# byte-for-byte sync with the repository's canonical data/seeds/v1 catalog.
SEEDS = Path(__file__).resolve().parents[2] / "data" / "seeds" / "v1"


@lru_cache
def seed(name):
    """Read one versioned seed file; callers treat the returned data as immutable."""
    with (SEEDS / (name + ".json")).open(encoding="utf-8") as stream:
        return json.load(stream)


@lru_cache
def crops():
    """Index eleven source crop records by stable slug."""
    return {crop["slug"]: crop for crop in seed("crops")}


def stage_at(crop, offset):
    """Resolve a month using the source calendar's most sensitive overlapping stage."""
    overlap = [stage for stage in crop["stages"]
               if stage["start_month_offset"] < offset + 1 and stage["end_month_offset"] > offset]
    return max(overlap, key=lambda stage: len(stage["hazards"]), default=crop["stages"][-1])
