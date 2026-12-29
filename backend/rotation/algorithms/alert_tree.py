"""Fit and verify interpretable trees against the Android alert-rule oracle."""

from dataclasses import dataclass
from functools import lru_cache
from itertools import product
from operator import ge, le

import numpy as np
from sklearn.tree import DecisionTreeClassifier

from .catalog import seed, stage_at
from .scoring import DOWNGRADE

VERSION = "android-alert-rules-v1"
HISTORICAL = ("none", "moderate", "high", "critical")
FORECAST = ("none", "watch", "high")
ACTIONS = {
    "heat": "Check crop-stage exposure and field moisture with a local agricultural expert.",
    "frost": "Check the local forecast and crop-stage protection with a local agricultural expert.",
    "drought": "Review historical dry-spell exposure and water access with a local agricultural expert.",
    "water_deficit": "Review the historical rain and reference ET balance with a local agricultural expert.",
    "waterlogging": "Inspect field drainage with a local agricultural expert.",
    "soil_drying": "Check in-field soil moisture with a local agricultural expert.",
    "heavy_rain": "Check access and drainage with a local agricultural expert.",
    "wind": "Check local wind conditions and field equipment with a local agricultural expert.",
}
OPERATORS = {">=": ge, "<=": le}
LABELS = {
    "min_c": "Minimum temperature (°C)", "max_c": "Maximum temperature (°C)",
    "rain_mm": "Forecast rain (mm)", "rain_probability_pct": "Rain probability (%)",
    "wind_kmh": "Maximum wind (km/h)", "weighted_heat_days": "Stage-adjusted historical heat days",
    "dry_spell_probability": "Historical dry-spell probability", "deficit_mm": "Historical water deficit (mm)",
    "frost_days": "Historical frost days", "hardiness": "Catalog frost tolerance",
    "extreme_rain_days": "Historical extreme-rain days", "soil_anomaly": "Historical root-wetness anomaly",
    "sensitive_stage": "Growth stage is sensitive", "rainfed": "Field is rainfed",
    "slow_draining": "Soil is slow-draining", "unknown_soil": "Soil class is unknown",
    "water_downgrade": "Severity reduction for water access",
}
BOOLEAN_FIELDS = {"sensitive_stage", "rainfed", "slow_draining", "unknown_soil"}


@dataclass(frozen=True)
class Predicate:
    """A numeric threshold predicate and its user-readable description."""

    field: str
    operator: str
    threshold: float

    def check(self, row):
        return OPERATORS[self.operator](row[self.field], self.threshold)

    def describe(self):
        return {"field": self.field, "label": LABELS[self.field], "operator": self.operator, "threshold": self.threshold}


@dataclass(frozen=True)
class Rule:
    """A finite threshold partition and the source severity oracle."""

    predicates: tuple
    samples: dict
    oracle: object
    labels: tuple


def around(limits):
    """Include exact and adjacent values for every inclusive source threshold."""
    return sorted({value + offset for value in limits for offset in (-.001, 0, .001)})


def bands(value, limits, operator):
    return sum(OPERATORS[operator](value, limit) for limit in limits)


