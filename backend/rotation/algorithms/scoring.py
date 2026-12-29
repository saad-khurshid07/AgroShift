"""Port Android rotation suitability subscores with explicit missing evidence."""

from statistics import mean

from .catalog import crops, seed, stage_at

STRESS = {"rainfed": 1., "canal": .65, "tubewell": .35, "both": .35}
DOWNGRADE = {"rainfed": 0, "canal": 1, "tubewell": 2, "both": 2}
EROSION = {"unknown": 1., "sandy": 1., "loam": 1., "clay": .75, "silt": 1.25}
ROOT = {"shallow": 33, "medium": 67, "deep": 100}


def clamp(value, high=100.):
    return max(0., min(high, value))


def scale(value):
    return clamp((value - 1) * 25)


def drought(month):
    """Combine historical deficit and dry spell probability using the source weights."""
    names = ("et0_mm", "deficit_mm", "dry_spell_probability")
    if any(month.get(name) is None for name in names):
        return None
    et, deficit, dry = (month[name] for name in names)
    return .65 * (clamp(deficit / et, 1) if et else 0) + .35 * clamp(dry, 1)


class Scorer:
    """Precompute crop/month evidence, then score many valid sequences against it."""

    def __init__(self, profile, water_access, soil, budget):
        self.budget = budget
        self.water_access = water_access
        self.soil = soil
        self.evidence = {}
        for slug, crop in crops().items():
            length = (crop["harvest_month"] - crop["sow_month"]) % 12 or 12
            months = []
            for offset in range(length):
                month = (crop["sow_month"] + offset - 1) % 12 + 1
                climate = profile.get(month, {})
                stage = stage_at(crop, offset)
                hazards = stage["hazards"]
                heat_key = "severe_heat_days" if crop["heat_tolerance"] >= 4 else "heat_days"
                dry = drought(climate)
                risks = [
                    (clamp(climate[key] / 7, 1) if climate.get(key) is not None else None, crop[tolerance])
                    for hazard, key, tolerance in (("heat", heat_key, "heat_tolerance"),
                                                   ("frost", "frost_days", "frost_tolerance"))
                    if hazard in hazards
                ]
                if "drought" in hazards:
                    risks.append((dry, crop["drought_tolerance"]))
                risk = (
                    mean(value * (6 - tolerance) / 5 for value, tolerance in risks)
                    if risks and all(value is not None for value, _ in risks) else None
                )
                months.append((dry, bool(risks), risk))
            self.evidence[slug] = months

    def components(self, sequence, *, detailed=False):
        """Return subscores, catalog demand and evidence gaps before objective weights."""
        catalog = crops()
        unique = [catalog[slug] for slug in dict.fromkeys(sequence)]
        ordered = [catalog[slug] for slug in sequence]
        water_need = sum(crop["water_need_mm"] for crop in ordered)
        evidence = [row for slug in sequence for row in self.evidence[slug]]
        stress = [row[0] for row in evidence]
        risks = [row[2] for row in evidence if row[1]]
        years = len(self.budget.tiers) / 2
        demand = 100 - clamp(water_need / years / 800 * 100)
        water = None
        if all(value is not None for value in stress):
            supply = 100 * (1 - mean(stress) * STRESS[self.water_access])
            tolerance = mean(scale(crop["drought_tolerance"]) for crop in ordered)
            water = .40 * supply + .30 * tolerance + .30 * demand
        climate = None
        if all(value is not None for value in risks):
            climate = 100 * (1 - (mean(risks) if risks else 0))
        soil = mean(
            .30 * scale(crop["ground_cover"]) + .30 * scale(crop["residue"]) +
            .25 * (100 if crop["nitrogen_fixing"] else 0) + .15 * ROOT[crop["root_depth"]]
            for crop in unique
        )
        months_occupied = set()
        for slot, slug in enumerate(sequence):
            start, end = self.budget.span(slot, slug)
            months_occupied.update(range(start, end))
        bare_share = 1 - min(1., len(months_occupied) / (12 * years))
        bare_score = clamp(100 - 100 * bare_share * EROSION[self.soil])
        erosion = (.40 * mean(scale(crop["erosion_protection"]) for crop in unique) +
                   .30 * mean(scale(crop["ground_cover"]) for crop in unique) + .30 * bare_score)
        families = [crop["family"] for crop in ordered]
        transitions = (sum(a != b for a, b in zip(families, families[1:])) / (len(families) - 1)
                       if len(families) > 1 else 0)
        pest = .65 * clamp(len(set(families)) / 4 * 100) + .35 * transitions * 100
        income = mean(.75 * scale(crop["income_level"]) + .25 * (100 if crop["role"] in ("cash", "forage") else 75)
                      for crop in unique)
        scores = {"water": water, "climate": climate, "soil": soil, "erosion": erosion, "pest": pest, "income": income}
        result = {
            "subscores": scores, "missing_evidence": [key for key, value in scores.items() if value is None],
            "cycle_water_demand_mm": water_need,
            "equipment_penalty": sum(crop["special_equipment"] for crop in ordered) / len(ordered) *
            seed("scoring")["equipment_penalty_max"],
        }
        if detailed:
            result["steps"] = [
                {"season": self.budget.season(slot), "crop": slug, "water_demand_mm": catalog[slug]["water_need_mm"],
                 "limit_mm": self.budget.season_cap(slot), "sow_month": catalog[slug]["sow_month"],
                 "harvest_month": catalog[slug]["harvest_month"]}
                for slot, slug in enumerate(sequence)
            ]
        return result


def goal_weights(keys, priorities):
    """Return the original search weights, including the derived climate weight."""
    config = seed("scoring")["goal_weights"]
    weights = {key: config["selected" if key in priorities else "other"] if priorities else config["neutral"]
               for key in keys}
    weights["climate"] = (weights["water"] + weights["soil"]) / 2
    return weights


def objective(components, priorities):
    """Return weighted score and applied weights, or no score when climate evidence is missing."""
    scores = components["subscores"]
    weights = goal_weights(scores, priorities)
    if components["missing_evidence"]:
        return None, weights, {}
    total = sum(weights.values())
    contributions = {key: value * weights[key] / total for key, value in scores.items()}
    return clamp(sum(contributions.values()) - components["equipment_penalty"]), weights, contributions
