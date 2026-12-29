from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import pytest
from django.utils import timezone
from rest_framework.test import APIClient

from accounts.models import User
from climate.jobs import field_location, local_end_year, snapshot_key
from climate.models import DatasetLink, Snapshot
from coreui import notifications
from coreui.models import PushSubscription, ReminderDelivery, WaterSettings
from coreui.water import irrigation, turns
from farms.models import Farm, Field
from rotation.models import RotationRun

pytestmark = pytest.mark.django_db


@pytest.fixture
def workspace():
    user = User.objects.create_user("core-ui@example.org", "disposable-core-ui-password")
    farm = Farm.objects.create(owner=user, name="River farm")
    field = Field.objects.create(farm=farm, name="East field", latitude="31.42000", longitude="73.08000",
                                 water_access="canal")
    client = APIClient()
    client.force_login(user)
    return client, field


def forecast_for(field):
    today = datetime.now(ZoneInfo(field.farm.timezone)).date()
    days = [{"date": (today + timedelta(days=index)).isoformat(), "min_c": 23, "max_c": 45 if index == 0 else 36,
             "wind_kmh": 5, "rain_mm": 0, "et0_mm": 9, "rain_probability_pct": 0} for index in range(-5, 7)]
    snap = Snapshot.objects.create(
        provider="open_meteo", key=snapshot_key("open_meteo", field_location(field), local_end_year(field)),
        payload={"days": days, "timezone": field.farm.timezone, "current": {"temperature_c": 36}},
        expires_at=timezone.now() + timedelta(minutes=10),
    )
    DatasetLink.objects.create(field=field, snapshot=snap, source="open_meteo")
    return today


def test_dashboard_ack_water_and_search_are_field_owned(workspace):
    client, field = workspace
    today = forecast_for(field)
    root = f"/api/v1/fields/{field.pk}"
    dashboard = client.get(root + "/dashboard").json()
    assert len(dashboard["forecast"]["days"]) == 7
    assert dashboard["forecast"]["days"][0]["date"] == today.isoformat()
    alerts = client.get(root + "/alerts").json()["items"]
    assert len(alerts) == 1 and alerts[0]["hazard"] == "heat"
    ack = root + "/alerts/" + alerts[0]["id"] + "/ack"
    assert client.post(ack).json()["acknowledged"]
    assert client.post(ack).status_code == 200
    assert client.get(root + "/alerts").json()["items"][0]["acknowledged"]
    assert client.patch(root + "/water", {"weekday": 0}, format="json").status_code == 400
    assert client.patch(root + "/water", {"weekday": 0, "start": "07:30", "soil": "loam"}, format="json").json()["turn"]
    assert client.post(root + "/watering-events", {"watered_on": (today + timedelta(days=1)).isoformat()},
                       format="json").status_code == 400
    assert client.post(root + "/watering-events", {"watered_on": (today - timedelta(days=3)).isoformat()},
                       format="json").status_code == 201
    assert client.get(root + "/irrigation").json()["used_mm"] == 18
    assert any(item["id"] == str(field.pk) for item in client.get("/api/v1/search?q=East").json()["results"])
    stranger = User.objects.create_user("other-core-ui@example.org", "disposable-core-ui-password")
    client.force_login(stranger)
    for path in ("/dashboard", "/water", "/irrigation", "/saved-plans"):
        assert client.get(root + path).status_code == 404
    assert client.post(ack).status_code == 404
    assert client.get("/api/v1/search?q=East").json()["results"] == []


def test_studio_only_saves_completed_owned_variants(workspace):
    client, field = workspace
    source = Snapshot.objects.create(key="phase3-test", provider="nasa_power", payload={},
                                     expires_at=timezone.now())
    options = {"variants": [{"kind": "water_saver", "crops": ["mungbean", "mustard"] * 4, "score": 72}]}
    run = RotationRun.objects.create(field=field, historical_snapshot=source, engine_version="test",
                                     request_key="phase3-test", inputs={}, state="ready", results=options)
    root = f"/api/v1/fields/{field.pk}/saved-plans"
    body = {"run_id": str(run.pk), "kind": "water_saver"}
    assert client.post(root, {**body, "kind": "soil_builder"}, format="json").status_code == 400
    response = client.post(root, body, format="json")
    assert response.status_code == 201 and response.json()["option"]["score"] == 72
    assert client.post(root, body, format="json").status_code == 200
    assert len(client.get(root).json()["items"]) == 1
    detail = "/api/v1/saved-plans/" + response.json()["id"]
    assert not client.patch(detail, {"favorite": False}, format="json").json()["favorite"]
    assert client.delete(detail).status_code == 204
    assert client.get(root).json()["items"] == []


def test_irrigation_history_gaps_and_canal_active_boundary():
    today = date(2026, 4, 9)
    rows = [{"date": (today + timedelta(days=offset)).isoformat(), "et0_mm": 10,
             "rain_mm": 20 if offset == 1 else 0, "rain_probability_pct": 75 if offset == 1 else 0}
            for offset in range(-5, 4)]
    assert irrigation(rows, today - timedelta(days=5), today, "canal", "sandy")["status"] == "wait_for_rain"
    assert irrigation(rows[3:], today - timedelta(days=5), today, "canal", "sandy")["status"] == "missing_weather"
    now = datetime(2026, 4, 9, 7, 0, tzinfo=ZoneInfo("Asia/Karachi"))
    schedule = turns(now, now.weekday(), time(7), 60, 15)
    assert schedule["active_until"] == now + timedelta(hours=1)
    assert schedule["next_start"] == now + timedelta(weeks=1)


def test_push_delivery_is_opt_in_restricted_and_deduplicated(workspace, monkeypatch, settings):
    client, field = workspace
    settings.WEB_PUSH_PUBLIC_KEY = "test-public-key"
    settings.WEB_PUSH_PRIVATE_KEY = "test-private-key"
    settings.CONTACT_EMAIL = "admin@example.org"
    now = timezone.now().replace(second=0, microsecond=0)
    local = now.astimezone(ZoneInfo(field.farm.timezone)) + timedelta(minutes=10)
    WaterSettings.objects.create(field=field, weekday=local.weekday(), start=local.time(), reminder_min=15)
    endpoint = {"endpoint": "https://fcm.googleapis.com/fcm/send/test", "keys": {"p256dh": "a" * 87, "auth": "a" * 22}}
    path = "/api/v1/push-subscriptions"
    assert client.post(path, {**endpoint, "endpoint": "https://fcm.googleapis.com.attacker.invalid/test"},
                       format="json").status_code == 400
    subscription = client.post(path, endpoint, format="json")
    assert subscription.status_code == 201 and PushSubscription.objects.count() == 1
    calls = []
    monkeypatch.setattr(notifications, "webpush", lambda **values: calls.append(values))
    notifications.send_due()
    notifications.send_due()
    assert len(calls) == 1 and ReminderDelivery.objects.get().state == "sent"
    assert "East field" in calls[0]["data"]
    assert client.delete(path + "/" + subscription.json()["id"]).status_code == 204
    assert PushSubscription.objects.count() == 0
