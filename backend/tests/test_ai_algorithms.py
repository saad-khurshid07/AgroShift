from datetime import date
from itertools import product

import numpy as np
import pandas as pd
import pytest

from rotation.algorithms import clustering, genetic, knn
from rotation.algorithms.alert_tree import explain, fitted, forecast_alerts, rules
from rotation.algorithms.catalog import crops
from rotation.algorithms.features import COLUMNS, et0, frame, monthly_profile, scenario
from rotation.algorithms.scoring import Scorer, objective
from rotation.algorithms.search import Budget, enumerate_rotations, rank, violations


def rows(start, end):
    """Synthetic observations for predictable model and coverage assertions."""
    for day in pd.date_range(start, end):
        pattern = (day.year - 2017) % 9
        group, offset = divmod(pattern, 3)
        yield {
            "date": day.date().isoformat(), "T2M": 18 + 5 * group + .1 * offset,
            "T2M_MIN": 10 + 5 * group + .1 * offset, "T2M_MAX": 26 + 5 * group + .1 * offset,
            "PRECTOTCORR": 1 + 2 * group + .01 * offset, "RH2M": 30 + 15 * group + offset,
            "ALLSKY_SFC_SW_DWN": 20 + 2 * group + .1 * offset, "GWETROOT": .25 + .02 * offset,
        }


@pytest.fixture(scope="module")
def archive():
    return frame(list(rows("2017-01-01", "2025-12-31")), 31.42)


def test_hargreaves_and_scenario_leave_observations_unchanged(archive):
    first = archive.index[0]
    assert et0(first, 31.42, 20, 10, 30) > 0
    assert np.isnan(et0(first, 31.42, 20, 25, 30))
    transformed = scenario(archive, 31.42, 2, -30)
    assert transformed.iloc[0].T2M == archive.iloc[0].T2M + 2
    assert transformed.iloc[0].PRECTOTCORR == pytest.approx(.7 * archive.iloc[0].PRECTOTCORR)
    assert transformed.iloc[0].ET0 > archive.iloc[0].ET0
    profile, monthly = monthly_profile(archive)
    assert len(profile) == 12 and len(monthly) == 108
    assert archive.iloc[0].T2M == 18


def test_knn_manual_distance_order_and_matching_days(archive):
    recent = archive.loc["2021-05-01":"2021-06-30"].copy()
    recent.index = recent.index.map(lambda day: day.replace(year=2026))
    result = knn.analogs(archive, recent, date(2026, 6, 30))
    assert result["status"] == "ready" and result["k"] == 5
    assert result["neighbors"][0]["season_start_year"] == 2021
    assert result["neighbors"][0]["distance"] == pytest.approx(0)
    assert result["calendar_days"] == 61
    base = np.array(list(result["query"]["features"].values()))
    scale = np.array(result["scaler"]["scales"])
    for match in result["neighbors"]:
        value = np.array(list(match["features"].values()))
        assert match["distance"] == pytest.approx(np.linalg.norm((base - value) / scale), abs=1e-7)
    assert knn.analogs(archive, recent.assign(RH2M=np.nan), date(2026, 6, 30))["status"] == "unavailable"


def test_knn_rabi_cross_year_drops_february_29(archive):
    recent = archive.loc["2023-11-01":"2024-03-01"].copy()
    result = knn.analogs(archive, recent, date(2024, 3, 1))
    assert result["status"] == "ready" and result["season"] == "rabi"
    assert result["calendar_days"] == 121
    assert all(row["season_start_year"] < 2023 for row in result["neighbors"])


def test_cluster_rainfall_labels_and_diagnostics(archive):
    first = clustering.clusters(archive)
    assert first == clustering.clusters(archive)
    assert first["status"] == "ready" and first["k"] == 3
    assert [group["label"] for group in first["groups"]] == ["dry", "normal", "wet"]
    assert [group["years"] for group in first["groups"]] == [[2017, 2018, 2019], [2020, 2021, 2022], [2023, 2024, 2025]]
    assert set(row["k"] for row in first["diagnostics"]) == {2, 3, 4, 5}
    assert all(-1 <= row["mean_stability_ari"] <= 1 for row in first["diagnostics"])
    assert clustering.clusters(archive.assign(PRECTOTCORR=2))["status"] == "ambiguous"


