"""Regression checks for the POWER audit and background worker recovery."""
from datetime import timedelta
import json
from pathlib import Path
from unittest.mock import Mock

import pytest
from django.db import OperationalError
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from climate import jobs, providers
from climate.management.commands import run_data_worker as worker
from climate.models import DatasetLink, Job, Snapshot
from farms.models import Farm, Field
from rotation import jobs as rotations
from rotation.algorithms.periods import build
from rotation.models import RotationRun
from test_ai_algorithms import rows


def test_real_response_and_gaps(monkeypatch):
    raw = json.loads((Path(__file__).parent / "fixtures/power_faisalabad_20060101_03.json").read_bytes())
    response = Mock()
    response.json.return_value = raw
    monkeypatch.setattr(providers, "request", lambda *a: response)
    result = providers.nasa_windows(["31.42","73.08"], [("20060101","20060103")])
    assert result["daily"][0]["T2M"] == 13.73
    assert not any(result["missing_by_year"]["2006"].values())
    raw["properties"]["parameter"]["T2M"]["20060101"] = -999
    raw["parameters"]["RH2M"]["units"] = "unknown"
    result = providers.nasa_windows(["31.42","73.08"], [("20060101","20060104")])
    gaps = result["missing_by_year"]["2006"]
    assert gaps["T2M"] == 2 and gaps["RH2M"] == 4
    assert result["diagnostics"][0]["problem"] == "unsupported_unit"


def test_year_and_rabi():
    daily = list(rows("2019-01-01","2020-12-31"))
    for day in daily:
        day.update(PRECTOTCORR=0, T2M=10, T2M_MIN=4, T2M_MAX=16)
    table = build(daily, 31.42)
    season = table["years"]["2019"]["rabi"]
    assert season["wheat_gdd_base0"] == 1820
    assert season["longest_observed_dry_days"] == 182
    assert table["years"]["2020"]["rabi"]["status"] == "outside_archive"
    for day in daily[:60]:
        day["PRECTOTCORR"] = None
    assert build(daily,31.42)["years"]["2019"]["annual"]["rain_mm"] is None


def test_worker_recovers_from_db_outage(monkeypatch):
    attempts = Mock(side_effect=[OperationalError(), OperationalError(), True, KeyboardInterrupt()])
    sleeps = []
    monkeypatch.setattr(worker, "cycle", attempts)
    monkeypatch.setattr(worker, "connections", Mock())
    monkeypatch.setattr(worker, "sleep", sleeps.append)
    with pytest.raises(KeyboardInterrupt):
        worker.Command().handle(once=False)
    assert sleeps == [1, 2] and attempts.call_count == 4


@pytest.mark.django_db
def test_lease_recovery_and_moved_location(monkeypatch):
    user = User.objects.create_user("power-test@example.invalid","test-only-password")
    farm = Farm.objects.create(owner=user, name="test")
    field = Field.objects.create(farm=farm,name="test",latitude="31.42000",longitude="73.08000")
    client = APIClient()
    client.force_authenticate(user)
    path = f"/api/v1/fields/{field.pk}"
    jobs.enqueue(field, ["nasa_power"])
    first = jobs.claim()
    expired = timezone.now()-timedelta(seconds=1)
    Job.objects.filter(pk=first.pk).update(lease_until=expired)
    retry = jobs.claim()
    assert first.lease_token != retry.lease_token
    key = jobs.snapshot_key("nasa_power", jobs.field_location(field), jobs.local_end_year(field))
    snap = Snapshot.objects.create(provider="nasa_power",key=key,payload={},expires_at=timezone.now()+timedelta(days=1))
    DatasetLink.objects.create(field=field,source="nasa_power",snapshot=snap)
    run = RotationRun.objects.create(field=field,historical_snapshot=snap,inputs={"location":first.location})
    claimed = rotations.claim()
    RotationRun.objects.filter(pk=run.pk).update(lease_until=expired)
    recovered = rotations.claim()
    assert recovered.lease_token != claimed.lease_token
    RotationRun.objects.filter(pk=run.pk).update(state="ready")
    assert client.get(path+"/dashboard").json()["latest_rotation_run"] == str(run.pk)
    field.latitude="32.00000"
    field.save()
    fetch = Mock()
    monkeypatch.setattr(jobs,"fetch_snapshot",fetch)
    jobs.process(retry)
    fetch.assert_not_called()
    retry.refresh_from_db()
    assert retry.state=="failed"
    assert client.get(path+"/dashboard").json()["latest_rotation_run"] is None
    route = f"/api/v1/rotation-runs/{run.pk}"
    assert client.get(route).json()["archive_reason"] == "location_changed"
    assert client.post(route+"/what-if",{},format="json").status_code==409
    assert client.get(path+"/data").json()["nasa_power"]["status"]=="unavailable"