def rules():
    """Construct independent rule functions and their finite training boundaries."""
    data = seed("thresholds")
    old, live = data["historical"], data["forecast"]
    yes = (0, 1)

    def single(field, limits, operator, *, labels=FORECAST):
        return Rule(tuple(Predicate(field, operator, limit) for limit in limits),
                    {field: around(limits)}, lambda row: bands(row[field], limits, operator), labels)

    def historical(name, field, limits, extra, oracle, operator=">="):
        features = [
            *(Predicate(field, operator, limit) for limit in limits),
            *(Predicate(key, ">=", limit) for key, values in extra.items() for limit in values[1:]),
        ]
        return ("historical", name), Rule(tuple(features), {field: around(limits), **extra}, oracle, HISTORICAL)

    frost = live["frost_min_c"]
    heat = live["heat_max_c"]
    wind = live["wind_kmh"]
    rain = live["heavy_rain_mm"]
    chance = live["min_rain_probability_pct"]
    return {
        ("forecast", "frost"): single("min_c", frost, "<="),
        ("forecast", "heat"): single("max_c", heat, ">="),
        ("forecast", "wind"): single("wind_kmh", wind, ">="),
        ("forecast", "heavy_rain"): Rule(
            (Predicate("rain_mm", ">=", rain[0]), Predicate("rain_mm", ">=", rain[1]),
             Predicate("rain_probability_pct", ">=", chance)),
            {"rain_mm": around(rain), "rain_probability_pct": around([chance])},
            lambda row: bands(row["rain_mm"], rain, ">=") if row["rain_probability_pct"] >= chance else 0,
            FORECAST,
        ),
        **dict([
            historical("heat", "weighted_heat_days", old["heat"], {"sensitive_stage": yes},
                       lambda row: max(0, bands(row["weighted_heat_days"], old["heat"], ">=") -
                                       (0 if row["sensitive_stage"] else 2))),
            historical("drought", "dry_spell_probability", old["drought"],
                       {"sensitive_stage": yes, "rainfed": yes},
                       lambda row: bands(row["dry_spell_probability"], old["drought"], ">=")
                       if row["sensitive_stage"] and row["rainfed"] else 0),
            historical("water_deficit", "deficit_mm", old["deficit"],
                       {"sensitive_stage": yes, "water_downgrade": (0, 1, 2)},
                       lambda row: max(0, bands(row["deficit_mm"], old["deficit"], ">=") - row["water_downgrade"])
                       if row["sensitive_stage"] else 0),
            historical("frost", "frost_days", old["frost"], {"hardiness": (1, 2, 3, 4, 5), "sensitive_stage": yes},
                       lambda row: bands(row["frost_days"], old["frost"], ">=")
                       if row["hardiness"] < 4 and (row["hardiness"] <= 2 or row["sensitive_stage"]) else 0),
            historical("waterlogging", "extreme_rain_days", old["waterlog"],
                       {"slow_draining": yes, "unknown_soil": yes, "sensitive_stage": yes},
                       lambda row: bands(row["extreme_rain_days"], old["waterlog"], ">=")
                       if row["slow_draining"] else
                       max(0, bands(row["extreme_rain_days"], old["waterlog"], ">=") - 1)
                       if row["unknown_soil"] and row["sensitive_stage"] else 0),
        ]),
        ("historical", "soil_drying"): single("soil_anomaly", old["soil"], "<=", labels=HISTORICAL),
    }


@lru_cache
def fitted(mode, hazard):
    """Train on complete finite partitions and assert equality to every source-rule case."""
    rule = rules()[(mode, hazard)]
    rows = [dict(zip(rule.samples, values)) for values in product(*rule.samples.values())]
    matrix = [[predicate.check(row) for predicate in rule.predicates] for row in rows]
    expected = [rule.oracle(row) for row in rows]
    tree = DecisionTreeClassifier(random_state=314).fit(matrix, expected)
    if not np.array_equal(tree.predict(matrix), expected):
        raise RuntimeError(f"Alert tree disagreed with rule: {mode}/{hazard}")
    return rule, tree, len(rows)


def structure(mode, hazard):
    """Return JSON-ready split/leaf nodes without model internals or unsafe instructions."""
    rule, tree, case_count = fitted(mode, hazard)
    raw = tree.tree_
    nodes = []
    for index in range(raw.node_count):
        feature = int(raw.feature[index])
        if feature >= 0:
            nodes.append({"id": index, "predicate": rule.predicates[feature].describe(),
                          "if_false": int(raw.children_left[index]), "if_true": int(raw.children_right[index])})
        else:
            severity = rule.labels[int(tree.classes_[int(np.argmax(raw.value[index][0]))])]
            nodes.append({"id": index, "severity": severity})
    return {"mode": mode, "hazard": hazard, "version": VERSION, "rule_cases_verified": case_count, "nodes": nodes}