def test_bfs_equals_independent_small_cartesian_oracle():
    budget = Budget("kharif", ("low", "medium", "low", "medium"), 1550)
    catalog = crops()
    actual, trace = enumerate_rotations(budget)
    expected = []
    choices = [[slug for slug, crop in catalog.items() if crop["season"] == season]
               for season in ("kharif", "rabi", "kharif", "rabi")]
    for sequence in product(*choices):
        records = [catalog[slug] for slug in sequence]
        needs = [record["water_need_mm"] for record in records]
        if max(needs) > 500 or sum(needs) > 1550:
            continue
        if not set(sequence) & {"mungbean", "chickpea", "berseem"}:
            continue
        if any(left["family"] == right["family"] for left, right in zip(records, records[1:])):
            continue
        starts = [12 * (slot // 2) + crop["sow_month"] for slot, crop in enumerate(records)]
        ends = [start + ((crop["harvest_month"] - crop["sow_month"]) % 12 or 12) for start, crop in zip(starts, records)]
        if any(end > start for end, start in zip(ends, starts[1:])):
            continue
        expected.append(sequence)
    assert actual and set(actual) == set(expected)
    assert trace["complete"] and trace["valid"] == len(expected)


def test_approved_eight_slot_caps_and_rolling_soil_builder_rule():
    valid = ("mungbean", "mustard") * 4
    budget = Budget("kharif", ("low",) * 8, 3000)
    assert violations(valid, budget) == []
    assert "cycle_water_cap" in violations(valid, Budget("kharif", ("low",) * 8, 2999))[0]["codes"]
    assert "season_water_cap" in violations(("rice", *valid[1:]), budget)[0]["codes"]
    assert "adjacent_same_family" in violations(valid, Budget("kharif", ("low",) * 8, 3000, "chickpea"))[0]["codes"]
    # Slots 1 and 6 build soil, leaving slots 2–5 without one.
    gap = ("mungbean", "mustard", "cotton", "wheat", "cotton", "chickpea", "cotton", "wheat")
    checks = violations(gap, Budget("kharif", ("high",) * 8, 8000))
    assert any(row["slot"] == 5 and "soil_builder_four_slot_window" in row["codes"] for row in checks)
    assert not enumerate_rotations(Budget("kharif", ("low",) * 8, 1))[0]


def test_heap_ties_and_genetic_reproducibility_against_exact_best():
    budget = Budget("kharif", ("high",) * 8, 6000)
    feasible, _ = enumerate_rotations(budget)
    scores = {candidate: float(index % 11) for index, candidate in enumerate(feasible)}
    ranking = rank(scores)
    assert ranking == [{"crops": candidate, "score": scores[candidate]}
                       for candidate in sorted(scores, key=lambda row: (-scores[row], row))[:10]]
    result = genetic.refine(scores, ranking)
    assert result == genetic.refine(scores, ranking)
    assert result["winner"]["crops"] in feasible
    assert result["gap_to_exhaustive"] == 0
    assert result["crossover_events"] > 0 and result["mutation_events"] > 0
    best = [row["best"] for row in result["curve"]]
    assert best == sorted(best) and len(best) == 51


def test_missing_climate_does_not_produce_overall_score(archive):
    budget = Budget("kharif", ("low",) * 8, 3000)
    sequence = ("mungbean", "mustard") * 4
    assert objective(Scorer({}, "rainfed", "unknown", budget).components(sequence), ("soil",))[0] is None
    history, _ = monthly_profile(archive)
    details = Scorer(history, "canal", "unknown", budget).components(sequence)
    score, weights, contributions = objective(details, ("water",))
    assert 0 <= score <= 100 and weights["water"] == 5
    assert score == pytest.approx(sum(contributions.values()) - details["equipment_penalty"])


def test_decision_tree_boundaries_paths_and_historical_only_drought():
    for mode, hazard in rules():
        assert fitted(mode, hazard)[2] > 2
    assert explain("forecast", "frost", {"min_c": 2.001})["severity"] == "none"
    assert explain("forecast", "frost", {"min_c": 2})["severity"] == "watch"
    assert explain("forecast", "frost", {"min_c": 0})["severity"] == "high"
    rain = explain("forecast", "heavy_rain", {"rain_mm": 60, "rain_probability_pct": 50})
    assert rain["severity"] == "high" and rain["path"] and all(part["matched"] for part in rain["path"])
    assert explain("forecast", "heavy_rain", {"rain_mm": 60, "rain_probability_pct": None})["status"] == "unavailable"
    observed = {"dry_spell_probability": .7, "sensitive_stage": 1, "rainfed": 1}
    assert explain("historical", "drought", observed)["severity"] == "critical"
    assert explain("historical", "drought", {**observed, "rainfed": 0})["severity"] == "none"
    alerts = forecast_alerts([{"date": "2026-05-01", "min_c": 0, "max_c": 45, "wind_kmh": 60,
                              "rain_mm": 60, "rain_probability_pct": 60}], date(2026, 5, 1))
    assert {row["hazard"] for row in alerts if row["status"] == "ready"} == {"frost", "heat", "heavy_rain", "wind"}
    assert all(row["period"] == "forecast" for row in alerts)
