"""Compare clustering diagnostics and label three rainfall regimes."""

from datetime import date

import numpy as np
from sklearn.cluster import KMeans
from sklearn.metrics import adjusted_rand_score, silhouette_score
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .features import FEATURES, VERSION, calendar_days, comparable_windows, window

SEED = 314
N_INIT = 20


def clusters(history):
    """Cluster full years and order the unscaled rain centroids from dry to wet."""
    result = {
        "status": "unavailable", "feature_version": VERSION, "features": FEATURES,
        "k": 3, "seed": SEED, "n_init": N_INIT,
        "explanation": "Three groups support dry, normal and wet interpretations; diagnostics check separation.",
    }
    if history.empty:
        return {**result, "reason": "historical_observations_unavailable"}
    offsets = calendar_days(date(2001, 1, 1), date(2001, 12, 31))
    windows = {int(year): window(history, int(year), 1, offsets) for year in sorted(set(history.index.year))}
    vectors, excluded, common = comparable_windows(windows)
    years = list(vectors)
    result.update(eligible_years=years, excluded=excluded, common_day_coverage=common)
    if len(years) < 4:
        return {**result, "reason": "insufficient_full_years"}
    matrix = np.array([list(row["features"].values()) for row in vectors.values()])
    scaler = StandardScaler().fit(matrix)
    scaled = scaler.transform(matrix)
    distinct = len(np.unique(scaled, axis=0))
    diagnostics, models = [], {}
    with threadpool_limits(limits=1):
        for k in range(2, min(5, len(years) - 1, distinct) + 1):
            model = KMeans(n_clusters=k, random_state=SEED, n_init=N_INIT).fit(scaled)
            labels = model.labels_
            if len(set(labels)) != k:
                continue
            stability = [
                float(adjusted_rand_score(labels, KMeans(n_clusters=k, random_state=seed, n_init=N_INIT)
                                          .fit_predict(scaled)))
                for seed in (SEED + 1, SEED + 2)
            ]
            models[k] = model
            diagnostics.append({
                "k": k, "inertia": float(model.inertia_), "silhouette": float(silhouette_score(scaled, labels)),
                "sizes": sorted(int(count) for count in np.bincount(labels)), "mean_stability_ari": float(np.mean(stability)),
            })
    result["diagnostics"] = diagnostics
    if 3 not in models:
        return {**result, "reason": "three_distinct_clusters_unsupported"}
    model = models[3]
    centers = scaler.inverse_transform(model.cluster_centers_)
    rainfall = FEATURES.index("rain_mm")
    order = sorted(range(3), key=lambda index: centers[index, rainfall])
    chosen = next(row for row in diagnostics if row["k"] == 3)
    warnings = []
    if chosen["silhouette"] < .25:
        warnings.append("weak_separation")
    if min(chosen["sizes"]) == 1:
        warnings.append("singleton_cluster")
    tied = any(np.isclose(centers[a, rainfall], centers[b, rainfall], rtol=0, atol=1e-8)
               for a, b in zip(order, order[1:]))
    groups = []
    for label, index in zip(("dry", "normal", "wet"), order):
        groups.append({
            "label": None if tied else label, "centroid": dict(zip(FEATURES, centers[index].tolist())),
            "years": [year for year, assigned in zip(years, model.labels_) if assigned == index],
        })
    return {
        **result, "status": "ambiguous" if tied else "ready",
        "quality": "ambiguous_rain_centroids" if tied else "limited" if warnings else "separated",
        "warnings": warnings,
        "best_silhouette_k": max(diagnostics, key=lambda row: (row["silhouette"], -row["k"]))["k"],
        "scaler": {"means": scaler.mean_.tolist(), "scales": scaler.scale_.tolist()},
        "groups": groups,
    }
