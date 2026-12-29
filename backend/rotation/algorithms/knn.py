"""Find historical analogs using scaled Euclidean nearest neighbors."""

import numpy as np
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

from .features import COLUMNS, FEATURES, VERSION, calendar_days, comparable_windows, season_window, window

K = 5


def observation_quality(trace):
    """Separate coverage of the request from alignment within its usable prefix."""
    if not trace.get("neighbors"):
        return "unavailable"
    if (not trace.get("observed_through") or trace.get("observation_warning")
            or trace.get("observed_through") != trace.get("requested_through")
            or trace.get("common_day_coverage") != 1
            or trace.get("requested_day_coverage", 1) != 1):
        return "partial"
    return "complete"


def analogs(history, recent, cutoff):
    """Fit the historical scaler, compare like calendar windows, and preserve nearest-year evidence."""
    result = {
        "status": "unavailable", "feature_version": VERSION, "features": FEATURES,
        "distance": "standardized Euclidean", "requested_k": K, "k": 0, "neighbors": [],
        "explanation": "Compare observed season-to-date with the same dates in prior seasons.",
    }
    start, season = season_window(cutoff)
    result.update(season=season, start=start.isoformat(), requested_through=cutoff.isoformat())
    requested = calendar_days(start, cutoff)
    result.update(requested_days=len(requested), usable_days=0, requested_day_coverage=0.)
    if recent is None or recent.empty or history.empty:
        return {**result, "reason": "current_or_historical_observations_unavailable"}
    observed = window(recent, start.year, start.month, requested).dropna(subset=COLUMNS)
    result.update(usable_days=len(observed), requested_day_coverage=len(observed)/len(requested) if requested else 0.)
    if observed.empty:
        return {**result, "reason": "no_complete_current_day"}
    through = observed.index[-1].date()
    offsets = calendar_days(start, through)
    if not offsets:
        return {**result, "reason": "no_comparable_calendar_days"}
    years = sorted(set(history.index.year))
    windows = {}
    for year in years:
        if year >= start.year:
            continue
        aligned = window(history, int(year), start.month, offsets)
        if aligned.index[0] >= history.index[0] and aligned.index[-1] <= history.index[-1]:
            windows[int(year)] = aligned
    windows["current"] = window(recent, start.year, start.month, offsets)
    vectors, excluded, common = comparable_windows(windows)
    query = vectors.pop("current", None)
    result.update(observed_through=through.isoformat(), eligible_years=list(vectors), excluded=excluded,
                  common_day_coverage=common, calendar_days=len(offsets), query=query)
    if query is None or len(vectors) < K:
        return {**result, "reason": "insufficient_comparable_seasons"}
    matrix = np.array([list(row["features"].values()) for row in vectors.values()])
    scaler = StandardScaler().fit(matrix)
    model = NearestNeighbors(metric="euclidean", algorithm="brute").fit(scaler.transform(matrix))
    distances, indices = model.kneighbors(scaler.transform([list(query["features"].values())]), n_neighbors=len(vectors))
    candidate_years = list(vectors)
    pairs = sorted((float(distance), candidate_years[int(index)])
                   for distance, index in zip(distances[0], indices[0]))
    return {
        **result, "status": "ready", "k": K,
        "scaler": {"means": scaler.mean_.tolist(), "scales": scaler.scale_.tolist()},
        "neighbors": [{"season_start_year": year, "distance": distance, **vectors[year]} for distance, year in pairs[:K]],
    }
