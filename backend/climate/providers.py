"""Adapters for historical climate, soil and place data."""
from datetime import date, timedelta
from io import BytesIO
from math import floor, isfinite

import requests
from PIL import Image
from pyproj import Transformer

NASA_URL = "https://power.larc.nasa.gov/api/temporal/daily/point"
NASA_FIELDS = ("T2M", "T2M_MAX", "T2M_MIN", "PRECTOTCORR", "GWETROOT",
               "RH2M", "ALLSKY_SFC_SW_DWN", "WS2M", "PS")
NASA_UNITS = dict(zip(NASA_FIELDS, ("C", "C", "C", "mm/day", "1", "%", "MJ/m²/day", "m/s", "kPa")))
SOIL_URL = "https://rest.isric.org/soilgrids/v2.0/properties/query"
SOIL_FIELDS = {
    'nitrogen': (100, 'g/kg', 0, None),
    "sand": (10, "%", 0, 100), "silt": (10, "%", 0, 100), "clay": (10, "%", 0, 100),
    "cfvo": (10, "%", 0, 100), "phh2o": (10, "pH", 0, 14), "soc": (10, "g/kg", 0, None),
    "bdod": (100, "g/cm³", .01, None),
}
DEPTHS = ("0-5cm", "5-15cm", "15-30cm")
SOIL_TRANSFORMER = Transformer.from_crs(
    "EPSG:4326", "+proj=igh +datum=WGS84 +units=m +no_defs", always_xy=True,
)


class ProviderError(Exception):
    def __init__(self, code, retryable=False):
        super().__init__(code)
        self.code = code
        self.retryable = retryable


def request(url, params, *, headers=None, timeout=(5, 30)):
    try:
        response = requests.get(url, params=params, headers=headers, timeout=timeout)
        response.raise_for_status()
        return response
    except requests.HTTPError as exc:
        code = exc.response.status_code
        raise ProviderError(f"upstream_http_{code}", code == 429 or code >= 500) from exc
    except requests.RequestException as exc:
        raise ProviderError("upstream_unavailable", True) from exc


def response_json(response):
    try:
        return response.json()
    except ValueError as exc:
        raise ProviderError("unexpected_provider_response", True) from exc


def numeric(value, low=None, high=None):
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not isfinite(value) or value <= -998.5:
        return None
    if (low is not None and value < low) or (high is not None and value > high):
        return None
    return value


def nasa_value(field, value, unit):
    if field in ("T2M", "T2M_MAX", "T2M_MIN"):
        return numeric(value, -100, 75) if unit in ("c", "°c", "degc") else None
    if field == "ALLSKY_SFC_SW_DWN":
        value = numeric(value, 0)
        if value is None:
            return None
        if unit in ("kw-hr/m^2/day", "kwh/m^2/day", "kwh/m²/day"):
            return value * 3.6
        return value if unit in ("mj/m^2/day", "mj/m²/day") else None
    accepted = {
        "PRECTOTCORR": ("mm/day", "mm"), "GWETROOT": ("", "1", "0-1", "fraction"),
        "RH2M": ("%", "percent"), "WS2M": ("m/s",), "PS": ("kpa",),
    }[field]
    cap = {"GWETROOT": 1, "RH2M": 100}.get(field)
    return numeric(value, .01 if field == "PS" else 0, cap) if unit in accepted else None


