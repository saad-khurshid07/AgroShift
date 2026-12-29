"""Field report scope, evidence holes and public capability lifecycle."""
from datetime import timedelta
import json
import pytest
from django.utils import timezone
from rest_framework.test import APIClient
from accounts.models import User
from climate.jobs import field_location, local_end_year, snapshot_key
from climate.models import DatasetLink, Snapshot
from climate.providers import soil_value
from rotation.models import RotationRun, ReportShare
from tests.test_phase5 import book

pytestmark = pytest.mark.django_db


def test_reporting(book):
    owner, field, _ = book
    field.refresh_from_db()
    snapshot = Snapshot.objects.create(provider="nasa_power",
        key=snapshot_key("nasa_power", field_location(field),local_end_year(field)),
        expires_at=timezone.now()+timedelta(hours=2),
        payload={"date_start":"2006-01-01","date_end":"2025-12-31","confidence":"partial"})
    DatasetLink.objects.create(snapshot=snapshot,source="nasa_power",field=field)
    heap = {k:{"top":[{"crops":["wheat"],"score":71.25}]} for k in ("water_saver","soil_builder")}
    run = RotationRun.objects.create(field=field,historical_snapshot=snapshot,state="partial",
        inputs={"location":field_location(field),"start_season":"rabi","season_water_tiers":["high"]*8,
                "cycle_water_cap_mm":4800,"water_access":"canal","soil":"unknown"},
        results={"monthly_profile":{},"trace":{"bfs":{"scored_leaves":1},"heap":heap,
                 "genetic":{k:{"gap_to_exhaustive":0} for k in heap}}})
    path = f"/api/v1/rotation-runs/{run.id}/field-report?crop="
    assert owner.get(path+"bogus").status_code==400
    url=path+"wheat"
    data=owner.get(url).json()
    sections=data["sections"]
    assert len(sections)==8 and sections[3]["rows"][0]["value"] is None
    assert sections[2]["confidence"]=="unavailable"
    assert sections[6]["rows"][2]["value"]==71.25
    assert sum(r["label"].startswith("Incomplete year") for r in sections[1]["rows"])==20
    guest=APIClient()
    other=APIClient()
    other.force_login(User.objects.create_user("other@example.org","test-pass-2"))
    assert other.get(url).status_code==other.post(url).status_code==404
    for revoke in [True,False]:
        link=owner.post(url).json()
        endpoint="/api/v1/shared-report"
        payload={"token":link["token"]}
        response=guest.post(endpoint,payload,format="json")
        assert response.status_code==200 and "no-store" in response["Cache-Control"]
        assert response.json()["public"]
        for key in ["Coordinates","Current crops","Area|","Test",str(run.pk),link["token"]]:
            assert key not in json.dumps(response.json())
        delete="/api/v1/report-shares/"+link["id"]
        assert other.delete(delete).status_code==404
        if revoke:
            assert owner.delete(delete).status_code==204
        else:
            ReportShare.objects.update(expires=timezone.now()-timedelta(seconds=1))
        assert guest.post(endpoint,payload,format="json").status_code==404
    field.latitude=30
    field.save()
    assert owner.get(url).status_code==409


def test_nitrogen():
    assert soil_value("nitrogen",125)==1.25
    assert soil_value("nitrogen",-999) is None
