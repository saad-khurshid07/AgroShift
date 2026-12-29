from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from climate.jobs import field_location, local_end_year, snapshot_key
from climate.models import DatasetLink, Snapshot
from climate import providers
from farms.models import Farm, Field
from rotation import jobs
from rotation.algorithms.alert_tree import VERSION

from test_ai_algorithms import rows

pytestmark = pytest.mark.django_db


def test_rotations_compare_scenario_and_scope_pinned_results():
    user = User.objects.create_user("rotation-owner@example.org", "rotation-fixture-password")
    field = Field.objects.create(farm=Farm.objects.create(owner=user, name="Test"), name="East",
                                 latitude="31.42000", longitude="73.08000", water_access="canal")
    client = APIClient()
    client.force_login(user)
    url = f"/api/v1/fields/{field.pk}/rotation-runs"
    request = {"season_water_tiers": ["high"] * 8, "cycle_water_cap_mm": 4800,
               "current": ["cotton", "wheat"], "analogs_through": "2025-06-01", "priorities": ["water"]}
    assert client.post(url, request, format="json").status_code == 409
    snapshot = Snapshot.objects.create(
        key=snapshot_key("nasa_power", field_location(field), local_end_year(field)), provider="nasa_power",
        expires_at=timezone.now() + timedelta(days=1),
        payload={"source": "NASA POWER", "confidence": "synthetic_test",
                 "date_start": "2017-01-01", "date_end": "2025-12-31",
                 "daily": list(rows("2017-01-01", "2025-12-31"))},
    )
    DatasetLink.objects.create(field=field, source="nasa_power", snapshot=snapshot)
    assert client.post(url, {**request, "season_water_tiers": ["low"] * 7}, format="json").status_code == 400
    queued = client.post(url, request, format="json")
    assert queued.status_code == 202 and queued.json()["status"] == "queued"
    assert client.post(url, request, format="json").json()["id"] == queued.json()["id"]
    jobs.process(jobs.claim())
    route = queued.json()["poll_url"]
    done = client.get(route).json()
    assert done["status"] == "ready"
    result = done["results"]
    assert result["provenance"]["historical_snapshot"] == snapshot.pk
    assert result["provenance"]["software_versions"]["scikit-learn"]
    assert result["trace"]["knn"]["k"] == 5 and result["trace"]["bfs"]["complete"]
    assert [variant["kind"] for variant in result["variants"]] == ["current", "water_saver", "soil_builder"]
    assert result["variants"][0]["constraint_violations"]
    assert all(len(option["crops"]) == 8 and option["score"] is not None for option in result["variants"])
    assert client.post(route + "/what-if", {"temperature_delta_c": 9}, format="json").status_code == 400
    scenario = client.post(route + "/what-if", {"temperature_delta_c": 2, "rainfall_delta_pct": -30}, format="json")
    assert scenario.status_code == 202
    jobs.process(jobs.claim())
    stress = client.get(scenario.json()["poll_url"]).json()["results"]
    assert stress["period"] == "scenario"
    assert stress["provenance"]["historical_snapshot"] == snapshot.pk
    assert stress["rain_chart"][0]["scenario_mm"] == pytest.approx(.7 * stress["rain_chart"][0]["baseline_mm"])
    assert [option["crops"] for option in stress["variants"]] == [option["crops"] for option in result["variants"]]
    assert client.get(f"/api/v1/alert-trees/{VERSION}").json()["trees"][0]["nodes"]
    assert client.get(f"/api/v1/fields/{field.pk}/alerts").json()["status"] == "unavailable"
    stranger = User.objects.create_user("rotation-stranger@example.org", "rotation-fixture-password")
    client.force_login(stranger)
    assert client.get(route).status_code == 404
    assert client.post(route + "/what-if", {}, format="json").status_code == 404
    assert client.get(f"/api/v1/fields/{field.pk}/alerts").status_code == 404


def test_open_meteo_unknown_units_remain_missing(monkeypatch):
    class Response:
        def json(self):
            return {"timezone": "Asia/Karachi",
                    "daily": {"time": ["2026-05-01"], "temperature_2m_min": [2],
                              "wind_speed_10m_max": [80], "precipitation_sum": [60]},
                    "daily_units": {"temperature_2m_min": "°C", "wind_speed_10m_max": "mph",
                                    "precipitation_sum": "mm"}}
    monkeypatch.setattr(providers, "request", lambda *_args, **_kwargs: Response())
    result = providers.open_meteo_forecast(["31.42", "73.08"])
    assert result["days"][0]["wind_kmh"] is None
    assert result["days"][0]["rain_mm"] == 60
    assert result["days"][0]["min_c"] == 2