def nasa_windows(location, windows, *, permit_empty=False):
    """Normalize one or more contiguous NASA POWER windows."""
    values = {field: {} for field in NASA_FIELDS}
    versions = set()
    raw_windows = []
    diagnostics = []
    source_units = {field: set() for field in NASA_FIELDS}
    lat, lon = location
    for start, end in windows:
        body = response_json(request(NASA_URL, {
            "parameters": ",".join(NASA_FIELDS), "community": "AG", "latitude": lat, "longitude": lon,
            "start": start, "end": end, "format": "JSON", "time-standard": "LST",
        }))
        try:
            # POWER echoes lon/lat to three decimal places. Do not label a
            # different point or a UTC day as a field's LST observation.
            coordinates = (body.get("geometry") or {}).get("coordinates")
            if coordinates is not None:
                if (not isinstance(coordinates, list) or len(coordinates) < 2 or
                        any(numeric(v) is None or abs(v-float(requested)) > .000501
                            for v, requested in zip(coordinates[:2], (lon, lat)))):
                    raise ProviderError("nasa_point_mismatch", False)
            if body.get("header", {}).get("time_standard", "LST") != "LST":
                raise ProviderError("nasa_time_standard_mismatch", False)
            raw_windows.append(body)
            columns = body["properties"]["parameter"]
            metadata = body.get("parameters", {})
            header = body.get("header", {})
            fill = header.get("fill_value", -999)
            version = header.get("api", {}).get("version")
            if version:
                versions.add(str(version))
            for field in NASA_FIELDS:
                raw_unit = metadata.get(field, {}).get("units")
                if raw_unit is None or field not in columns:
                    diagnostics.append({"start": start, "parameter": field, "problem": "missing_metadata_or_column"})
                    continue
                source_units[field].add(str(raw_unit))
                unit = str(raw_unit).strip().lower()
                if nasa_value(field, 1, unit) is None:
                    diagnostics.append({"start": start, "parameter": field, "problem": "unsupported_unit", "unit": unit})
                column = columns.get(field, {})
                values[field].update({
                    day: nasa_value(field, val, unit) if val != fill else None
                    for day, val in column.items() if start <= day <= end
                })
        except (KeyError, TypeError, AttributeError) as exc:
            raise ProviderError("unexpected_nasa_response", True) from exc
    def iso_day(key):
        return date.fromisoformat(key[:4] + "-" + key[4:6] + "-" + key[6:])

    day = iso_day(windows[0][0])
    last_day = iso_day(windows[-1][1])
    daily = []
    coverage = dict.fromkeys(NASA_FIELDS, 0)
    while day <= last_day:
        key = day.strftime("%Y%m%d")
        row = {field: column.get(key) for field, column in values.items()}
        temperature = [row[field] for field in ("T2M_MIN", "T2M", "T2M_MAX")]
        if None not in temperature and temperature != sorted(temperature):
            for field in ("T2M_MIN", "T2M", "T2M_MAX"):
                row[field] = None
        for field, value in row.items():
            coverage[field] += int(value is not None)
        daily.append({"date": day.isoformat(), **row})
        day += timedelta(days=1)
    by_year = {}
    for row in daily:
        counts = by_year.setdefault(row["date"][:4], dict.fromkeys(NASA_FIELDS, 0))
        for field in NASA_FIELDS:
            counts[field] += int(row[field] is None)
    fractions = {field: count / len(daily) for field, count in coverage.items()}
    if not permit_empty and not any(coverage.values()):
        raise ProviderError("nasa_no_usable_data")
    return {
        "source": "NASA POWER", "access": "daily point REST", "time_standard": "LST",
        "versions": sorted(versions), "date_start": daily[0]["date"], "date_end": daily[-1]["date"],
        "coverage": fractions, "confidence": "complete" if min(fractions.values()) == 1 else "partial",
        "source_units": {field: sorted(units) for field, units in source_units.items()},
        "units": NASA_UNITS, "daily": daily, "raw_windows": raw_windows,
        "missing_by_year": by_year, "diagnostics": diagnostics, "location": list(location),
    }


def nasa_history(location, end_year):
    """Pull five four-year blocks and preserve missing dates and fields explicitly."""
    windows = [(f"{year}0101", f"{year + 3}1231") for year in range(end_year - 19, end_year + 1, 4)]
    return nasa_windows(location, windows)


def nasa_period(location, start, end):
    """Fetch only the requested current-season observations using the same history schema."""
    return nasa_windows(location, [(start.strftime("%Y%m%d"), end.strftime("%Y%m%d"))], permit_empty=True)


def open_meteo_forecast(location):
    """Fetch a seven-day daily forecast with local dates and centimeter-free units."""
    lat, lon = location
    fields = {
        "temperature_2m_min": ("min_c", "°C", -100, 75),
        "temperature_2m_max": ("max_c", "°C", -100, 75),
        "precipitation_sum": ("rain_mm", "mm", 0, None),
        "precipitation_probability_max": ("rain_probability_pct", "%", 0, 100),
        "wind_speed_10m_max": ("wind_kmh", "km/h", 0, None),
        "et0_fao_evapotranspiration": ("et0_mm", "mm", 0, None),
    }
    body = response_json(request("https://api.open-meteo.com/v1/forecast", {
        "latitude": lat, "longitude": lon, "daily": ",".join(fields), "forecast_days": 7, "past_days": 31,
        "current": "temperature_2m,precipitation,weather_code,wind_speed_10m",
        "timezone": "auto", "wind_speed_unit": "kmh", "temperature_unit": "celsius", "precipitation_unit": "mm",
    }))
    try:
        daily, units = body["daily"], body["daily_units"]
        rows = []
        for index, candidate in enumerate(daily["time"]):
            row = {"date": date.fromisoformat(candidate).isoformat()}
            for field, (canonical, unit, low, high) in fields.items():
                values = daily.get(field) or []
                row[canonical] = numeric(values[index], low, high) if units.get(field) == unit and index < len(values) else None
            rows.append(row)
    except (KeyError, TypeError, ValueError, AttributeError) as exc:
        raise ProviderError("unexpected_forecast_response", True) from exc
    if not rows or not any(row["min_c"] is not None or row["max_c"] is not None for row in rows):
        raise ProviderError("forecast_unavailable", True)
    current_raw = body.get("current", {})
    current_units = body.get("current_units", {})
    current = {"time": current_raw.get("time")} if isinstance(current_raw, dict) and isinstance(current_units, dict) else {}
    if current:
        for field, label, unit, low, high in (
            ("temperature_2m", "temperature_c", "°C", -100, 75), ("precipitation", "rain_mm", "mm", 0, None),
            ("weather_code", "weather_code", "wmo code", 0, 99), ("wind_speed_10m", "wind_kmh", "km/h", 0, None),
        ):
            current[label] = numeric(current_raw.get(field), low, high) if str(current_units.get(field)).lower() == unit.lower() else None
    return {"source": "Open-Meteo", "timezone": body.get("timezone", "UTC"), "period": "forecast", "days": rows,
            "current": current or None,
            "units": {key: unit for key, unit, _, _ in fields.values()}}


