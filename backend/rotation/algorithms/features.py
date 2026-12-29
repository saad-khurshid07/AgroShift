"""Construct reproducible climate features from normalized NASA POWER rows."""

from datetime import date
from math import acos, cos, pi, radians, sin, sqrt, tan

import numpy as np
import pandas as pd

VERSION = "climate-v1"
MIN_COVERAGE = .9
MIN_YEARS = 5
RAW = ["T2M", "T2M_MIN", "T2M_MAX", "PRECTOTCORR", "RH2M", "ALLSKY_SFC_SW_DWN", "GWETROOT"]
COLUMNS = ["T2M", "T2M_MIN", "T2M_MAX", "PRECTOTCORR", "ET0", "RH2M", "ALLSKY_SFC_SW_DWN"]
FEATURES = ["mean_temperature_c", "mean_daily_min_c", "mean_daily_max_c", "rain_mm", "et0_mm",
            "mean_humidity_pct", "mean_solar_mj_m2_day"]
EXPLANATION = "Temperature, rain, estimated reference ET₀, humidity and solar radiation on identical calendar days."


def et0(day, latitude, mean, minimum, maximum):
    """Estimate mm/day using the Android implementation of FAO-56 equation 52."""
    if not all(np.isfinite([mean, minimum, maximum])) or not minimum <= mean <= maximum:
        return np.nan
    phi = radians(latitude)
    angle = 2 * pi * day.timetuple().tm_yday / 365
    distance = 1 + .033 * cos(angle)
    declination = .409 * sin(angle - 1.39)
    sunset = acos(max(-1, min(1, -tan(phi) * tan(declination))))
    radiation = 24 * 60 / pi * .0820 * distance * (
        sunset * sin(phi) * sin(declination) + cos(phi) * cos(declination) * sin(sunset)
    )
    return max(0., .0023 * .408 * radiation * (mean + 17.8) * sqrt(maximum - minimum))


def frame(rows, latitude):
    """Index rows by date and add an explicitly estimated reference ET column."""
    data = pd.DataFrame.from_records(rows, columns=["date", *RAW])
    data["date"] = pd.to_datetime(data["date"], errors="coerce")
    data = data.dropna(subset=["date"]).drop_duplicates("date", keep="last").set_index("date").sort_index()
    for name in RAW:
        values = pd.to_numeric(data[name], errors="coerce").astype(float)
        data[name] = values.where(np.isfinite(values) & (values > -998.5))
    data["ET0"] = [
        et0(day, latitude, mean, minimum, maximum)
        for day, mean, minimum, maximum in zip(data.index, data.T2M, data.T2M_MIN, data.T2M_MAX)
    ]
    return data


def season_window(day):
    """Return the start and name of the Rabi or Kharif observation window."""
    if 5 <= day.month <= 10:
        return date(day.year, 5, 1), "kharif"
    return date(day.year - int(day.month < 5), 11, 1), "rabi"


def calendar_days(start, end):
    """Yield month/day values on an inclusive window, skipping February 29."""
    return [(day.month, day.day) for day in pd.date_range(start, end) if (day.month, day.day) != (2, 29)]


def window(data, start_year, start_month, offsets):
    """Align rows to the requested calendar without filling absent days."""
    days = [date(start_year + int(month < start_month), month, day) for month, day in offsets]
    return data.reindex(pd.to_datetime(days))


def coverage(data):
    """Report the valid fraction of each input over the intended window."""
    return dict(zip(FEATURES, (float(data[column].notna().mean()) for column in COLUMNS)))


def summarize(data):
    """Calculate comparable window features and observed weather events."""
    values = data[COLUMNS].mean()
    values["PRECTOTCORR"] = data.PRECTOTCORR.sum()
    values["ET0"] = data.ET0.sum()
    return {
        "features": {name: float(values[column]) for name, column in zip(FEATURES, COLUMNS)},
        "observations": {
            "heat_days_over_35_c": int((data.T2M_MAX > 35).sum()),
            "frost_days_at_or_below_zero_c": int((data.T2M_MIN <= 0).sum()),
            "wet_days_at_least_1_mm": int((data.PRECTOTCORR >= 1).sum()),
            "rain_minus_reference_et_mm": float(data.PRECTOTCORR.sum() - data.ET0.sum()),
        },
    }


def comparable_windows(windows):
    """Apply coverage gates, then retain exactly the days common to surviving windows."""
    eligible, excluded = {}, {}
    for key, data in windows.items():
        fractions = coverage(data)
        if fractions and all(value >= MIN_COVERAGE for value in fractions.values()):
            eligible[key] = data
        else:
            excluded[key] = {"reason": "feature_coverage", "coverage": fractions}
    if not eligible:
        return {}, excluded, 0.
    masks = [data[COLUMNS].notna().all(axis=1).to_numpy() for data in eligible.values()]
    common = np.logical_and.reduce(masks)
    fraction = float(common.mean())
    if fraction < MIN_COVERAGE:
        return {}, excluded, fraction
    return {
        key: {**summarize(data.iloc[common]), "coverage": coverage(data)}
        for key, data in eligible.items()
    }, excluded, fraction


