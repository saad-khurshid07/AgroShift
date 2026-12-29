"""Field water guidance and weekly warabandi timing, ported from Android."""

from datetime import datetime, timedelta

from rotation.algorithms.catalog import seed


def turns(now, weekday, start, duration_min, reminder_min):
    """Compute previous and next local turns, including the exact start boundary."""
    days = (weekday - now.weekday()) % 7
    first = datetime.combine(now.date() + timedelta(days=days), start, now.tzinfo)
    next_start = first if first > now else first + timedelta(weeks=1)
    previous = next_start - timedelta(weeks=1)
    previous_end = previous + timedelta(minutes=duration_min)
    active = previous <= now < previous_end
    reminder_time = next_start - timedelta(minutes=reminder_min)
    return {
        "next_start": next_start, "active_until": previous_end if active else None,
        "next_reminder": reminder_time if reminder_time > now else next_start,
    }


def irrigation(days, last_watered, today, water_access, soil):
    """Estimate depletion; return a missing-input state whenever required days are absent."""
    threshold = seed("thresholds")["irrigation"]
    limit = threshold["soil_limit_mm"][soil]
    efficiency = threshold["effective_rain_fraction"]
    probability = threshold["likely_rain_pct"]
    base = {
        "limit_mm": limit, "used_mm": None, "days_until_needed": None, "rain_date": None,
        "soil": soil, "last_watered": last_watered, "effective_rain_fraction": efficiency,
        "source": "Open-Meteo", "as_of": today,
    }
    if water_access == "rainfed":
        return {**base, "status": "rainfed"}
    if last_watered is None or not today - timedelta(days=threshold["max_history_days"]) <= last_watered <= today:
        return {**base, "status": "need_last_watering"}
    by_date = {row["date"]: row for row in days}

    def day_on(day, fields):
        record = by_date.get(day.isoformat())
        return record if record and all(record.get(key) is not None for key in fields) else None

    used = 0.
    day = last_watered + timedelta(days=1)
    while day < today:
        row = day_on(day, ("et0_mm", "rain_mm"))
        if row is None:
            return {**base, "status": "missing_weather", "missing_date": day}
        used = max(0., used + row["et0_mm"] - efficiency * row["rain_mm"])
        day += timedelta(days=1)
    base["used_mm"] = used
    forecast = []
    for offset in range(7):
        day = today + timedelta(days=offset)
        row = day_on(day, ("et0_mm", "rain_mm", "rain_probability_pct"))
        if row is None:
            break
        forecast.append((day, row))
    if not forecast:
        return {**base, "status": "missing_weather", "missing_date": today}
    if used >= limit:
        horizon = forecast[:threshold["rain_window_days"]]
        likely = [(day, row) for day, row in horizon
                  if row["rain_probability_pct"] >= probability and row["rain_mm"] > 0]
        expected = efficiency * sum(row["rain_mm"] for _, row in likely)
        if expected >= min(used * .5, threshold["min_useful_rain_mm"]):
            return {**base, "status": "wait_for_rain", "days_until_needed": 0, "rain_date": likely[0][0]}
        if len(horizon) < threshold["rain_window_days"]:
            return {**base, "status": "missing_weather"}
        return {**base, "status": "irrigate", "days_until_needed": 0}
    projected = used
    for index, (_, row) in enumerate(forecast, start=1):
        rain = row["rain_mm"] * efficiency if row["rain_probability_pct"] >= probability else 0
        projected = max(0., projected + row["et0_mm"] - rain)
        if projected >= limit:
            return {**base, "status": "soon" if index <= threshold["soon_days"] else "not_needed",
                    "days_until_needed": index}
    if len(forecast) < threshold["soon_days"]:
        return {**base, "status": "missing_weather"}
    return {**base, "status": "not_needed", "forecast_days_checked": len(forecast)}