def soil_value(field, raw, divisor=None):
    default_divisor, _, low, high = SOIL_FIELDS[field]
    value = numeric(raw, 0)
    divisor = numeric(divisor, .000001) or default_divisor
    return numeric(value / divisor, low, high) if value is not None else None


def soil_rest(location):
    lat, lon = location
    params = [("lat", lat), ("lon", lon)]
    params += [("property", field) for field in SOIL_FIELDS]
    params += [("depth", depth) for depth in DEPTHS]
    params += [("value", value) for value in ("mean", "Q0.05", "Q0.95")]
    body = response_json(request(SOIL_URL, params, timeout=(5, 12)))
    try:
        result = []
        for layer in body["properties"]["layers"]:
            name = layer["name"]
            if name not in SOIL_FIELDS:
                continue
            divisor = layer.get("unit_measure", {}).get("d_factor")
            for depth in layer["depths"]:
                if depth["label"] not in DEPTHS:
                    continue
                result.append({
                    "property": name, "depth": depth["label"], "unit": SOIL_FIELDS[name][1],
                    **{out: soil_value(name, depth["values"].get(key), divisor)
                       for out, key in (("mean", "mean"), ("q05", "Q0.05"), ("q95", "Q0.95"))},
                })
        return result
    except (TypeError, KeyError, AttributeError) as exc:
        raise ProviderError("unexpected_soilgrids_response", True) from exc


def soil_wcs(location):
    """Request a narrow WCS subset and report the available surface means."""
    lat, lon = map(float, location)
    x, y = SOIL_TRANSFORMER.transform(lon, lat)
    crs = "http://www.opengis.net/def/crs/EPSG/0/152160"
    result = []
    for name in ("sand", "silt", "clay", "phh2o"):
        try:
            response = request("https://maps.isric.org/mapserv", [
                ("map", f"/map/{name}.map"), ("SERVICE", "WCS"), ("VERSION", "2.0.1"),
                ("REQUEST", "GetCoverage"), ("COVERAGEID", f"{name}_0-5cm_mean"),
                ("FORMAT", "GEOTIFF_INT16"), ("SUBSETTINGCRS", crs), ("OUTPUTCRS", crs),
                ("SUBSET", f"X({x - 375},{x + 375})"),
                ("SUBSET", f"Y({y - 375},{y + 375})"),
            ], timeout=(5, 12))
            with Image.open(BytesIO(response.content), formats=["TIFF"]) as raster:
                if raster.width * raster.height > 256:
                    continue
                tie = raster.tag_v2.get(33922)
                scale = raster.tag_v2.get(33550)
                if not tie or not scale:
                    continue
                column = floor(tie[0] + (x - tie[3]) / scale[0])
                row = floor(tie[1] + (tie[4] - y) / scale[1])
                if not (0 <= column < raster.width and 0 <= row < raster.height):
                    continue
                raw = raster.getpixel((column, row))
                nodata = raster.tag_v2.get(42113)
                if nodata is not None and float(nodata) == raw:
                    continue
                value = soil_value(name, raw)
                if name == "phh2o" and value == 0:
                    continue
        except (ProviderError, OSError, ValueError, ZeroDivisionError):
            continue
        if value is not None:
            result.append({"property": name, "depth": "0-5cm", "unit": SOIL_FIELDS[name][1],
                           "mean": value, "q05": None, "q95": None})
    texture = [row for row in result if row["property"] in ("sand", "silt", "clay")]
    if len(texture) == 3 and not 95 <= sum(row["mean"] for row in texture) <= 105:
        # WCS can return zero-filled tiles without a GDAL nodata tag.
        result = [row for row in result if row not in texture]
    elif texture and not any(row["mean"] for row in texture):
        result = [row for row in result if row not in texture]
    return result


def soil_profile(location, *, allow_rest=True):
    access = "REST"
    try:
        values = soil_rest(location) if allow_rest else []
    except ProviderError:
        values = []
    if not any(row["mean"] is not None for row in values):
        access = "WCS"
        values = soil_wcs(location)
    available = sum(row["mean"] is not None for row in values)
    if not available:
        raise ProviderError("soilgrids_unavailable", True)
    total = len(SOIL_FIELDS) * len(DEPTHS)
    return {
        "source": "ISRIC SoilGrids", "access": access, "version": "SoilGrids 2.0",
        "values": values, "coverage": available / total,
        "confidence": "complete" if available == total else "partial",
    }