def scenario(data, latitude, temperature_delta, rainfall_delta):
    """Shift a copy of observations and recalculate estimated ET and root wetness."""
    changed = data.copy()
    if temperature_delta == 0 and rainfall_delta == 0:
        return changed
    changed[["T2M", "T2M_MIN", "T2M_MAX"]] += temperature_delta
    changed["PRECTOTCORR"] *= 1 + rainfall_delta / 100
    changed["ET0"] = [
        et0(day, latitude, mean, minimum, maximum)
        for day, mean, minimum, maximum in zip(changed.index, changed.T2M, changed.T2M_MIN, changed.T2M_MAX)
    ]
    balance = (changed.PRECTOTCORR - data.PRECTOTCORR) - (changed.ET0 - data.ET0)
    monthly = balance.groupby(balance.index.to_period("M")).transform(lambda series: series.sum(min_count=1))
    changed["GWETROOT"] = (changed.GWETROOT + .001 * monthly).clip(0, 1)
    return changed


def rain_threshold(data):
    """Return the baseline wet-day 95th percentile used by historical risk metrics."""
    rain = data.PRECTOTCORR[data.PRECTOTCORR >= 1]
    return float(rain.quantile(.95)) if len(rain) >= 20 else None


def monthly_profile(data, *, reference=None):
    """Aggregate coverage-aware historical monthly risk and rainfall/ET estimates."""
    if data.empty:
        return {}, []
    reference = data if reference is None else reference
    extreme = rain_threshold(reference)
    expected = pd.date_range(data.index.min(), data.index.max())
    observed = data.reindex(expected)
    dry_touched = set()
    streak = []
    for day, rain in observed.PRECTOTCORR.items():
        if pd.notna(rain) and rain < 1:
            streak.append(day.to_period("M"))
        else:
            if len(streak) >= 10:
                dry_touched.update(streak)
            streak.clear()
    if len(streak) >= 10:
        dry_touched.update(streak)

    def valid(series):
        return len(series) >= series.index[0].days_in_month * MIN_COVERAGE and series.notna().sum() >= (
            series.index[0].days_in_month * MIN_COVERAGE
        )

    monthly = []
    for period, month in observed.groupby(observed.index.to_period("M")):
        rain, estimate, tmax, tmin, wetness = (month[name] for name in ("PRECTOTCORR", "ET0", "T2M_MAX", "T2M_MIN", "GWETROOT"))
        rain_ok, et_ok, hot_ok, cold_ok = map(valid, (rain, estimate, tmax, tmin))
        monthly.append({
            "year": period.year, "month": period.month,
            "rain_mm": float(rain.sum()) if rain_ok else None,
            "et0_mm": float(estimate.sum()) if et_ok else None,
            "dry_spell_probability": float(period in dry_touched) if rain_ok else None,
            "heat_days": int((tmax > 35).sum()) if hot_ok else None,
            "severe_heat_days": int((tmax > 40).sum()) if hot_ok else None,
            "frost_days": int((tmin <= 0).sum()) if cold_ok else None,
            "extreme_rain_days": int((rain > extreme).sum()) if rain_ok and extreme is not None else None,
            "wetness": float(wetness.mean()) if valid(wetness) else None,
            "coverage": {"rain": float(rain.notna().sum() / period.days_in_month),
                         "temperature_max": float(tmax.notna().sum() / period.days_in_month)},
        })
    table = pd.DataFrame(monthly)
    keys = ["rain_mm", "et0_mm", "dry_spell_probability", "heat_days", "severe_heat_days", "frost_days",
            "extreme_rain_days", "wetness"]
    profile = {}
    for month, group in table.groupby("month"):
        values = {key: float(group[key].dropna().mean()) if group[key].count() >= MIN_YEARS else None
                  for key in keys}
        values["deficit_mm"] = (
            max(0., values["et0_mm"] - values["rain_mm"])
            if values["et0_mm"] is not None and values["rain_mm"] is not None else None
        )
        reference_wetness = reference[reference.index.month == month].GWETROOT
        by_year = reference_wetness.groupby(reference_wetness.index.year)
        annual = [float(series.mean()) for _, series in by_year if valid(series)]
        recent = group.sort_values("year").tail(5).wetness.dropna()
        sd = float(np.std(annual, ddof=1)) if len(annual) >= MIN_YEARS else 0.
        values["soil_anomaly"] = float((recent.mean() - np.mean(annual)) / sd) if sd > 1e-12 and len(recent) >= 3 else None
        values["eligible_years"] = {key: int(group[key].count()) for key in keys}
        profile[int(month)] = values
    return profile, monthly
