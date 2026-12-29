"""Enumerate feasible crop rotations using FIFO BFS and rank with a binary heap."""

from collections import Counter, deque
from dataclasses import dataclass
from heapq import heapify, heappop

from .catalog import crops, seed

SEASONS = ("kharif", "rabi")


@dataclass(frozen=True)
class Budget:
    """Approved slot seasons, farmer-selected tiers, and whole-cycle depth cap."""

    start_season: str
    tiers: tuple
    cycle_cap_mm: float
    previous_crop: str | None = None

    def season(self, slot):
        return SEASONS[(SEASONS.index(self.start_season) + slot) % 2]

    def season_cap(self, slot):
        return seed("water-tiers")["limits_mm"][self.season(slot)][self.tiers[slot]]

    def crop_year(self, slot):
        return (SEASONS.index(self.start_season) + slot) // 2

    def span(self, slot, slug):
        """Return a half-open absolute month interval for the crop's source calendar."""
        crop = crops()[slug]
        start = self.crop_year(slot) * 12 + crop["sow_month"] - 1
        length = (crop["harvest_month"] - crop["sow_month"]) % 12 or 12
        return start, start + length


def step_violations(prefix, slug, slot, budget, water_used):
    """Return all irreversible violations introduced by a single crop."""
    crop = crops()[slug]
    rules = []
    if crop["season"] != budget.season(slot):
        rules.append("season_mismatch")
    previous = prefix[-1] if prefix else budget.previous_crop
    if previous and crops()[previous]["family"] == crop["family"]:
        rules.append("adjacent_same_family")
    if prefix and budget.span(slot - 1, prefix[-1])[1] > budget.span(slot, slug)[0]:
        rules.append("calendar_overlap")
    if crop["water_need_mm"] > budget.season_cap(slot):
        rules.append("season_water_cap")
    if water_used + crop["water_need_mm"] > budget.cycle_cap_mm:
        rules.append("cycle_water_cap")
    builders = seed("water-tiers")["soil_builders"]
    if slot >= 3 and not any(item in builders for item in (*prefix[-3:], slug)):
        rules.append("soil_builder_four_slot_window")
    return rules


def violations(sequence, budget):
    """Evaluate all constraints on an entered farmer sequence without discarding it."""
    total = 0
    result = []
    if len(sequence) != len(budget.tiers):
        result.append({"slot": None, "codes": ["season_count"]})
    for slot, slug in enumerate(sequence[:len(budget.tiers)]):
        codes = step_violations(sequence[:slot], slug, slot, budget, total)
        if codes:
            result.append({"slot": slot + 1, "codes": codes})
        total += crops()[slug]["water_need_mm"]
    return result


def enumerate_rotations(budget):
    """Enumerate every feasible leaf and count accepted prefixes and rejected branches."""
    queue = deque([((), 0)])
    valid, pruned = [], Counter()
    visited = expanded = 0
    options = {
        season: sorted(slug for slug, crop in crops().items() if crop["season"] == season)
        for season in SEASONS
    }
    while queue:
        prefix, used = queue.popleft()
        visited += 1
        slot = len(prefix)
        if slot == len(budget.tiers):
            valid.append(prefix)
            continue
        expanded += 1
        for slug in options[budget.season(slot)]:
            rules = step_violations(prefix, slug, slot, budget, used)
            if rules:
                pruned.update(rules)
            else:
                queue.append(((*prefix, slug), used + crops()[slug]["water_need_mm"]))
    return valid, {
        "visited": visited, "expanded": expanded, "valid": len(valid), "pruned_by_rule": dict(sorted(pruned.items())),
        "complete": True, "seasons": [budget.season(slot) for slot in range(len(budget.tiers))],
        "season_caps_mm": [budget.season_cap(slot) for slot in range(len(budget.tiers))],
        "cycle_cap_mm": budget.cycle_cap_mm, "water_tier_version": seed("water-tiers")["version"],
        "soil_builders": seed("water-tiers")["soil_builders"],
        "explanation": "Breadth-first search visits prefixes in slot order and removes branches that already break a rule.",
    }


def rank(scores, count=10):
    """Pop the highest scoring candidates with reproducible lexicographic ties."""
    heap = [(-score, sequence) for sequence, score in scores.items()]
    heapify(heap)
    ordered = []
    for _ in range(min(count, len(heap))):
        cost, sequence = heappop(heap)
        ordered.append({"crops": sequence, "score": -cost})
    return ordered
