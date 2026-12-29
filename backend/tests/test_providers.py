from io import BytesIO

from PIL import Image

from climate import providers


class FakeResponse:
    def __init__(self, payload=None, content=None):
        self.payload = payload
        self.content = content

    def json(self):
        return self.payload


def test_nasa_history_preserves_fill_values_units_and_leap_days(monkeypatch):
    calls = []

    def fake_request(url, params):
        calls.append(params)
        day = params["start"]
        return FakeResponse({
            "header": {"fill_value": -999, "api": {"version": "test"}},
            "parameters": {"T2M": {"units": "C"}, "PRECTOTCORR": {"units": "mm/day"},
                           "ALLSKY_SFC_SW_DWN": {"units": "kW-hr/m^2/day"}},
            "properties": {"parameter": {"T2M": {day: -999}, "PRECTOTCORR": {day: 0},
                                         "ALLSKY_SFC_SW_DWN": {day: 2}}},
        })

    monkeypatch.setattr(providers, "request", fake_request)
    snapshot = providers.nasa_history(["31.42", "73.08"], 2025)
    assert [(x["start"], x["end"]) for x in calls] == [
        ("20060101", "20091231"), ("20100101", "20131231"), ("20140101", "20171231"),
        ("20180101", "20211231"), ("20220101", "20251231"),
    ]
    assert len(snapshot["daily"]) == 7305
    first = snapshot["daily"][0]
    assert first["T2M"] is None and first["PRECTOTCORR"] == 0 and first["ALLSKY_SFC_SW_DWN"] == 7.2
    assert snapshot["confidence"] == "partial"


def test_soilgrids_rest_normalization_and_uncertainty(monkeypatch):
    monkeypatch.setattr(providers, "request", lambda *args, **kwargs: FakeResponse({
        "properties": {"layers": [{"name": "phh2o", "unit_measure": {"d_factor": 10}, "depths": [
            {"label": "0-5cm", "values": {"mean": 70, "Q0.05": 61, "Q0.95": 78}},
        ]}]},
    }))
    result = providers.soil_profile(["31.42", "73.08"])
    assert result["access"] == "REST"
    assert result["values"] == [{"property": "phh2o", "depth": "0-5cm", "unit": "pH",
                                  "mean": 7, "q05": 6.1, "q95": 7.8}]


def test_unavailable_soil_rest_uses_wcs_and_shows_partial_coverage(monkeypatch):
    image = BytesIO()
    x, y = providers.SOIL_TRANSFORMER.transform(73.08, 31.42)
    Image.new("I", (3, 3), 70).save(image, format="TIFF", tiffinfo={
        33922: (0.0, 0.0, 0.0, x - 375, y + 375, 0.0), 33550: (250.0, 250.0, 0.0),
    })
    calls = []

    def fake_request(url, params, **kwargs):
        calls.append(url)
        if url == providers.SOIL_URL:
            raise providers.ProviderError("upstream_http_503", True)
        return FakeResponse(content=image.getvalue())

    monkeypatch.setattr(providers, "request", fake_request)
    result = providers.soil_profile(["31.42", "73.08"])
    assert result["access"] == "WCS" and result["confidence"] == "partial"
    assert calls[0] == providers.SOIL_URL and len(calls) == 5
    assert all(row["q05"] is None for row in result["values"])


def test_zero_filled_wcs_tile_is_unavailable(monkeypatch):
    image = BytesIO()
    x, y = providers.SOIL_TRANSFORMER.transform(73.08, 31.42)
    Image.new("I", (3, 3), 0).save(image, format="TIFF", tiffinfo={
        33922: (0.0, 0.0, 0.0, x - 375, y + 375, 0.0), 33550: (250.0, 250.0, 0.0),
    })
    monkeypatch.setattr(providers, "request", lambda *a, **k: FakeResponse(content=image.getvalue()))
    assert providers.soil_wcs(["31.42", "73.08"]) == []
