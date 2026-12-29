"""Run the versioned Phase 2 engine without depending on HTTP or database state."""

from datetime import date

from .algorithms import clustering, genetic, knn
from .algorithms.alert_tree import history_alerts
from .algorithms.catalog import crops
from .algorithms.features import VERSION, monthly_profile, scenario
from .algorithms.scoring import Scorer, objective
from .algorithms.search import Budget, enumerate_rotations, rank, violations

ENGINE_VERSION = "rotation-v1"
GUIDANCE = "Check these results with a local agricultural expert."
GOALS = {"water_saver": ("water",), "soil_builder": ("soil",)}
EMPTY = {"status": "unavailable", "crops": [], "score": None}


def budget_for(inputs):
    return Budget(inputs["start_season"], tuple(inputs["season_water_tiers"]), inputs["cycle_water_cap_mm"],
                  inputs.get("previous_crop"))


def current_sequence(inputs):
    current = tuple(inputs.get("current") or ())
    return current * 4 if len(current) == 2 else current


def describe(sequence, *, scorer, budget, profile, inputs, goal):
    """Expose a rotation, its common comparison score, its ranking objective and evidence."""
    details = scorer.components(sequence, detailed=True)
    ranking, weights, contributions = objective(details, goal)
    common, common_weights, common_contributions = objective(details, tuple(inputs["priorities"]))
    checks = violations(sequence, budget)
    return {
        **details, "status": "ready" if common is not None else "insufficient_evidence",
        "crops": sequence, "score": common, "objective_score": ranking,
        "weights": common_weights, "contributions": common_contributions, "objective_weights": weights,
        "objective_contributions": contributions, "constraint_violations": checks,
        "fit": None if common is None else "good" if common >= 70 else "okay" if common >= 50 else "risky",
        "historical_risks": history_alerts(sequence, budget, profile, inputs["soil"], inputs["water_access"], crops()),
    }


def baseline(history, recent, inputs, table=None):
    """Return the comparison and all five course algorithm traces."""
    budget = budget_for(inputs)
    if table:
        profile = {int(k): v for k, v in table["profile"].items()}
        monthly = table["months"]
    else:
        profile, monthly = monthly_profile(history)
    scorer = Scorer(profile, inputs["water_access"], inputs["soil"], budget)
    feasible, search = enumerate_rotations(budget)
    scores = {kind: {} for kind in GOALS}
    for sequence in feasible:
        details = scorer.components(sequence)
        if details["missing_evidence"]:
            continue
        for kind, goal in GOALS.items():
            scores[kind][sequence] = objective(details, goal)[0]
    heaps = {kind: rank(values) for kind, values in scores.items()}
    sequence = current_sequence(inputs)
    current = (describe(sequence, scorer=scorer, budget=budget, profile=profile,
                        inputs=inputs, goal=tuple(inputs["priorities"])) if sequence else
               {**EMPTY, "reason": "current_rotation_not_entered"})
    variants = [{"kind": "current", **current}]
    for kind, goal in GOALS.items():
        if heaps[kind]:
            detail = describe(tuple(heaps[kind][0]["crops"]), scorer=scorer, budget=budget,
                              profile=profile, inputs=inputs, goal=goal)
        else:
            detail = {**EMPTY, "reason": "insufficient_climate_evidence" if feasible else "no_feasible_rotation"}
        current_score, variant_score = current["score"], detail["score"]
        current_water, variant_water = current.get("cycle_water_demand_mm"), detail.get("cycle_water_demand_mm")
        variants.append({
            "kind": kind, **detail,
            "delta_from_current_score": variant_score - current_score if None not in (variant_score, current_score) else None,
            "delta_from_current_water_mm": variant_water - current_water if None not in (variant_water, current_water) else None,
        })
    search["scored_leaves"] = len(scores["water_saver"])
    search["unscored_leaves"] = len(feasible) - search["scored_leaves"]
    return {
        "engine_version": ENGINE_VERSION, "feature_version": VERSION,
        "source": "NASA POWER", "soil_basis": inputs["soil"], "expert_guidance": GUIDANCE,
        "status": "ready" if heaps["water_saver"] else "partial", "variants": variants,
        "historical_months": monthly, "monthly_profile": profile,
        "trace": {
            "knn": knn.analogs(history, recent, date.fromisoformat(inputs["analogs_through"])),
            "kmeans": clustering.clusters(history),
            "bfs": search,
            "heap": {kind: {"top": rows, "criterion": f"Android weighted score, {GOALS[kind][0]} priority",
                            "tie_break": "lexicographic crop sequence"} for kind, rows in heaps.items()},
            "genetic": {kind: genetic.refine(scores[kind], heaps[kind]) for kind in GOALS},
        },
    }


def what_if(history, latitude, inputs, prior, shift):
    """Stress-test the exact baseline variants against modified weather, keeping observed data intact."""
    budget = budget_for(inputs)
    shifted = scenario(history, latitude, shift["temperature_delta_c"], shift["rainfall_delta_pct"])
    profile, monthly = monthly_profile(shifted, reference=history)
    scorer = Scorer(profile, inputs["water_access"], inputs["soil"], budget)
    variants = []
    for option in prior["variants"]:
        sequence = tuple(option.get("crops") or ())
        kind = option["kind"]
        if not sequence:
            variants.append({"kind": kind, **EMPTY, "reason": option.get("reason", "baseline_plan_unavailable")})
            continue
        detail = describe(sequence, scorer=scorer, budget=budget, profile=profile, inputs=inputs,
                          goal=GOALS.get(kind, tuple(inputs["priorities"])))
        for alert in detail["historical_risks"]["items"]:
            alert.update(period="scenario", source="NASA POWER transformed by What-If")
        base_score = option["score"]
        variants.append({
            "kind": kind, **detail, "baseline_score": base_score,
            "delta_score": detail["score"] - base_score if None not in (detail["score"], base_score) else None,
        })
    return {
        "engine_version": ENGINE_VERSION, "feature_version": VERSION,
        "status": "ready" if any(row["score"] is not None for row in variants) else "partial",
        "source": "NASA POWER transformed by What-If", "period": "scenario", "expert_guidance": GUIDANCE,
        "scenario": shift, "variants": variants, "monthly_profile": profile,
        "rain_chart": [
            {"month": int(month), "baseline_mm": metrics.get("rain_mm"),
             "scenario_mm": profile.get(int(month), {}).get("rain_mm")}
            for month, metrics in prior["monthly_profile"].items()
        ],
        "trace": {"baseline_run": shift["baseline_run"], "recommendations_held_fixed": True},
    }