def explain(mode, hazard, values):
    """Return the actual sklearn decision path, or mark this hazard unavailable."""
    rule, tree, _ = fitted(mode, hazard)
    missing = [field for field in rule.samples if values.get(field) is None]
    base = {"version": VERSION, "mode": mode, "hazard": hazard}
    if missing:
        return {**base, "status": "unavailable", "missing": missing}
    vector = [[predicate.check(values) for predicate in rule.predicates]]
    severity = rule.labels[int(tree.predict(vector)[0])]
    path = []
    for index in tree.decision_path(vector).indices:
        feature = int(tree.tree_.feature[index])
        if feature >= 0:
            predicate = rule.predicates[feature]
            path.append({
                "node": int(index), **predicate.describe(), "observed": values[predicate.field],
                "matched": bool(vector[0][feature]),
            })
    reasons = []
    for step in path:
        if step["field"] in BOOLEAN_FIELDS:
            reasons.append(f'{step["label"]}: {"yes" if step["matched"] else "no"}')
        else:
            relation = {(">=", True): "at least", (">=", False): "below",
                        ("<=", True): "at most", ("<=", False): "above"}
            reasons.append(f'{step["label"]} {step["observed"]:g} is {relation[(step["operator"], step["matched"])]} {step["threshold"]:g}')
    return {**base, "status": "ready", "severity": severity, "values": values, "path": path, "reasons": reasons,
            "leaf": int(tree.apply(vector)[0]), "action": ACTIONS[hazard] if severity != "none" else None}


def history_alerts(sequence, budget, profile, soil, access, catalog):
    """Evaluate crop-month historical risks and summarize missing inputs separately."""
    alerts, missing = [], set()
    for slot, slug in enumerate(sequence):
        crop = catalog[slug]
        start, end = budget.span(slot, slug)
        for offset, absolute in enumerate(range(start, end)):
            month = absolute % 12 + 1
            metric = profile.get(month, {})
            stage = stage_at(crop, offset)
            hazards = stage["hazards"]
            tolerant = crop["heat_tolerance"] >= 4
            observed_heat = metric.get("severe_heat_days" if tolerant else "heat_days")
            inputs = {
                "heat": {"weighted_heat_days": observed_heat * (2 if "heat" in hazards and not tolerant else 1)
                         if observed_heat is not None else None,
                         "observed_heat_days": observed_heat, "day_threshold_c": 40 if tolerant else 35,
                         "sensitive_stage": int("heat" in hazards)},
                "drought": {"dry_spell_probability": metric.get("dry_spell_probability"),
                            "sensitive_stage": int("drought" in hazards), "rainfed": int(access == "rainfed")},
                "water_deficit": {"deficit_mm": metric.get("deficit_mm"), "water_downgrade": DOWNGRADE[access],
                                  "sensitive_stage": int("drought" in hazards)},
                "frost": {"frost_days": metric.get("frost_days"), "hardiness": crop["frost_tolerance"],
                          "sensitive_stage": int("frost" in hazards)},
                "waterlogging": {"extreme_rain_days": metric.get("extreme_rain_days"),
                                 "slow_draining": int(soil == "clay"), "unknown_soil": int(soil == "unknown"),
                                 "sensitive_stage": int("waterlogging" in hazards)},
                "soil_drying": {"soil_anomaly": metric.get("soil_anomaly")},
            }
            for hazard, values in inputs.items():
                result = explain("historical", hazard, values)
                if result["status"] == "unavailable":
                    missing.update(result["missing"])
                elif result["severity"] != "none":
                    alerts.append({**result, "source": "NASA POWER", "period": "historical",
                                   "slot": slot + 1, "crop": slug, "stage": stage["key"], "month": month})
    return {"items": alerts, "missing_inputs": sorted(missing)}


def forecast_alerts(rows, today):
    """Evaluate the independent forecast hazards for local today through day two."""
    from datetime import timedelta

    wanted = [(today + timedelta(days=offset)).isoformat() for offset in range(3)]
    by_day = {row["date"]: row for row in rows}
    results = []
    for day in wanted:
        row = by_day.get(day, {})
        for hazard in ("heat", "frost", "heavy_rain", "wind"):
            rule, _, _ = fitted("forecast", hazard)
            result = explain("forecast", hazard, {name: row.get(name) for name in rule.samples})
            if result.get("severity") != "none":
                results.append({**result, "date": day, "source": "Open-Meteo", "period": "forecast"})
    return results
