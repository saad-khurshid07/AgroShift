"""Reusable calendar and season evidence for a pinned POWER archive."""
import pandas as pd

from .features import MIN_COVERAGE, frame, monthly_profile, rain_threshold

VERSION = "periods-1"


def for_archive(payload, location):
    """Read a pinned table or derive a missing one without changing stored data."""
    point = payload.get("location")
    if point and tuple(map(float, point)) != tuple(map(float, location)):
        return {}
    table = payload.get("feature_table") or {}
    if all(table.get(k) for k in ("years", "profile", "months")):
        return table
    if not payload.get("daily"):
        return table
    rebuilt = build(payload["daily"], float(location[0]))
    # JSONB stores month keys as strings, even on the first in-memory read.
    rebuilt["profile"] = {str(k): v for k, v in rebuilt["profile"].items()}
    return rebuilt


def period(data, start, end, threshold):
    """Report partial observations explicitly. Never pad a boundary season."""
    if start < data.index.min() or end > data.index.max():
        return {"status": "outside_archive"}
    days = data.reindex(pd.date_range(start, end))
    rain, low, high = days.PRECTOTCORR, days.T2M_MIN, days.T2M_MAX
    coverage = {k: float(v.notna().mean()) for k, v in days.items()}
    dry = rain.lt(1)
    longest = dry.groupby((~dry).cumsum()).sum().max()
    gdd = ((high + low) / 2).clip(lower=0)

    def total(column):
        return round(float(days[column].sum()), 3) if coverage[column] >= MIN_COVERAGE else None

    return {
        "status": "complete" if min(coverage.values()) == 1 else "partial",
        "start": start.date().isoformat(), "end": end.date().isoformat(), "coverage": coverage,
        "means": {k: round(float(v.mean()), 4) if coverage[k] >= MIN_COVERAGE else None
                  for k, v in days.items()},
        "rain_mm": total("PRECTOTCORR"), "et0_mm": total("ET0"),
        "radiation_mj_m2": total("ALLSKY_SFC_SW_DWN"),
        "heat_days": int((high > 35).sum()) if coverage["T2M_MAX"] >= MIN_COVERAGE else None,
        "frost_days": int((low <= 0).sum()) if coverage["T2M_MIN"] >= MIN_COVERAGE else None,
        "wheat_gdd_base0": round(float(gdd.sum()), 2) if gdd.notna().mean() >= MIN_COVERAGE else None,
        "longest_observed_dry_days": int(longest) if coverage["PRECTOTCORR"] >= MIN_COVERAGE else None,
        "heavy_days_above_p95": int((rain > threshold).sum()) if threshold is not None
        and coverage["PRECTOTCORR"] >= MIN_COVERAGE else None,
    }


def build(rows, latitude):
    """Rabi is labeled by November start year. Use archive-wide reference rain."""
    data = frame(rows, latitude)
    threshold = rain_threshold(data)
    profile, months = monthly_profile(data)
    years = {}
    for y in sorted(set(data.index.year)):
        def measure(start, end):
            return period(data, pd.Timestamp(start), pd.Timestamp(end), threshold)
        years[str(y)] = {
            "annual": measure(f"{y}-01-01", f"{y}-12-31"),
            "kharif": measure(f"{y}-05-01", f"{y}-10-31"),
            "rabi": measure(f"{y}-11-01", f"{y+1}-04-30"),
        }
    return {"version": VERSION, "years": years, "profile": profile, "months": months,
            "rain_threshold_mm": threshold}
