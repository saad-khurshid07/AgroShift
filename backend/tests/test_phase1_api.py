from datetime import timedelta

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from climate import jobs
from climate.models import Job, Snapshot
from climate.providers import ProviderError
from farms.models import Farm, Field

pytestmark = pytest.mark.django_db


@pytest.fixture
def owner():
    return User.objects.create_user("owner@example.org", "farmer-test-password-9")


@pytest.fixture
def field(owner):
    return Field.objects.create(
        farm=Farm.objects.create(owner=owner, name="Home"), name="East", latitude="31.42000", longitude="73.08000",
    )


def test_signup_and_logout_enforce_csrf_and_password_hashing():
    client = APIClient(enforce_csrf_checks=True)
    body = {"email": "FARMER@example.org", "password": "landscape-harvest-4731"}
    assert client.post("/api/v1/auth/signup", body, format="json").status_code == 403
    token = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    response = client.post("/api/v1/auth/signup", body, format="json", HTTP_X_CSRFTOKEN=token)
    assert response.status_code == 201
    stored = User.objects.get(email="farmer@example.org")
    assert stored.password != body["password"] and stored.check_password(body["password"])
    assert client.get("/api/v1/auth/me").json()["email"] == stored.email
    assert client.post("/api/v1/auth/logout").status_code == 403
    token = client.get("/api/v1/auth/csrf").json()["csrf_token"]
    assert client.post("/api/v1/auth/logout", HTTP_X_CSRFTOKEN=token).status_code == 204


def test_fields_and_jobs_are_owner_scoped(client, owner, field):
    job = jobs.enqueue(field, ["soilgrids"])
    other = User.objects.create_user("other@example.org", "farmer-test-password-10")
    client.force_login(other)
    for route in (f"farms/{field.farm_id}", f"farms/{field.farm_id}/fields", f"fields/{field.pk}",
                  f"fields/{field.pk}/data", f"jobs/{job.pk}"):
        assert client.get("/api/v1/" + route).status_code == 404
    assert client.post(f"/api/v1/fields/{field.pk}/data-jobs", {"sources": ["soilgrids"]}).status_code == 404


def test_job_is_nonblocking_deduplicated_and_keeps_partial_results(client, owner, field, monkeypatch):
    calls = []

    def fail_soil(location):
        calls.append("soilgrids")
        raise ProviderError("soilgrids_unavailable", True)

    def fetch_nasa(location, end_year):
        calls.append("nasa_power")
        return {"source": "NASA POWER", "coverage": {"T2M": 1}, "daily": []}

    monkeypatch.setattr(jobs, "nasa_history", fetch_nasa)
    monkeypatch.setattr(jobs, "soil_profile", fail_soil)
    client.force_login(owner)
    route = f"/api/v1/fields/{field.pk}/data-jobs"
    client_api = APIClient()
    client_api.force_login(owner)
    body = {"sources": ["nasa_power", "soilgrids"]}
    response = client_api.post(route, body, format="json")
    assert response.status_code == 202 and calls == []
    assert response.json()["id"] == client_api.post(route, body, format="json").json()["id"]
    job = jobs.claim()
    assert jobs.claim() is None
    jobs.process(job)
    assert Snapshot.objects.filter(provider="nasa_power").count() == 1
    data = client.get(f"/api/v1/fields/{field.pk}/data").json()
    assert data["nasa_power"]["status"] == "ready" and "daily" not in data["nasa_power"]
    for _ in range(2):
        Job.objects.filter(pk=job.pk).update(next_run=timezone.now() - timedelta(seconds=1))
        jobs.process(jobs.claim())
    job.refresh_from_db()
    assert job.state == "partial" and job.attempts == 3
    assert calls.count("nasa_power") == 1
    field.latitude = "32.00000"
    field.save()
    assert client.get(f"/api/v1/fields/{field.pk}/data").json()["nasa_power"]["status"] == "unavailable"
